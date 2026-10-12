import pytest
import numpy as np
from ml.explain import explainer, EXPLANATION_TEMPLATES


def test_explanation_templates():
    assert "txn_velocity_1h" in EXPLANATION_TEMPLATES
    assert "round_amount_flag" in EXPLANATION_TEMPLATES
    assert "pep_sanctions_match" in EXPLANATION_TEMPLATES


def test_explainer_initialization():
    assert explainer.iforest is not None
    assert explainer.ae_session is not None
    assert explainer.xgb is not None


def test_explain_output_structure():
    features = np.random.randn(len(explainer.if_explainer.expected_value))
    transaction = {
        "amount": 250000,
        "channel": "TRANSFER",
        "device_id": "DEV_TEST123",
    }
    
    result = explainer.explain(features, transaction)
    
    assert "summary" in result
    assert "primary_reasons" in result
    assert "cbn_reason_codes" in result
    assert "model_contributions" in result
    assert len(result["primary_reasons"]) <= 5
    assert all("feature" in r for r in result["primary_reasons"])
    assert all("shap_value" in r for r in result["primary_reasons"])
    assert all("description" in r for r in result["primary_reasons"])