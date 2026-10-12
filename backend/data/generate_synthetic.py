"""
SentinelAML — Synthetic Nigerian Transaction Data Generator
============================================================

Generates realistic Nigerian banking transactions with labeled fraud cases.

Outputs:
    data/customers.parquet
    data/transactions.parquet
    data/synthetic_summary.json

Usage:
    cd backend
    python -m data.generate_synthetic
"""

import argparse
import hashlib
import json
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker


# ============================================================
# CONFIGURATION
# ============================================================

RANDOM_SEED = 42
NIGERIAN_BANKS = [
    "Zenith", "GTBank", "Access", "UBA", "FirstBank",
    "FCMB", "Stanbic", "Fidelity", "Union", "Wema",
]
NIGERIAN_STATES = [
    "Lagos", "FCT", "Rivers", "Kano", "Oyo",
    "Kaduna", "Delta", "Edo", "Ogun", "Enugu",
]
STATE_WEIGHTS = [0.40, 0.20, 0.10, 0.06, 0.06, 0.04, 0.04, 0.04, 0.03, 0.03]

CHANNELS = ["POS", "TRANSFER", "USSD", "ATM", "WEB", "MOBILE"]
CHANNEL_WEIGHTS = [0.45, 0.30, 0.15, 0.05, 0.03, 0.02]

FRAUD_TYPOLOGIES = [
    "structuring",
    "sim_swap",
    "account_takeover",
    "social_engineering",
    "mule_account",
    "insider_fraud",
]
FRAUD_WEIGHTS = [0.25, 0.15, 0.20, 0.15, 0.20, 0.05]

OCCUPATIONS = [
    "salary_earner", "trader", "business_owner",
    "student", "pensioner", "diaspora",
]
OCCUPATION_WEIGHTS = [0.40, 0.20, 0.15, 0.10, 0.10, 0.05]

KYC_TIER_LIMITS = {1: 50_000, 2: 200_000, 3: 5_000_000}

# ---- Faker instance (module-level) ----
fake = Faker("en_NG")


# ============================================================
# SEEDING
# ============================================================

def seed_everything(seed: int = RANDOM_SEED) -> None:
    np.random.seed(seed)
    Faker.seed(seed)


# ============================================================
# HELPER: HOURLY DISTRIBUTION (FIXED)
# ============================================================

def hourly_distribution(occupation):
    """
    Return a length-24 probability vector that sums to 1.0.

    FIXED: The previous weights did not sum to 1.0, which caused
    numpy.random.choice to raise 'ValueError: probabilities do not sum to 1'.
    We now normalize defensively so any tweak to the weights still works.
    """
    if occupation == "salary_earner":
        weights = (
            [0.005] * 6 +   # 00:00–05:59 night
            [0.030] * 2 +   # 06:00–07:59 morning
            [0.080] * 8 +   # 08:00–15:59 work
            [0.050] * 4 +   # 16:00–19:59 evening
            [0.015] * 4     # 20:00–23:59 night
        )
    elif occupation == "trader":
        weights = (
            [0.005] * 6 +
            [0.040] * 4 +
            [0.070] * 8 +
            [0.050] * 4 +
            [0.010] * 2
        )
    elif occupation == "business_owner":
        weights = (
            [0.005] * 6 +
            [0.050] * 4 +
            [0.075] * 8 +
            [0.045] * 4 +
            [0.010] * 2
        )
    elif occupation == "student":
        weights = (
            [0.030] * 6 +
            [0.020] * 4 +
            [0.040] * 8 +
            [0.050] * 4 +
            [0.025] * 2
        )
    elif occupation == "pensioner":
        weights = (
            [0.005] * 6 +
            [0.060] * 4 +
            [0.060] * 8 +
            [0.030] * 4 +
            [0.005] * 2
        )
    else:  # diaspora — uniform
        weights = [1.0 / 24] * 24

    weights = np.array(weights, dtype=float)

    # Defensive: force length 24 and normalize to sum = 1.0
    assert len(weights) == 24, (
        f"hourly_distribution({occupation}) returned {len(weights)} bins, expected 24"
    )
    total = weights.sum()
    if total <= 0:
        raise ValueError(f"hourly_distribution({occupation}) has non-positive sum")
    weights = weights / total

    return weights


# ============================================================
# HELPER: FESTIVE MULTIPLIER
# ============================================================

def get_festive_multiplier(date):
    """Return a multiplier reflecting Nigerian festive periods."""
    month, day = date.month, date.day
    if month == 12 and day >= 15:
        return 3.0
    if month == 1 and day <= 15:
        return 2.5
    if month in (4, 5, 6, 7):
        return 1.2
    if month == 10 and day <= 5:
        return 1.3
    return 1.0


# ============================================================
# HELPER: NARRATION
# ============================================================

def generate_narration(occupation):
    """Generate a realistic narration for a transaction."""
    month_names = [
        "January", "February", "March", "April", "May", "June",
        "July", "August", "September", "October", "November", "December",
    ]
    current_month = month_names[datetime.now().month - 1]
    markets = ["Balogun", "Onitsha Main", "Kantin Kwari", "Computer Village", "Bodija"]

    templates = {
        "salary_earner": [
            f"Salary - {current_month}",
            "Transfer to savings",
            "POS - Shoprite",
            "Data subscription",
            "School fees payment",
        ],
        "trader": [
            f"Goods payment - {np.random.choice(markets)}",
            "Customer settlement",
            "POS - Market",
            "Restocking",
        ],
        "business_owner": [
            "Invoice payment",
            "Supplier settlement",
            "Salary disbursement",
            "Tax payment",
            "Vendor payment",
        ],
        "student": [
            "Allowance from parents",
            "Hostel fee",
            "Textbook purchase",
            "Food delivery",
        ],
        "pensioner": [
            "Pension payment",
            "Medical expenses",
            "Transfer to family",
        ],
        "diaspora": [
            "Remittance",
            "Family support",
            "Investment transfer",
        ],
    }
    return str(np.random.choice(templates.get(occupation, ["Transfer", "Payment"])))


# ============================================================
# CUSTOMER GENERATION
# ============================================================

def generate_customer_base(n_customers=5000):
    """Generate a pool of banking customers with stable attributes."""
    customers = []
    for i in range(n_customers):
        kyc_tier = int(np.random.choice([1, 2, 3], p=[0.4, 0.35, 0.25]))
        occupation = str(np.random.choice(OCCUPATIONS, p=OCCUPATION_WEIGHTS))

        salary_day = None
        if occupation in ("salary_earner", "business_owner") and np.random.random() < 0.6:
            salary_day = int(np.random.randint(25, 31))

        avg_txn_amount = float(np.random.lognormal(mean=10.5, sigma=1.0))
        avg_txn_amount = min(max(avg_txn_amount, 500), 5_000_000)

        customers.append({
            "customer_id": f"CUST_{i:07d}",
            "bvn": hashlib.md5(f"{i}{fake.name()}".encode()).hexdigest()[:11],
            "nin_verified": bool(np.random.choice([True, False], p=[0.7, 0.3])),
            "kyc_tier": kyc_tier,
            "daily_limit": KYC_TIER_LIMITS[kyc_tier],
            "pep_flag": bool(np.random.choice([True, False], p=[0.005, 0.995])),
            "account_age_days": int(np.random.randint(30, 3650)),
            "typical_hourly_volume": int(np.random.poisson(2)),
            "preferred_channels": list(
                np.random.choice(CHANNELS, size=np.random.randint(1, 4), replace=False)
            ),
            "home_state": str(np.random.choice(NIGERIAN_STATES, p=STATE_WEIGHTS)),
            "occupation": occupation,
            "salary_day": salary_day,
            "avg_txn_amount": avg_txn_amount,
        })
    return pd.DataFrame(customers)


# ============================================================
# TRANSACTION GENERATION
# ============================================================

def generate_normal_transaction(customer, base_date):
    """Generate a single normal (non-fraud) transaction."""
    day_offset = int(np.random.randint(0, 365))
    hour_probs = hourly_distribution(customer["occupation"])
    hour = int(np.random.choice(range(24), p=hour_probs))

    date = base_date + timedelta(days=day_offset)
    festive_multiplier = get_festive_multiplier(date)

    channel = str(np.random.choice(CHANNELS, p=CHANNEL_WEIGHTS))

    base_amount = max(customer["avg_txn_amount"], 100.0) * festive_multiplier
    mu = np.log(base_amount)
    amount = float(np.random.lognormal(mean=mu, sigma=0.8))
    amount = round(max(100.0, min(amount, 10_000_000.0)), -2)
    amount = min(amount, float(customer["daily_limit"]))

    beneficiary_bank = str(np.random.choice(NIGERIAN_BANKS))
    beneficiary_account = f"{np.random.randint(1000000000, 9999999999)}"

    return {
        "transaction_id": f"TXN_{str(fake.uuid4())[:12].upper()}",
        "customer_id": customer["customer_id"],
        "timestamp": date.replace(
            hour=hour,
            minute=int(np.random.randint(0, 60)),
            second=int(np.random.randint(0, 60)),
        ),
        "amount": amount,
        "counterparty_account_age_days": int(np.random.randint(30, 3650)),
        "channel": channel,
        "beneficiary_bank": beneficiary_bank,
        "beneficiary_account": beneficiary_account,
        "beneficiary_name": fake.name(),
        "narration": generate_narration(customer["occupation"]),
        "is_fraud": False,
        "fraud_type": "benign",
        "device_id": f"DEV_{hashlib.md5(customer['customer_id'].encode()).hexdigest()[:8]}",
        "location": customer["home_state"],
        "pep_sanctions_match": 0,
    }


def generate_fraud_transaction(customer, base_date):
    """Generate a single fraudulent transaction."""
    fraud_type = str(np.random.choice(FRAUD_TYPOLOGIES, p=FRAUD_WEIGHTS))
    day_offset = int(np.random.randint(0, 365))
    date = base_date + timedelta(days=day_offset)

    txn = generate_normal_transaction(customer, base_date)
    txn["is_fraud"] = True
    # Fraud counterparties are typically new (mule accounts, etc.)
    txn["counterparty_account_age_days"] = int(np.random.randint(1, 30))
    txn["fraud_type"] = fraud_type

    daily_limit = float(customer["daily_limit"])
    avg_amount = float(customer["avg_txn_amount"])

    if fraud_type == "structuring":
        txn["amount"] = float(np.random.choice([4_900_000, 4_950_000, 4_990_000, 4_999_000]))
        txn["narration"] = "Payment for goods"
        txn["channel"] = "TRANSFER"

    elif fraud_type == "sim_swap":
        txn["device_id"] = f"DEV_{str(fake.uuid4())[:8].upper()}"
        txn["channel"] = "USSD"
        txn["amount"] = round(daily_limit * float(np.random.uniform(0.8, 1.0)), -2)
        txn["narration"] = "Transfer"

    elif fraud_type == "account_takeover":
        txn["channel"] = str(np.random.choice(["WEB", "MOBILE"]))
        txn["location"] = str(
            np.random.choice([s for s in NIGERIAN_STATES if s != customer["home_state"]])
        )
        txn["amount"] = round(daily_limit * float(np.random.uniform(0.5, 1.0)), -2)
        txn["narration"] = "Transfer"

    elif fraud_type == "social_engineering":
        txn["amount"] = round(avg_amount * float(np.random.uniform(2.0, 8.0)), -2)
        txn["narration"] = str(np.random.choice([
            "Urgent transfer", "Emergency", "Business partner",
        ]))
        txn["channel"] = str(np.random.choice(["TRANSFER", "MOBILE"]))

    elif fraud_type == "mule_account":
        txn["beneficiary_account"] = f"{np.random.randint(1000000000, 9999999999)}"
        txn["beneficiary_bank"] = str(np.random.choice(NIGERIAN_BANKS))
        txn["amount"] = round(float(np.random.uniform(100_000, 1_000_000)), -2)
        txn["narration"] = "Transfer"

    elif fraud_type == "insider_fraud":
        txn["amount"] = round(daily_limit * float(np.random.uniform(0.3, 0.9)), -2)
        txn["narration"] = "Internal adjustment"
        txn["pep_sanctions_match"] = int(np.random.choice([0, 1], p=[0.7, 0.3]))

    if fraud_type != "structuring":
        txn["amount"] = min(txn["amount"], daily_limit)

        # Rapid follow-up transactions (realistic SIM-swap / takeover pattern)
    if fraud_type in ("sim_swap", "account_takeover"):
        for _ in range(np.random.randint(2, 5)):
            follow_up = generate_normal_transaction(customer, base_date)
            follow_up["timestamp"] = txn["timestamp"] + timedelta(
                seconds=int(np.random.randint(30, 240))
            )
            follow_up["is_fraud"] = True
            follow_up["fraud_type"] = fraud_type
            follow_up["amount"] = round(
                txn["amount"] * float(np.random.uniform(0.5, 0.9)), -2
            )
            follow_up["counterparty_account_age_days"] = int(np.random.randint(1, 30))

    return txn


# ============================================================
# MAIN DATASET GENERATOR
# ============================================================

def generate_transactions(customers, n_transactions=100_000, fraud_rate=0.05):
    """Generate the full transaction dataset."""
    n_fraud = int(n_transactions * fraud_rate)
    n_normal = n_transactions - n_fraud

    base_date = datetime(2025, 1, 1)
    transactions = []

    print(f"   Generating {n_normal:,} normal transactions...")
    for i in range(n_normal):
        if i > 0 and i % 20_000 == 0:
            print(f"      ... {i:,}/{n_normal:,}")
        cust = customers.sample(1).iloc[0]
        transactions.append(generate_normal_transaction(cust, base_date))

    print(f"   Generating {n_fraud:,} fraud transactions...")
    for i in range(n_fraud):
        if i > 0 and i % 5_000 == 0:
            print(f"      ... {i:,}/{n_fraud:,}")
        cust = customers.sample(1).iloc[0]
        transactions.append(generate_fraud_transaction(cust, base_date))

    df = pd.DataFrame(transactions)
    df = df.sort_values("timestamp").reset_index(drop=True)
    return df


# ============================================================
# MAIN ENTRY POINT
# ============================================================

def main():
    parser = argparse.ArgumentParser(description="Generate synthetic Nigerian transactions")
    parser.add_argument("--n-customers", type=int, default=5_000)
    parser.add_argument("--n-transactions", type=int, default=100_000)
    parser.add_argument("--fraud-rate", type=float, default=0.05)
    parser.add_argument("--output-dir", type=str, default="data")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    seed_everything()

    print("=" * 60)
    print("🇳🇬 SentinelAML — Synthetic Data Generator")
    print("=" * 60)

    print("\n👥 Generating customer base...")
    customers = generate_customer_base(args.n_customers)
    print(f"   ✅ {len(customers):,} customers")

    print("\n💳 Generating transactions...")
    transactions = generate_transactions(
        customers, args.n_transactions, args.fraud_rate
    )
    print(f"   ✅ {len(transactions):,} transactions")

    cust_path = output_dir / "customers.parquet"
    txn_path = output_dir / "transactions.parquet"
    customers.to_parquet(cust_path, index=False)
    transactions.to_parquet(txn_path, index=False)
    print(f"\n💾 Saved → {cust_path}")
    print(f"💾 Saved → {txn_path}")

    summary = {
        "generated_at": datetime.now().isoformat(),
        "n_customers": int(len(customers)),
        "n_transactions": int(len(transactions)),
        "n_fraud": int(transactions["is_fraud"].sum()),
        "fraud_rate": float(transactions["is_fraud"].mean()),
        "fraud_breakdown": transactions[transactions["is_fraud"]]
            .groupby("fraud_type").size().to_dict(),
    }
    with open(output_dir / "synthetic_summary.json", "w") as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"💾 Saved → {output_dir / 'synthetic_summary.json'}")


if __name__ == "__main__":
    main()