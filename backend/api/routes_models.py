"""
SentinelAML — Model Governance Routes
=======================================

Endpoints:
    GET  /models/drift                    — feature + prediction drift status
    POST /models/retrain                  — trigger model retraining (demo mode)
    GET  /models/retrain/status/{job_id}  — check retrain job status
    GET  /models/versions                 — list model version history
"""

from datetime import datetime
from typing import List, Optional
from uuid import uuid4

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from core.security import get_current_user, require_role, require_permission
from ml.drift_detection import run_all_drift_checks


router = APIRouter()


# ============================================================
# REQUEST SCHEMAS
# ============================================================

class RetrainRequest(BaseModel):
    """Optional body for triggering a retrain. All fields default."""
    trigger: str = "manual"
    models: List[str] = ["autoencoder", "isolation_forest"]
    notes: Optional[str] = None

    model_config = {"protected_namespaces": ()}


# ============================================================
# DRIFT MONITORING
# ============================================================

@router.get("/models/drift")
async def get_drift_status(
    current_user: dict = Depends(require_permission("drift:read")),
):
    """Return the current drift status for all monitored features."""
    drift_status = await run_all_drift_checks()
    return drift_status


# ============================================================
# RETRAIN
# ============================================================

@router.post("/models/retrain")
async def trigger_retrain(
    request: Optional[RetrainRequest] = None,
    current_user: dict = Depends(get_current_user),
):
    """
    Trigger a model retraining job.

    Body is optional — send `{}` or omit entirely for defaults.
    Returns a mock job ID; in production this would enqueue a real job.
    """
    request = request or RetrainRequest()
    job_id = f"RETRAIN-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{uuid4().hex[:6].upper()}"

    return {
        "job_id": job_id,
        "status": "queued",
        "message": "Model retraining initiated (demo mode)",
        "triggered_at": datetime.utcnow().isoformat() + "Z",
        "estimated_completion_minutes": 15,
        "training_samples": 100_000,
        "model_version": "v1.3.0",
        "trigger": request.trigger,
        "models": request.models,
        "notes": request.notes,
    }


@router.get("/models/retrain/status/{job_id}")
async def retrain_status(job_id: str):
    """Check retraining job status (DEMO MODE — returns completed)."""
    return {
        "job_id": job_id,
        "status": "completed",
        "progress": 1.0,
        "started_at": datetime.utcnow().isoformat() + "Z",
        "completed_at": datetime.utcnow().isoformat() + "Z",
        "metrics": {
            "auc_roc": 0.927,
            "precision_at_p95": 0.718,
            "recall_at_p95": 0.574,
        },
    }


# ============================================================
# MODEL VERSIONS
# ============================================================

@router.get("/models/versions")
async def list_model_versions(
    current_user: dict = Depends(require_permission("models:read")),
):
    """Return the current model version + history."""
    return {
        "current": "v1.3.0",
        "versions": [
            {
                "version": "v1.3.0",
                "deployed_at": "2026-10-12T00:00:00Z",
                "status": "active",
                "metrics": {"auc_roc": 0.927, "precision": 0.718, "recall": 0.574},
            },
            {
                "version": "v1.2.0",
                "deployed_at": "2026-09-01T00:00:00Z",
                "status": "archived",
                "metrics": {"auc_roc": 0.857, "precision": 0.670, "recall": 0.402},
            },
            {
                "version": "v1.1.0",
                "deployed_at": "2026-08-01T00:00:00Z",
                "status": "archived",
                "metrics": {"auc_roc": 0.820, "precision": 0.600, "recall": 0.350},
            },
        ],
    }