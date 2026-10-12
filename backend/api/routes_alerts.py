from fastapi import APIRouter, Depends, HTTPException, Query
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

from core.security import get_current_user, require_role, require_permission
from core.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc
from data.schemas import Alert, AlertStatus, RiskLevel, Feedback, FeedbackCreate

router = APIRouter()


class AlertListResponse(BaseModel):
    alerts: List[dict]
    pagination: dict


@router.get("/alerts", response_model=AlertListResponse)
async def list_alerts(
    status: Optional[AlertStatus] = Query(None),
    risk_level: Optional[RiskLevel] = Query(None),
    assigned_to: Optional[str] = Query(None),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    sort: str = Query("-timestamp"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    query = select(Alert)
    
    if status:
        query = query.where(Alert.status == status)
    if risk_level:
        query = query.where(Alert.risk_level == risk_level)
    if assigned_to:
        query = query.where(Alert.assigned_to == assigned_to)
    if start_date:
        query = query.where(Alert.timestamp >= start_date)
    if end_date:
        query = query.where(Alert.timestamp <= end_date)
    
    if sort.startswith("-"):
        query = query.order_by(desc(getattr(Alert, sort[1:])))
    else:
        query = query.order_by(getattr(Alert, sort))
    
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query)
    
    query = query.offset((page - 1) * size).limit(size)
    result = await db.execute(query)
    alerts = result.scalars().all()
    
    alert_list = []
    for alert in alerts:
        alert_list.append({
            "alert_id": alert.alert_id,
            "transaction_id": alert.transaction_id,
            "customer_id": alert.customer_id,
            "timestamp": alert.timestamp.isoformat(),
            "amount": alert.amount,
            "anomaly_score": alert.anomaly_score,
            "risk_level": alert.risk_level.value,
            "status": alert.status.value,
            "assigned_to": str(alert.assigned_to) if alert.assigned_to else None,
            "fraud_type_prediction": alert.fraud_type_prediction.value if alert.fraud_type_prediction else None,
            "confidence": alert.confidence,
        })
    
    return AlertListResponse(
        alerts=alert_list,
        pagination={
            "page": page,
            "size": size,
            "total": total,
            "pages": (total + size - 1) // size,
        }
    )


@router.get("/alerts/{alert_id}")
async def get_alert(
    alert_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Alert).where(Alert.alert_id == alert_id))
    alert = result.scalar_one_or_none()
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    return {
        "alert_id": alert.alert_id,
        "transaction_id": alert.transaction_id,
        "customer_id": alert.customer_id,
        "timestamp": alert.timestamp.isoformat(),
        "amount": alert.amount,
        "anomaly_score": alert.anomaly_score,
        "risk_level": alert.risk_level.value,
        "status": alert.status.value,
        "assigned_to": str(alert.assigned_to) if alert.assigned_to else None,
        "fraud_type_prediction": alert.fraud_type_prediction.value if alert.fraud_type_prediction else None,
        "confidence": alert.confidence,
        "explanation": alert.explanation,
    }


@router.get("/alerts/{alert_id}/explanation")
async def get_alert_explanation(
    alert_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Alert).where(Alert.alert_id == alert_id))
    alert = result.scalar_one_or_none()
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    # In production, fetch transaction and generate explanation
    return {
        "alert_id": alert_id,
        "explanation": {
            "summary": "Transaction flagged due to unusual velocity and structuring pattern",
            "primary_reasons": [
                {
                    "feature": "txn_velocity_1h",
                    "value": 8,
                    "baseline": 1.2,
                    "shap_value": 0.34,
                    "description": "8 transactions in 1 hour vs 30-day average of 1.2/hour"
                },
                {
                    "feature": "round_amount_flag",
                    "value": True,
                    "shap_value": 0.28,
                    "description": "Amount ₦499,000 ends in 9000 - consistent with structuring below ₦500k reporting threshold"
                }
            ],
            "cbn_reason_codes": ["AML-001", "AML-004"],
            "model_contributions": {
                "isolation_forest": 0.42,
                "autoencoder": 0.28,
                "xgboost_classifier": 0.30
            },
            "generated_at": datetime.utcnow().isoformat()
        }
    }


@router.post("/alerts/{alert_id}/feedback")
async def submit_feedback(
    alert_id: str,
    feedback: FeedbackCreate,
    current_user: dict = Depends(require_permission("feedback:create")),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Alert).where(Alert.alert_id == alert_id))
    alert = result.scalar_one_or_none()
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    if feedback.decision == "FALSE_POSITIVE":
        alert.status = AlertStatus.CLOSED_FP
    elif feedback.decision == "TRUE_POSITIVE":
        alert.status = AlertStatus.CLOSED_TP
    elif feedback.decision == "ESCALATE":
        alert.status = AlertStatus.ESCALATED
    elif feedback.decision == "NEED_MORE_INFO":
        alert.status = AlertStatus.INVESTIGATING
    
    fb = Feedback(
        alert_id=alert_id,
        analyst_id=current_user.id,
        decision=feedback.decision,
        reason=feedback.reason,
        confidence=feedback.confidence,
    )
    db.add(fb)
    await db.commit()
    
    return {
        "status": "recorded",
        "feedback_id": str(fb.id),
        "model_update_queued": feedback.decision == "FALSE_POSITIVE"
    }