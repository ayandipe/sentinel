"""
SentinelAML — Compliance Report Routes
========================================

Endpoints:
    POST /compliance/report           — generate a CBN compliance report
    GET  /compliance/reports          — list recent reports
    GET  /compliance/reports/{id}     — get a report by ID
"""

from datetime import datetime, timedelta
from typing import List, Optional
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from core.security import get_current_user
from fastapi import Depends


router = APIRouter()


# ============================================================
# SCHEMAS
# ============================================================

class ReportRequest(BaseModel):
    report_type: str = "CBN_MONTHLY"
    start_date: Optional[str] = None
    end_date: Optional[str] = None

    model_config = {"protected_namespaces": ()}


# ============================================================
# IN-MEMORY REPORT HISTORY (DEMO MODE)
# ============================================================

_REPORTS: List[dict] = []


def _make_report(payload: ReportRequest) -> dict:
    """Build a mock report payload."""
    now = datetime.utcnow()
    report_id = f"RPT_{now.strftime('%Y%m')}_{uuid4().hex[:8].upper()}"
    return {
        "report_id": report_id,
        "report_type": payload.report_type,
        "period_start": payload.start_date or (now - timedelta(days=30)).isoformat() + "Z",
        "period_end": payload.end_date or now.isoformat() + "Z",
        "generated_at": now.isoformat() + "Z",
        "total_transactions_scored": 100_000,
        "total_alerts_generated": 127,
        "false_positive_rate": 0.238,
        "model_version": "v1.3.0",
        "download_url": f"/api/v1/compliance/reports/{report_id}",
        "status": "ready",
    }


# ============================================================
# ENDPOINTS
# ============================================================

@router.post("/compliance/report")
async def generate_report(
    payload: Optional[ReportRequest] = None,
    current_user: dict = Depends(get_current_user),
):
    """
    Generate a CBN compliance report.

    DEMO MODE: returns a mock report. In production this would
    aggregate real alert data and produce a signed PDF.
    """
    payload = payload or ReportRequest()
    report = _make_report(payload)
    _REPORTS.insert(0, report)
    return report


@router.get("/compliance/reports")
async def list_reports(
    current_user: dict = Depends(get_current_user),
):
    """List recent compliance reports (DEMO MODE)."""
    # Seed with a couple of historical reports if the list is empty
    if not _REPORTS:
        for i in range(2):
            fake = _make_report(ReportRequest())
            fake["report_id"] = f"RPT_2026{10 - i:02d}_HISTORICAL{i}"
            fake["generated_at"] = (
                datetime.utcnow() - timedelta(days=30 * (i + 1))
            ).isoformat() + "Z"
            _REPORTS.append(fake)

    return {"reports": _REPORTS, "total": len(_REPORTS)}


@router.get("/compliance/reports/{report_id}")
async def get_report(
    report_id: str,
    current_user: dict = Depends(get_current_user),
):
    """Get a single report by ID."""
    for r in _REPORTS:
        if r["report_id"] == report_id:
            return r
    raise HTTPException(status_code=404, detail=f"Report {report_id} not found")