"""
SentinelAML — Alert Routes
============================

In-memory alert store for demo mode. No database required.
"""

from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel


router = APIRouter()


# ============================================================
# IN-MEMORY DEMO DATA
# ============================================================

def _make_demo_alerts():
    """Generate 12 realistic demo alerts."""
    now = datetime.utcnow()
    rows = [
        (0.98, "CRITICAL", "open",
         "🚨 FLAGGED: Amount is 33x customer median + ₦4.9M–₦4.99M structuring band",
         ["AML-004", "AML-008"]),
        (0.94, "CRITICAL", "investigating",
         "🚨 FLAGGED: USSD near daily limit + new device + 03:15 timestamp",
         ["AML-015", "AML-007"]),
        (0.89, "HIGH", "open",
         "🚨 FLAGGED: 9.6x customer median + USSD near limit — SIM swap pattern",
         ["AML-008", "AML-015"]),
        (0.85, "HIGH", "escalated",
         "🚨 FLAGGED: Beneficiary bank atypical + amount 8x customer avg",
         ["AML-018", "AML-008"]),
        (0.78, "HIGH", "open",
         "🚨 FLAGGED: Multiple rapid transactions + device fingerprint change",
         ["AML-007", "AML-001"]),
        (0.72, "HIGH", "investigating",
         "⚠️ Round amount ₦4,950,000 — possible structuring",
         ["AML-004"]),
        (0.65, "MEDIUM", "open",
         "⚠️ Amount deviates 6σ from customer baseline",
         ["AML-008"]),
        (0.58, "MEDIUM", "open",
         "⚠️ Multiple counterparties in 24h — possible mule activity",
         ["AML-012"]),
        (0.52, "MEDIUM", "resolved",
         "⚠️ Unusual channel switching pattern",
         ["AML-015"]),
        (0.45, "MEDIUM", "false_positive",
         "Amount near threshold but within normal pattern",
         ["AML-004"]),
        (0.38, "LOW", "resolved",
         "Minor deviation from customer baseline",
         ["AML-008"]),
        (0.25, "LOW", "false_positive",
         "Round amount but consistent with history",
         ["AML-004"]),
    ]
    alerts = []
    for i, (score, level, status, summary, codes) in enumerate(rows):
        alerts.append({
            "alert_id": f"ALERT-{i+1:04d}",
            "transaction_id": f"TXN-DEMO-{i+1:04d}",
            "customer_id": f"CUST_{1000+i:07d}",
            "risk_score": score,
            "risk_level": level,
            "status": status,
            "summary": summary,
            "cbn_reason_codes": codes,
            "created_at": (now - timedelta(hours=i * 2)).isoformat() + "Z",
        })
    return alerts


# ---- Module-level alert store (populated at import time) ----
_DEMO_ALERTS = _make_demo_alerts()


def add_alert(alert: dict) -> dict:
    """Add a new alert to the shared store."""
    _DEMO_ALERTS.insert(0, alert)
    return alert


def get_alerts() -> list:
    """Return all alerts."""
    return _DEMO_ALERTS


# ============================================================
# RESPONSE SCHEMAS
# ============================================================

class AlertListResponse(BaseModel):
    alerts: list
    pagination: dict


class FeedbackCreate(BaseModel):
    alert_id: str
    feedback: str
    notes: Optional[str] = None
    analyst_id: str

    model_config = {"protected_namespaces": ()}


# ============================================================
# ENDPOINTS
# ============================================================

@router.get("/alerts", response_model=AlertListResponse)
async def list_alerts(
    status: Optional[str] = Query(None),
    risk_level: Optional[str] = Query(None),
    assigned_to: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    sort: str = Query("-timestamp"),
):
    """Return a paginated list of alerts."""
    status = status or None
    risk_level = risk_level or None

    filtered = _DEMO_ALERTS[:]
    if status:
        filtered = [a for a in filtered if a["status"] == status]
    if risk_level:
        filtered = [a for a in filtered if a["risk_level"].lower() == risk_level.lower()]

    total = len(filtered)
    start = (page - 1) * size
    end = start + size
    page_items = filtered[start:end]

    return {
        "alerts": page_items,
        "pagination": {
            "total": total,
            "page": page,
            "size": size,
            "pages": max(1, (total + size - 1) // size),
        },
    }


@router.get("/alerts/{alert_id}")
async def get_alert(alert_id: str):
    """Return a single alert by ID."""
    for a in _DEMO_ALERTS:
        if a["alert_id"] == alert_id:
            return a
    raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")


@router.get("/alerts/{alert_id}/explanation")
async def get_alert_explanation(alert_id: str):
    """Return the SHAP explanation for an alert."""
    for a in _DEMO_ALERTS:
        if a["alert_id"] == alert_id:
            return {
                "alert_id": alert_id,
                "explanation": a["summary"],
                "cbn_reason_codes": a["cbn_reason_codes"],
                "shap_factors": [
                    {"feature": "amount_deviation_from_peer", "impact": 0.42},
                    {"feature": "amount_zscore_90d", "impact": 0.28},
                    {"feature": "is_ussd_near_limit", "impact": 0.17},
                ],
            }
    raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")


@router.post("/alerts/{alert_id}/feedback")
async def submit_feedback(alert_id: str, payload: FeedbackCreate):
    """Record analyst feedback on an alert."""
    for a in _DEMO_ALERTS:
        if a["alert_id"] == alert_id:
            a["status"] = payload.feedback.lower()
            return {
                "alert_id": alert_id,
                "feedback": payload.feedback,
                "recorded_at": datetime.utcnow().isoformat() + "Z",
                "status": "RECORDED",
            }
    raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")