import numpy as np
import pandas as pd
from typing import Tuple, List
from datetime import datetime

FEATURE_NAMES = [
    "amount_zscore_90d",
    "amount_deviation_from_peer",
    "txn_velocity_1h",
    "txn_velocity_24h",
    "unique_counterparties_24h",
    "counterparty_risk_score",
    "channel_switching_score",
    "time_since_last_txn",
    "hour_of_day_anomaly",
    "day_of_week_anomaly",
    "salary_cycle_proximity",
    "festive_season_multiplier",
    "pos_to_transfer_ratio",
    "ussd_frequency",
    "beneficiary_account_age",
    "beneficiary_kyc_tier",
    "transaction_purpose_code",
    "device_fingerprint_change",
    "location_anomaly_km",
    "bvn_linked_accounts_count",
    "nin_verification_status",
    "account_tier_limit_utilization",
    "pep_sanctions_match",
    "round_amount_flag",
    "rapid_succession_flag",
]


def compute_features(transactions: pd.DataFrame, customers: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
    txns = transactions.copy()
    txns = txns.merge(customers, on="customer_id", how="left")
    txns = txns.sort_values(["customer_id", "timestamp"])
    
    features_list = []
    
    for cust_id, group in txns.groupby("customer_id"):
        group = group.reset_index(drop=True)
        cust_features = _compute_customer_features(group, cust_id)
        features_list.append(cust_features)
    
    X = np.vstack(features_list)
    y = txns["is_fraud"].values.astype(int)
    
    return X, y


def compute_single_features(transaction: dict) -> np.ndarray:
    features = np.zeros(len(FEATURE_NAMES))
    
    amount = transaction.get("amount", 0)
    channel = transaction.get("channel", "TRANSFER")
    timestamp = transaction.get("timestamp", datetime.utcnow())
    
    if isinstance(timestamp, str):
        timestamp = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    
    features[FEATURE_NAMES.index("round_amount_flag")] = 1.0 if amount % 100000 == 0 and amount >= 100000 else 0.0
    features[FEATURE_NAMES.index("salary_cycle_proximity")] = _salary_proximity(timestamp)
    features[FEATURE_NAMES.index("festive_season_multiplier")] = _festive_multiplier(timestamp)
    features[FEATURE_NAMES.index("pep_sanctions_match")] = transaction.get("pep_sanctions_match", 0)
    
    return features


def _compute_customer_features(group: pd.DataFrame, cust_id: str) -> np.ndarray:
    n = len(group)
    feats = np.zeros((n, len(FEATURE_NAMES)))
    
    for i, row in group.iterrows():
        idx = i - group.index[0]
        
        feats[idx, FEATURE_NAMES.index("amount_zscore_90d")] = _amount_zscore(group, idx)
        feats[idx, FEATURE_NAMES.index("txn_velocity_1h")] = _velocity_1h(group, idx)
        feats[idx, FEATURE_NAMES.index("txn_velocity_24h")] = _velocity_24h(group, idx)
        feats[idx, FEATURE_NAMES.index("unique_counterparties_24h")] = _unique_counterparties_24h(group, idx)
        feats[idx, FEATURE_NAMES.index("round_amount_flag")] = _round_amount_flag(row)
        feats[idx, FEATURE_NAMES.index("salary_cycle_proximity")] = _salary_proximity(row["timestamp"])
        feats[idx, FEATURE_NAMES.index("festive_season_multiplier")] = _festive_multiplier(row["timestamp"])
        feats[idx, FEATURE_NAMES.index("channel_switching_score")] = _channel_switching(group, idx)
        feats[idx, FEATURE_NAMES.index("device_fingerprint_change")] = _device_change(group, idx)
        feats[idx, FEATURE_NAMES.index("location_anomaly_km")] = _location_anomaly(group, idx)
        feats[idx, FEATURE_NAMES.index("pep_sanctions_match")] = row.get("pep_sanctions_match", 0)
        feats[idx, FEATURE_NAMES.index("account_tier_limit_utilization")] = _tier_utilization(group, idx, row)
        
    return feats


def _amount_zscore(group: pd.DataFrame, idx: int, window: int = 90) -> float:
    if idx < 2:
        return 0.0
    historical = group.iloc[max(0, idx-window):idx]["amount"].values
    if len(historical) < 2:
        return 0.0
    mean, std = historical.mean(), historical.std()
    if std == 0:
        return 0.0
    return (group.iloc[idx]["amount"] - mean) / std


def _velocity_1h(group: pd.DataFrame, idx: int) -> float:
    current_time = group.iloc[idx]["timestamp"]
    window_start = current_time - pd.Timedelta(hours=1)
    mask = (group["timestamp"] >= window_start) & (group["timestamp"] <= current_time)
    return float(mask.sum())


def _velocity_24h(group: pd.DataFrame, idx: int) -> float:
    current_time = group.iloc[idx]["timestamp"]
    window_start = current_time - pd.Timedelta(hours=24)
    mask = (group["timestamp"] >= window_start) & (group["timestamp"] <= current_time)
    return float(mask.sum())


def _unique_counterparties_24h(group: pd.DataFrame, idx: int) -> float:
    current_time = group.iloc[idx]["timestamp"]
    window_start = current_time - pd.Timedelta(hours=24)
    mask = (group["timestamp"] >= window_start) & (group["timestamp"] <= current_time)
    return float(group[mask]["beneficiary_account"].nunique())


def _round_amount_flag(row: pd.Series) -> float:
    amount = row["amount"]
    return 1.0 if (amount % 100000 == 0 and amount >= 100000) or (amount % 50000 == 0 and amount >= 50000) else 0.0


def _salary_proximity(timestamp: pd.Timestamp) -> float:
    day = timestamp.day
    if 25 <= day <= 30:
        return min(day - 24, 30 - day + 1) / 6.0
    return 0.0


def _festive_multiplier(timestamp: pd.Timestamp) -> float:
    month, day = timestamp.month, timestamp.day
    if month == 12 and day >= 15:
        return 3.0
    if month == 1 and day <= 15:
        return 2.5
    return 1.0


def _channel_switching(group: pd.DataFrame, idx: int, window: int = 20) -> float:
    if idx < 2:
        return 0.0
    recent = group.iloc[max(0, idx-window):idx]["channel"].values
    if len(recent) == 0:
        return 0.0
    _, counts = np.unique(recent, return_counts=True)
    probs = counts / len(recent)
    entropy = -np.sum(probs * np.log(probs + 1e-10))
    return entropy / np.log(len(ChannelType))


def _device_change(group: pd.DataFrame, idx: int) -> float:
    if idx == 0:
        return 0.0
    return 1.0 if group.iloc[idx]["device_id"] != group.iloc[idx-1]["device_id"] else 0.0


def _location_anomaly(group: pd.DataFrame, idx: int) -> float:
    if idx == 0:
        return 0.0
    return 1.0 if group.iloc[idx]["location"] != group.iloc[idx-1]["location"] else 0.0


def _tier_utilization(group: pd.DataFrame, idx: int, row: pd.Series) -> float:
    daily_limit = row.get("daily_limit", 50000)
    current_time = row["timestamp"]
    day_start = current_time.replace(hour=0, minute=0, second=0, microsecond=0)
    mask = (group["timestamp"] >= day_start) & (group["timestamp"] <= current_time)
    daily_total = group[mask]["amount"].sum()
    return min(daily_total / daily_limit, 1.0) if daily_limit > 0 else 0.0


# Need to import ChannelType
from data.schemas import ChannelType