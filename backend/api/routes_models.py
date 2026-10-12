from fastapi import APIRouter, Depends, HTTPException
from typing import List
from datetime import datetime
from pydantic import BaseModel

from core.security import get_current_user, require_role, require_permission
from core.database import get_db
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from data.schemas import DriftCheck, PredictionDrift
from ml.drift_detection import run_all_drift_checks

router = APIRouter()


class RetrainRequest(BaseModel):
    trigger: str
    models: List[str]
    notes: str


@router.get("/models/drift")
async def get_drift_status(
    current_user: dict = Depends(require_permission("drift:read")),
):
    drift_status = await run_all_drift_checks()
    return drift_status


@router.post("/models/retrain")
async def trigger_retrain(
    request: RetrainRequest,
    current_user: dict = Depends(require_role(["ml_engineer", "admin"])),
):
    # In production, queue retraining job
    return {
        "status": "queued",
        "job_id": f"RETRAIN_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
        "trigger": request.trigger,
        "models": request.models,
    }


@router.get("/models/versions")
async def list_model_versions(
    current_user: dict = Depends(require_permission("models:read")),
):
    return {
        "current": "v1.3.0",
        "versions": [
            {"version": "v1.3.0", "deployed_at": "2025-12-01T00:00:00Z", "status": "active"},
            {"version": "v1.2.0", "deployed_at": "2025-11-01T00:00:00Z", "status": "archived"},
            {"version": "v1.1.0", "deployed_at": "2025-10-01T00:00:00Z", "status": "archived"},
        ]
    }