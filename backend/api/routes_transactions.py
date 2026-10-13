"""
SentinelAML — Transaction Scoring Routes
==========================================

API endpoints for real-time transaction scoring and explanation.

Endpoints:
    POST /api/v1/transactions/score      — Score a single transaction
    POST /api/v1/transactions/score/batch — Score multiple transactions
"""

from __future__ import annotations

from datetime import datetime

import logging
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

import numpy as np
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field, field_validator

from ml.explain import explainer
from ml.feature_engineering import (
    compute_features_single,
    FEATURE_DIM,
    FEATURE_NAMES,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/transactions", tags=["Transactions"])


# ============================================================
# REQUEST SCHEMAS
# ============================================================

class TransactionInput(BaseModel):
    """Single transaction submitted for scoring."""

    transaction_id: str = Field(..., description="Unique transaction ID")
    customer_id: str = Field(..., description="Customer ID")
    amount: float = Field(..., gt=0, description="Amount in Naira")
    timestamp: str = Field(..., description="ISO 8601 timestamp")
    channel: str = Field(..., description="Channel: TRANSFER, POS, USSD, WEB, MOBILE, ATM")
    counterparty_id: Optional[str] = Field(None, description="Beneficiary ID")

    # Optional context fields
    counterparty_account_age_days: Optional[int] = Field(365, ge=0)
    customer_avg_amount_90d: Optional[float] = Field(0.0, ge=0)
    customer_tenure_days: Optional[int] = Field(365, ge=0)
    customer_daily_limit: Optional[float] = Field(500_000, gt=0)
    customer_kyc_tier: Optional[int] = Field(1, ge=1, le=3)
    pep_sanctions_match: Optional[int] = Field(0, ge=0, le=1)
    narration: Optional[str] = None

    @field_validator("channel")
    @classmethod
    def _normalize_channel(cls, v: str) -> str:
        return v.upper()

    model_config = {"protected_namespaces": ()}


class BatchScoreRequest(BaseModel):
    """Batch of transactions submitted for scoring."""
    transactions: List[TransactionInput] = Field(..., min_length=1, max_length=1000)


class ReasonItem(BaseModel):
    feature: str
    value: float
    shap_value: float
    impact: float
    description: str
    cbn_code: str


class ScoreResponse(BaseModel):
    """Response for a single scored transaction."""
    transaction_id: str
    customer_id: str
    risk_score: float
    risk_level: str
    is_flagged: bool
    summary: str
    primary_reasons: List[ReasonItem]
    cbn_reason_codes: List[str]
    model_contributions: Dict[str, float]
    latency_ms: float
    model_version: str

    model_config = {"protected_namespaces": ()}


class BatchScoreResponse(BaseModel):
    """Response for a batch of scored transactions."""
    results: List[ScoreResponse]
    total_scored: int
    total_flagged: int
    processing_time_ms: float
    model_version: str

    model_config = {"protected_namespaces": ()}


# ============================================================
# ENDPOINTS
# ============================================================

@router.post(
    "/score",
    response_model=ScoreResponse,
    status_code=status.HTTP_200_OK,
    summary="Score a single transaction",
    description="Compute the ML ensemble risk score and generate a plain-English explanation.",
)
async def score_transaction(payload: TransactionInput) -> ScoreResponse:
    """Score a single transaction and return the explanation."""
    t0 = time.perf_counter()

    try:
        # ---- 1. Build the transaction dict ----
        txn_dict = payload.model_dump()

        # ---- 2. Compute the 20-feature vector ----
        features = compute_features_single(txn_dict)
        if features.shape[1] != FEATURE_DIM:
            raise HTTPException(
                status_code=500,
                detail=(
                    f"Feature dimension mismatch: expected {FEATURE_DIM}, "
                    f"got {features.shape[1]}"
                ),
            )

        # ---- 3. Score + explain ----
        result = explainer.explain(features, txn_dict, top_k=5)

                # ---- If flagged, create an alert in the shared store ----
        if result["is_flagged"]:
            try:
                from api.routes_alerts import add_alert

                new_alert = {
                    "alert_id": f"ALERT-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{payload.transaction_id[-4:]}",
                    "transaction_id": payload.transaction_id,
                    "customer_id": payload.customer_id,
                    "risk_score": float(result["risk_score"]),
                    "risk_level": result["risk_level"],
                    "status": "open",
                    "summary": result["summary"],
                    "cbn_reason_codes": result["cbn_reason_codes"],
                    "created_at": datetime.utcnow().isoformat() + "Z",
                }
                add_alert(new_alert)
                logger.info(f"📢 Alert created: {new_alert['alert_id']}")
            except Exception as e:
                logger.warning(f"Could not create alert: {e}")

        # ---- 4. Build the response ----
        latency_ms = (time.perf_counter() - t0) * 1000.0
        return ScoreResponse(
            transaction_id=payload.transaction_id,
            customer_id=payload.customer_id,
            risk_score=float(result["risk_score"]),
            risk_level=result["risk_level"],
            is_flagged=bool(result["is_flagged"]),
            summary=result["summary"],
            primary_reasons=[ReasonItem(**r) for r in result["primary_reasons"]],
            cbn_reason_codes=result["cbn_reason_codes"],
            model_contributions=result["model_contributions"],
            latency_ms=round(latency_ms, 2),
            model_version="v1.3.0",
        )

    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Transaction scoring failed")
        raise HTTPException(status_code=500, detail=f"Scoring failed: {e}")


@router.post(
    "/score/batch",
    response_model=BatchScoreResponse,
    status_code=status.HTTP_200_OK,
    summary="Score a batch of transactions",
)
async def score_batch(payload: BatchScoreRequest) -> BatchScoreResponse:
    """Score up to 1000 transactions in one call."""
    t0 = time.perf_counter()

    try:
        feature_rows = []
        for txn in payload.transactions:
            features = compute_features_single(txn.model_dump())
            feature_rows.append(features[0])

        X = np.stack(feature_rows, axis=0).astype(np.float32)

        # Score all at once
        scores = explainer.score(X)
        fused = scores["fused_scores"]
        flagged = scores["is_flagged"]

        results: List[ScoreResponse] = []
        for i, txn in enumerate(payload.transactions):
            result = explainer.explain(X[i:i+1], txn.model_dump(), top_k=5)
            results.append(ScoreResponse(
                transaction_id=txn.transaction_id,
                customer_id=txn.customer_id,
                risk_score=float(fused[i]),
                risk_level=result["risk_level"],
                is_flagged=bool(flagged[i]),
                summary=result["summary"],
                primary_reasons=[ReasonItem(**r) for r in result["primary_reasons"]],
                cbn_reason_codes=result["cbn_reason_codes"],
                model_contributions=result["model_contributions"],
                latency_ms=0.0,
                model_version="v1.3.0",
            ))

        total_ms = (time.perf_counter() - t0) * 1000.0
        return BatchScoreResponse(
            results=results,
            total_scored=len(results),
            total_flagged=int(flagged.sum()),
            processing_time_ms=round(total_ms, 2),
            model_version="v1.3.0",
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Batch scoring failed")
        raise HTTPException(status_code=500, detail=f"Batch scoring failed: {e}")


@router.get(
    "/features",
    summary="List the 20 feature names used by the model",
    description="Returns the ordered list of feature names. Useful for debugging and for the frontend.",
)
async def list_features() -> Dict[str, Any]:
    """Return the ordered list of feature names and metadata."""
    return {
        "feature_count": FEATURE_DIM,
        "feature_names": FEATURE_NAMES,
        "model_version": "v1.3.0",
        "explainer_ready": explainer.is_ready,
    }