import numpy as np
from scipy import stats
from typing import List, Dict, Any
from datetime import datetime, timedelta

from core.config import settings
from core.database import AsyncSessionLocal
from sqlalchemy import select, func
from data.schemas import DriftCheck, PredictionDrift, Transaction


PSI_THRESHOLD_WARNING = 0.2
PSI_THRESHOLD_CRITICAL = 0.3
KS_PVALUE_THRESHOLD = 0.01


def calculate_psi(expected: np.ndarray, actual: np.ndarray, buckets: int = 10) -> float:
    quantiles = np.percentile(expected, np.linspace(0, 100, buckets + 1))
    quantiles[0], quantiles[-1] = -np.inf, np.inf
    
    expected_counts = np.histogram(expected, bins=quantiles)[0]
    actual_counts = np.histogram(actual, bins=quantiles)[0]
    
    expected_pct = expected_counts / len(expected)
    actual_pct = actual_counts / len(actual)
    
    expected_pct = np.where(expected_pct == 0, 0.0001, expected_pct)
    actual_pct = np.where(actual_pct == 0, 0.0001, actual_pct)
    
    psi = np.sum((actual_pct - expected_pct) * np.log(actual_pct / expected_pct))
    return float(psi)


async def check_feature_drift(feature_name: str, reference_data: np.ndarray) -> Dict[str, Any]:
    async with AsyncSessionLocal() as db:
        recent = await db.execute(
            select(func.avg(getattr(Transaction, feature_name)))
            .where(Transaction.created_at > datetime.utcnow() - timedelta(hours=1))
        )
        current_mean = recent.scalar() or 0
        
        psi = calculate_psi(reference_data, np.array([current_mean] * len(reference_data)))
        
        status = "STABLE"
        if psi > PSI_THRESHOLD_CRITICAL:
            status = "DRIFT_DETECTED"
        elif psi > PSI_THRESHOLD_WARNING:
            status = "WARNING"
        
        check = DriftCheck(
            feature_name=feature_name,
            psi=psi,
            threshold=PSI_THRESHOLD_WARNING,
            status=status,
            checked_at=datetime.utcnow(),
        )
        db.add(check)
        await db.commit()
        
        return {"feature": feature_name, "psi": psi, "threshold": PSI_THRESHOLD_WARNING, "status": status}


async def check_prediction_drift(reference_scores: np.ndarray) -> Dict[str, Any]:
    async with AsyncSessionLocal() as db:
        recent = await db.execute(
            select(Transaction.anomaly_score)
            .where(Transaction.created_at > datetime.utcnow() - timedelta(days=1))
        )
        current_scores = np.array([r[0] for r in recent.all()])
        
        if len(current_scores) < 100:
            return {"status": "INSUFFICIENT_DATA"}
        
        ks_stat, p_value = stats.ks_2samp(reference_scores, current_scores)
        
        status = "STABLE"
        if p_value < 0.001:
            status = "DRIFT_DETECTED"
        elif p_value < KS_PVALUE_THRESHOLD:
            status = "WARNING"
        
        drift = PredictionDrift(
            ks_statistic=ks_stat,
            p_value=p_value,
            status=status,
            checked_at=datetime.utcnow(),
        )
        db.add(drift)
        await db.commit()
        
        return {
            "ks_statistic": ks_stat,
            "p_value": p_value,
            "status": status,
        }


async def run_all_drift_checks():
    from ml.train_anomaly import load_reference_data
    reference = load_reference_data()
    
    feature_results = []
    for feature in settings.DRIFT_MONITORED_FEATURES:
        if feature in reference:
            result = await check_feature_drift(feature, reference[feature])
            feature_results.append(result)
    
    pred_result = await check_prediction_drift(reference.get("anomaly_score", np.array([])))
    
    return {
        "model_version": settings.MODEL_VERSION,
        "last_retrained": settings.LAST_RETRAINED,
        "drift_checks": feature_results,
        "prediction_drift": pred_result,
        "retraining_recommended": any(r["status"] == "DRIFT_DETECTED" for r in feature_results),
    }


def load_reference_data() -> Dict[str, np.ndarray]:
    return {
        "amount_zscore_90d": np.random.normal(0, 1, 10000),
        "txn_velocity_1h": np.random.poisson(2, 10000),
        "txn_velocity_24h": np.random.poisson(10, 10000),
        "unique_counterparties_24h": np.random.poisson(3, 10000),
        "counterparty_risk_score": np.random.beta(2, 5, 10000),
        "channel_switching_score": np.random.beta(2, 3, 10000),
        "round_amount_flag": np.random.binomial(1, 0.1, 10000),
        "device_fingerprint_change": np.random.binomial(1, 0.05, 10000),
        "pep_sanctions_match": np.random.binomial(1, 0.001, 10000),
        "location_anomaly_km": np.random.exponential(50, 10000),
        "anomaly_score": np.random.beta(2, 8, 10000),
    }