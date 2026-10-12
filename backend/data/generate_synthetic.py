import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from faker import Faker
import hashlib

fake = Faker('en_NG')
np.random.seed(42)

NIGERIAN_BANKS = ['Zenith', 'GTBank', 'Access', 'UBA', 'FirstBank', 'FCMB', 'Stanbic', 'Fidelity', 'Union', 'Wema']
NIGERIAN_STATES = ['Lagos', 'FCT', 'Rivers', 'Kano', 'Oyo', 'Kaduna', 'Delta', 'Edo', 'Ogun', 'Enugu']
CHANNELS = ['POS', 'TRANSFER', 'USSD', 'ATM', 'WEB', 'MOBILE']
CHANNEL_WEIGHTS = [0.45, 0.30, 0.15, 0.05, 0.03, 0.02]
FRAUD_TYPOLOGIES = ['structuring', 'sim_swap', 'account_takeover', 'social_engineering', 'mule_account', 'insider_fraud']


def generate_customer_base(n_customers=5000):
    customers = []
    for i in range(n_customers):
        kyc_tier = np.random.choice([1, 2, 3], p=[0.4, 0.35, 0.25])
        tier_limits = {1: 50000, 2: 200000, 3: 5000000}
        customers.append({
            'customer_id': f'CUST_{i:07d}',
            'bvn': hashlib.md5(f'{i}{fake.name()}'.encode()).hexdigest()[:11],
            'nin_verified': np.random.choice([True, False], p=[0.7, 0.3]),
            'kyc_tier': kyc_tier,
            'daily_limit': tier_limits[kyc_tier],
            'pep_flag': np.random.choice([True, False], p=[0.005, 0.995]),
            'account_age_days': np.random.randint(30, 3650),
            'typical_hourly_volume': np.random.poisson(2),
            'preferred_channels': np.random.choice(CHANNELS, size=np.random.randint(1, 4), replace=False).tolist(),
            'home_state': np.random.choice(NIGERIAN_STATES),
            'occupation': np.random.choice(['salary_earner', 'trader', 'business_owner', 'student', 'pensioner', 'diaspora']),
            'salary_day': np.random.randint(25, 31) if np.random.random() < 0.6 else None,
            'avg_txn_amount': np.random.lognormal(10, 1.5),
        })
    return pd.DataFrame(customers)


def generate_transactions(customers, n_transactions=100000, fraud_rate=0.05):
    n_fraud = int(n_transactions * fraud_rate)
    n_normal = n_transactions - n_fraud
    
    transactions = []
    base_date = datetime(2025, 1, 1)
    
    for _ in range(n_normal):
        cust = customers.sample(1).iloc[0]
        txn = generate_normal_transaction(cust, base_date)
        transactions.append(txn)
    
    for _ in range(n_fraud):
        cust = customers.sample(1).iloc[0]
        txn = generate_fraud_transaction(cust, base_date)
        transactions.append(txn)
    
    df = pd.DataFrame(transactions)
    df = df.sort_values('timestamp').reset_index(drop=True)
    return df


def generate_normal_transaction(customer, base_date):
    day_offset = np.random.randint(0, 365)
    hour = np.random.choice(range(24), p=hourly_distribution(customer['occupation']))
    
    date = base_date + timedelta(days=day_offset)
    festive_multiplier = get_festive_multiplier(date)
    
    channel = np.random.choice(CHANNELS, p=CHANNEL_WEIGHTS)
    
    base_amount = customer['avg_txn_amount'] * festive_multiplier
    amount = np.random.lognormal(np.log(base_amount), 0.8)
    amount = round(amount, -2)
    
    beneficiary_bank = np.random.choice(NIGERIAN_BANKS)
    beneficiary_account = f'{np.random.randint(1000000000, 9999999999)}'
    
    return {
        'transaction_id': f'TXN_{fake.uuid4()[:12].upper()}',
        'customer_id': customer['customer_id'],
        'timestamp': date.replace(hour=hour, minute=np.random.randint(0, 60), second=np.random.randint(0, 60)),
        'amount': max(100, amount),
        'channel': channel,
        'beneficiary_bank': beneficiary_bank,
        'beneficiary_account': beneficiary_account,
        'beneficiary_name': fake.name(),
        'narration': generate_narration(customer['occupation']),
        'is_fraud': False,
        'fraud_type': 'benign',
        'device_id': f'DEV_{hashlib.md5(customer["customer_id"].encode()).hexdigest()[:8]}',
        'location': customer['home_state'],
        'pep_sanctions_match': 0,
    }


def generate_fraud_transaction(customer, base_date):
    fraud_type = np.random.choice(FRAUD_TYPOLOGIES)
    day_offset = np.random.randint(0, 365)
    date = base_date + timedelta(days=day_offset)
    
    txn = generate_normal_transaction(customer, base_date)
    txn['timestamp'] = date.replace(hour=np.random.randint(0, 24), minute=np.random.randint(0, 60))
    txn['is_fraud'] = True
    txn['fraud_type'] = fraud_type
    
    if fraud_type == 'structuring':
        txn['amount'] = np.random.choice([490000, 495000, 499000, 500000])
        txn['narration'] = 'Payment for goods'
    elif fraud_type == 'sim_swap':
        txn['device_id'] = f'DEV_{fake.uuid4()[:8].upper()}'
        txn['channel'] = 'USSD'
        txn['amount'] = customer['daily_limit'] * np.random.uniform(0.8, 1.0)
    elif fraud_type == 'account_takeover':
        txn['channel'] = np.random.choice(['WEB', 'MOBILE'])
        txn['location'] = np.random.choice([s for s in NIGERIAN_STATES if s != customer['home_state']])
        txn['amount'] = customer['daily_limit'] * np.random.uniform(0.5, 1.0)
    elif fraud_type == 'mule_account':
        txn['beneficiary_account'] = f'{np.random.randint(1000000000, 9999999999)}'
        txn['beneficiary_bank'] = np.random.choice(NIGERIAN_BANKS)
        txn['amount'] = np.random.uniform(100000, 1000000)
    
    return txn


def hourly_distribution(occupation):
    if occupation == 'salary_earner':
        return [0.01]*6 + [0.05]*2 + [0.08]*8 + [0.05]*4 + [0.02]*4
    elif occupation == 'trader':
        return [0.01]*6 + [0.06]*4 + [0.07]*8 + [0.06]*4 + [0.01]*2
    else:
        return [0.02]*24


def get_festive_multiplier(date):
    month, day = date.month, date.day
    if month == 12 and day >= 15: return 3.0
    if month == 1 and day <= 15: return 2.5
    if month in [4, 5, 6, 7]: return 1.2
    return 1.0


def generate_narration(occupation):
    templates = {
        'salary_earner': ['Salary - {month}', 'Transfer to savings', 'POS - Shoprite', 'Data subscription'],
        'trader': ['Goods payment - {market}', 'Customer settlement', 'POS - Market', 'Restocking'],
        'business_owner': ['Invoice payment', 'Supplier settlement', 'Salary disbursement', 'Tax payment'],
    }
    return np.random.choice(templates.get(occupation, ['Transfer', 'Payment']))


if __name__ == '__main__':
    print("Generating customer base...")
    customers = generate_customer_base(5000)
    print(f"Generated {len(customers)} customers")
    
    print("Generating transactions...")
    transactions = generate_transactions(customers, 100000, 0.05)
    print(f"Generated {len(transactions)} transactions ({transactions['is_fraud'].sum()} fraud)")
    
    customers.to_parquet('data/customers.parquet', index=False)
    transactions.to_parquet('data/transactions.parquet', index=False)
    print("Saved to data/")