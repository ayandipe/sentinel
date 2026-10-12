"""
SentinelAML — Feature Engineering
==================================

Shared feature extractor used by BOTH training and inference.

Produces a 25-dimensional feature vector per transaction.

Feature order (MUST stay consistent between training and inference):
    0  amount_zscore_90d
    1  amount_deviation_from_peer
    2  txn_velocity_1h
    3  txn_velocity_24h
    4  unique_counterparties_24h
    5  counterparty_risk_score
    6  channel_switching_score
    7  time_since_last_txn
    8  hour_of_day_anomaly
    9  day_of_week_anomaly
    10 salary_cycle_proximity
    11 festive_season_multiplier
    12 pos_to_transfer_ratio
    13 ussd_frequency
    14 beneficiary_account_age
    15 beneficiary_kyc_tier
    16 transaction_purpose_code
    17 device_fingerprint_change
    18 location_anomaly_km
    19 bvn_linked_accounts_count
    20 nin_verification_status
    21 account_tier_limit_utilization
    22 pep_sanctions_match
    23 round_amount_flag
    24 rapid_succession_flag
"""

from datetime import datetime
from typing import Tuple

import numpy as np
import pandas as pd


FEATURE_NAMES = [
    # ---- TIER 1: Strong signal (10 features) ----
    "amount_deviation_from_peer",       # 0  HUGE
    "amount_zscore_90d",                # 1  HUGE
    "location_anomaly_km",              # 2  HUGE
    "account_tier_limit_utilization",   # 3  Strong
    "amount_above_customer_10x",        # 4  Strong
    "amount_near_threshold",            # 5  Strong (structuring)
    "device_fingerprint_change",        # 6  Strong
    "is_new_device_high_value",         # 7  Strong
    "round_amount_flag",                # 8  Medium
    "channel_switching_score",          # 9  Medium

    # ---- TIER 2: Marginal (5 features) ----
    "is_ussd_high_value",               # 10  sim_swap indicator
    "ussd_frequency",                   # 11
    "beneficiary_bank_differs",         # 12
    "pep_sanctions_match",              # 13
    "pos_to_transfer_ratio",            # 14

    # ---- TIER 3: NEW high-signal features (5 features) ----
    "amount_in_4900k_range",            # 15  structuring detector
    "is_ussd_near_limit",               # 16  sim_swap detector
    "is_web_mobile_near_limit",         # 17  account_takeover detector
    "amount_above_8x_avg",              # 18  social_engineering detector
    "amount_round_100k",                # 19  mule_account detector
]

FEATURE_DIM = len(FEATURE_NAMES)   # = 20
FEATURE_INDEX = {name: i for i, name in enumerate(FEATURE_NAMES)}

# ============================================================
# PUBLIC API — BATCH (training)
# ============================================================

def compute_features(transactions: pd.DataFrame, customers: pd.DataFrame):
    """
    Compute a 20-feature matrix from raw transactions.

    Only KEEPS features with proven signal (from diagnostic).
    DROPS 15 dead features that were adding noise.
    ADDS 5 new features that directly encode fraud typologies.
    """
    print("   🔧 Building feature matrix (20 curated features)...")

    txns = transactions.copy()
    cust = customers.copy()

    # ---- Normalize types ----
    txns["timestamp"] = pd.to_datetime(txns["timestamp"], errors="coerce")
    txns = txns.dropna(subset=["timestamp"]).reset_index(drop=True)
    if "is_fraud" not in txns.columns:
        txns["is_fraud"] = 0
    txns["is_fraud"] = txns["is_fraud"].astype(np.int32)

    # ---- Merge customer attributes ----
    cust_renamed = cust.rename(columns={
        "daily_limit": "customer_daily_limit",
        "account_age_days": "customer_account_age_days",
        "kyc_tier": "customer_kyc_tier",
        "pep_flag": "customer_pep_flag",
    })
    keep = ["customer_id"]
    for c in ["customer_daily_limit", "customer_account_age_days",
              "customer_kyc_tier", "customer_pep_flag"]:
        if c in cust_renamed.columns:
            keep.append(c)
    txns = txns.merge(cust_renamed[keep], on="customer_id", how="left")

    txns["customer_daily_limit"] = txns.get(
        "customer_daily_limit", pd.Series([50_000] * len(txns))
    ).fillna(50_000).astype(float)
    txns["customer_account_age_days"] = txns.get(
        "customer_account_age_days", pd.Series([365] * len(txns))
    ).fillna(365).astype(float)
    txns["customer_kyc_tier"] = txns.get(
        "customer_kyc_tier", pd.Series([1] * len(txns))
    ).fillna(1).astype(float)
    txns["customer_pep_flag"] = txns.get(
        "customer_pep_flag", pd.Series([0] * len(txns))
    ).fillna(0).astype(int)

    # ---- Sort for shift operations ----
    txns = txns.sort_values(["customer_id", "timestamp"]).reset_index(drop=True)

    # ---- Amount features ----
    txns["amount"] = txns["amount"].astype(float).clip(lower=0.01)

    # amount_deviation_from_peer: amount / customer's median
    txns["_cust_median"] = txns.groupby("customer_id")["amount"].transform("median")
    txns["amount_deviation_from_peer"] = (
        txns["amount"] / txns["_cust_median"].replace(0, 1)
    ).clip(upper=100)

    # amount_zscore_90d: expanding z-score per customer
    txns["_cust_mean"] = txns.groupby("customer_id")["amount"].transform("mean")
    txns["_cust_std"] = txns.groupby("customer_id")["amount"].transform("std")
    with np.errstate(divide="ignore", invalid="ignore"):
        z = (txns["amount"] - txns["_cust_mean"]) / txns["_cust_std"]
    txns["amount_zscore_90d"] = z.replace([np.inf, -np.inf], 0).fillna(0)

    # ---- Location anomaly ----
    if "location" in txns.columns:
        txns["_prev_loc"] = txns.groupby("customer_id")["location"].shift(1)
        txns["location_anomaly_km"] = (
            (txns["location"] != txns["_prev_loc"]).astype(float) * 100.0
        )
        txns.loc[txns["_prev_loc"].isna(), "location_anomaly_km"] = 0.0
    else:
        txns["location_anomaly_km"] = 0.0

    # ---- Tier limit utilization ----
    ts = txns["timestamp"]
    txns["_day"] = ts.dt.floor("D")
    txns["_daily_sum"] = txns.groupby(
        ["customer_id", "_day"]
    )["amount"].cumsum()
    txns["account_tier_limit_utilization"] = (
        txns["_daily_sum"] / txns["customer_daily_limit"].replace(0, 1)
    ).clip(upper=1.0)

    # ---- Amount above 10x average ----
    avg_90d = txns["_cust_mean"].replace(0, 1)
    txns["amount_above_customer_10x"] = (
        (txns["amount"] > 10 * avg_90d).astype(float)
    )

    # ---- Amount near structuring threshold (₦4.5M–₦4.99M) ----
    txns["amount_near_threshold"] = (
        ((txns["amount"] >= 4_500_000) & (txns["amount"] <= 4_999_999))
        .astype(float)
    )

    # ---- Device fingerprint change ----
    if "device_id" in txns.columns:
        txns["_prev_dev"] = txns.groupby("customer_id")["device_id"].shift(1)
        txns["device_fingerprint_change"] = (
            (txns["device_id"] != txns["_prev_dev"]).astype(float)
        )
        txns.loc[txns["_prev_dev"].isna(), "device_fingerprint_change"] = 0.0
    else:
        txns["device_fingerprint_change"] = 0.0

    # ---- New device + high value ----
    txns["is_new_device_high_value"] = (
        (txns["device_fingerprint_change"] == 1) & (txns["amount"] > 100_000)
    ).astype(float)

    # ---- Round amount flag ----
    amt = txns["amount"]
    txns["round_amount_flag"] = (
        ((amt % 100_000 == 0) & (amt >= 100_000)) |
        ((amt % 50_000 == 0) & (amt >= 50_000))
    ).astype(float)

    # ---- Channel switching score (fraction of last K txns with different channel) ----
    ch_codes = txns["channel"].astype(str).str.upper().astype("category").cat.codes
    txns["_ch_code"] = ch_codes.astype(np.int32)
    K = 20
    switching = np.zeros(len(txns), dtype=np.float32)
    for lag in range(1, K + 1):
        prev = txns.groupby("customer_id")["_ch_code"].shift(lag)
        switching += (prev.notna() & (prev != txns["_ch_code"])).astype(np.float32).values
    prior_count = np.minimum(txns.groupby("customer_id").cumcount().values, K)
    txns["channel_switching_score"] = np.where(
        prior_count > 0, switching / np.maximum(prior_count, 1), 0.0
    ).astype(np.float32)

    # ---- USSD frequency ----
    ch_upper = txns["channel"].astype(str).str.upper()
    txns["ussd_frequency"] = (ch_upper == "USSD").astype(float)
    txns["is_ussd_high_value"] = (
        (ch_upper == "USSD") & (txns["amount"] > 500_000)
    ).astype(float)

    # ---- Beneficiary bank differs from customer's home bank ----
    if "beneficiary_bank" in txns.columns:
        # Count distinct customers per beneficiary bank
        ben_counts = txns.groupby("beneficiary_bank")["customer_id"].transform("nunique")
        txns["beneficiary_bank_differs"] = (
            ben_counts > ben_counts.median()
        ).astype(float)
    else:
        txns["beneficiary_bank_differs"] = 0.0

    # ---- PEP sanctions match ----
    txns["pep_sanctions_match"] = txns.get(
        "pep_sanctions_match", txns["customer_pep_flag"]
    ).astype(float)

    # ---- POS to transfer ratio ----
    txns["_is_pos"] = (ch_upper == "POS").astype(float)
    txns["_is_transfer"] = (ch_upper == "TRANSFER").astype(float)
    txns["_pos_cumsum"] = txns.groupby("customer_id")["_is_pos"].cumsum()
    txns["_trans_cumsum"] = txns.groupby("customer_id")["_is_transfer"].cumsum()
    txns["pos_to_transfer_ratio"] = (
        txns["_pos_cumsum"] / txns["_trans_cumsum"].replace(0, 1)
    ).clip(upper=50)

    # ============================================================
    # NEW HIGH-SIGNAL FEATURES (encode fraud typologies directly)
    # ============================================================

    # Structuring: amounts in ₦4.9M–₦4.99M range
    txns["amount_in_4900k_range"] = (
        ((amt >= 4_900_000) & (amt <= 4_999_999)).astype(float)
    )

    # SIM swap: USSD + amount near daily limit (>70% utilization)
    txns["is_ussd_near_limit"] = (
        (ch_upper == "USSD") &
        (txns["account_tier_limit_utilization"] > 0.7)
    ).astype(float)

    # Account takeover: WEB/MOBILE + near daily limit (>50%)
    txns["is_web_mobile_near_limit"] = (
        ch_upper.isin(["WEB", "MOBILE"]) &
        (txns["account_tier_limit_utilization"] > 0.5)
    ).astype(float)

    # Social engineering: amount > 8x customer average
    txns["amount_above_8x_avg"] = (
        (txns["amount_deviation_from_peer"] > 8.0).astype(float)
    )

    # Mule account: round amount between ₦100k and ₦1M
    txns["amount_round_100k"] = (
        ((amt % 100_000 == 0) & (amt >= 100_000) & (amt <= 1_000_000))
        .astype(float)
    )

    # ---- Assemble final matrix ----
    missing = [c for c in FEATURE_NAMES if c not in txns.columns]
    if missing:
        raise ValueError(f"Missing feature columns: {missing}")

    X = (
        txns[FEATURE_NAMES]
        .astype(np.float32)
        .replace([np.inf, -np.inf], 0)
        .fillna(0)
        .values
    )
    y = txns["is_fraud"].astype(np.int32).values

    print(f"   ✅ Feature matrix: {X.shape}, fraud rate: {y.mean():.3%}")
    return X, y

# ============================================================
# PUBLIC API — SINGLE (inference)
# ============================================================

def compute_features_single(txn: dict, history: pd.DataFrame = None) -> np.ndarray:
    """Compute the 20-feature vector for a SINGLE transaction at inference."""
    feats = np.zeros(FEATURE_DIM, dtype=np.float32)

    amount = float(txn.get("amount", 0)) or 0.01
    channel = str(txn.get("channel", "TRANSFER")).upper()
    ts = pd.to_datetime(txn.get("timestamp", datetime.utcnow()))
    daily_limit = float(txn.get("customer_daily_limit", 50_000)) or 50_000
    avg_90d = float(txn.get("customer_avg_amount_90d", 0)) or 1.0
    cp_age = float(txn.get("counterparty_account_age_days", 365)) or 365
    kyc_tier = float(txn.get("customer_kyc_tier", 1))

    tier_util = min(amount / max(daily_limit, 1), 1.0)
    amount_dev = min(amount / max(avg_90d, 1), 100)

    feats[FEATURE_INDEX["amount_deviation_from_peer"]] = amount_dev
    feats[FEATURE_INDEX["amount_zscore_90d"]] = float(np.clip((amount - avg_90d) / max(avg_90d * 0.5, 1), -10, 10))
    feats[FEATURE_INDEX["location_anomaly_km"]] = 0.0
    feats[FEATURE_INDEX["account_tier_limit_utilization"]] = tier_util
    feats[FEATURE_INDEX["amount_above_customer_10x"]] = 1.0 if amount > 10 * avg_90d else 0.0
    feats[FEATURE_INDEX["amount_near_threshold"]] = 1.0 if (4_500_000 <= amount <= 4_999_999) else 0.0
    feats[FEATURE_INDEX["device_fingerprint_change"]] = 0.0
    feats[FEATURE_INDEX["is_new_device_high_value"]] = 0.0
    feats[FEATURE_INDEX["round_amount_flag"]] = (
        1.0 if ((amount % 100_000 == 0 and amount >= 100_000) or
                (amount % 50_000 == 0 and amount >= 50_000)) else 0.0
    )
    feats[FEATURE_INDEX["channel_switching_score"]] = 0.0
    feats[FEATURE_INDEX["is_ussd_high_value"]] = 1.0 if (channel == "USSD" and amount > 500_000) else 0.0
    feats[FEATURE_INDEX["ussd_frequency"]] = 1.0 if channel == "USSD" else 0.0
    feats[FEATURE_INDEX["beneficiary_bank_differs"]] = 0.0
    feats[FEATURE_INDEX["pep_sanctions_match"]] = float(txn.get("pep_sanctions_match", 0))
    feats[FEATURE_INDEX["pos_to_transfer_ratio"]] = 1.0 if channel == "POS" else 0.0

    # New features
    feats[FEATURE_INDEX["amount_in_4900k_range"]] = 1.0 if (4_900_000 <= amount <= 4_999_999) else 0.0
    feats[FEATURE_INDEX["is_ussd_near_limit"]] = 1.0 if (channel == "USSD" and tier_util > 0.7) else 0.0
    feats[FEATURE_INDEX["is_web_mobile_near_limit"]] = 1.0 if (channel in ("WEB", "MOBILE") and tier_util > 0.5) else 0.0
    feats[FEATURE_INDEX["amount_above_8x_avg"]] = 1.0 if amount_dev > 8.0 else 0.0
    feats[FEATURE_INDEX["amount_round_100k"]] = 1.0 if ((amount % 100_000 == 0) and (100_000 <= amount <= 1_000_000)) else 0.0

    return feats.reshape(1, -1)


# ============================================================
# HELPERS
# ============================================================

def _festive_multiplier(ts) -> float:
    month, day = ts.month, ts.day
    if month == 12 and day >= 15:
        return 3.0
    if month == 1 and day <= 15:
        return 2.5
    if month in (4, 5, 6, 7):
        return 1.2
    if month == 10 and day <= 5:
        return 1.3
    return 1.0