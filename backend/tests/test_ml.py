import pytest
import numpy as np
from ml.feature_engineering import compute_features, FEATURE_NAMES
from data.generate_synthetic import generate_customer_base, generate_transactions


def test_feature_computation():
    customers = generate_customer_base(100)
    transactions = generate_transactions(customers, 1000, 0.05)
    
    X, y = compute_features(transactions, customers)
    
    assert X.shape[0] == len(transactions)
    assert X.shape[1] == len(FEATURE_NAMES)
    assert y.shape[0] == len(transactions)
    assert set(np.unique(y)) <= {0, 1}


def test_feature_names():
    assert len(FEATURE_NAMES) >= 25
    assert "amount_zscore_90d" in FEATURE_NAMES
    assert "txn_velocity_1h" in FEATURE_NAMES
    assert "round_amount_flag" in FEATURE_NAMES