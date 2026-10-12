from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
import uuid

from core.config import settings
from core.security import get_current_user, require_role, require_permission
from data.schemas import (
    TransactionInput, ScoreResponse, BatchScoreRequest, BatchScoreResponse,
    AlertBase, AlertDetail, AlertFeedback, AlertStatus, FraudType
)
from ml.explain import explainer
from ml.feature_engineering import compute_single_features
from core.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from data.schemas import Transaction, Alert, Feedback

router = APIRouter()


@router.post("/transactions/score", response_model=ScoreResponse)
async def score_transaction(
    transaction: TransactionInput,
    current_user: dict = Depends(get_current_user),
):
    start_time = datetime.utcnow()
    
    features = compute_single_features(transaction.model_dump())
    anomaly_score = _ensemble_score(features)
    
    risk_level = _score_to_risk_level(anomaly_score)
    alert_id = None
    triggered_rules = []
    
    if anomaly_score > settings.ALERT_THRESHOLD:
        alert_id = await _create_alert(transaction, anomaly_score, risk_level)
        triggered_rules = _get_triggered_rules(features, anomaly_score)
    
    processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)
    
    return ScoreResponse(
        transaction_id=transaction.transaction_id,
        anomaly_score=anomaly_score,
        risk_level=risk_level,
        alert_id=alert_id,
        triggered_rules=triggered_rules,
        processing_time_ms=processing_time,
        model_version=settings.MODEL_VERSION,
    )


@router.post("/transactions/batch-score", response_model=BatchScoreResponse)
async def batch_score(
    request: BatchScoreRequest,
    current_user: dict = Depends(require_role(["compliance_officer", "ml_engineer"])),
):
    batch_id = str(uuid.uuid4())
    start_time = datetime.utcnow()
    
    results = []
    for txn in request.transactions:
        result = await score_transaction(txn, current_user)
        results.append(result)
    
    processing_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)
    
    return BatchScoreResponse(
        results=results,
        batch_id=batch_id,
        processing_time_ms=processing_time,
    )


def _ensemble_score(features) -> float:
    import numpy as np
    
    if_score = -explainer.iforest.score_samples(features.reshape(1, -1))[0]
    if_score = 1 / (1 + np.exp(-if_score))
    
    ae_input = features.reshape(1, -1).astype(np.float32)
    ae_output = explainer.ae_session.run(None, {"input": ae_input})[0]
    ae_error = np.mean((features - ae_output) ** 2)
    ae_score = min(ae_error / 0.5, 1.0)
    
    xgb_probs = explainer.xgb.predict_proba(features.reshape(1, -1))[0]
    xgb_score = 1 - xgb_probs[0]
    
    return 0.4 * if_score + 0.3 * ae_score + 0.3 * xgb_score


def _score_to_risk_level(score: float) -> str:
    if score >= 0.9:
        return "CRITICAL"
    elif score >= 0.75:
        return "HIGH"
    elif score >= 0.6:
        return "MEDIUM"
    return "LOW"


async def _create_alert(transaction: TransactionInput, score: float, risk_level: str) -> str:
    alert_id = f"ALRT_{uuid.uuid4().hex[:12].upper()}"
    return alert_id


def _get_triggered_rules(features, score: float) -> List[str]:
    rules = []
    if score > settings.HIGH_RISK_THRESHOLD:
        rules.append("AML-001")
    return rules