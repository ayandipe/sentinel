"""
SentinelAML — SHAP-Based Explanations
======================================

Loads the trained model artifacts and provides:
    - Per-transaction scoring (fused AUC-weighted ensemble)
    - SHAP-based feature attribution
    - Plain-English explanations mapped to CBN reason codes

Loads:
    models/iforest_v1.3.0.pkl
    models/autoencoder_v1.3.0.pt
    models/scaler_v1.3.0.pkl
    models/shap_background_v1.3.0.pt

The explainer is a singleton — instantiated once at import time.
If any model file is missing, the explainer runs in DEGRADED mode
instead of crashing so the API can still boot for diagnostics.

Usage:
    from ml.explain import explainer
    result = explainer.explain(feature_vector, transaction_dict)
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import shap
import torch

from core.config import settings
from ml.feature_engineering import FEATURE_NAMES, FEATURE_DIM
from ml.model import Autoencoder, load_autoencoder, get_device


logger = logging.getLogger(__name__)


# ============================================================
# CBN REASON CODE MAPPING
# ============================================================

CBN_REASON_CODES = {
    # Amount anomalies
    "amount_deviation_from_peer": "AML-008",
    "amount_zscore_90d": "AML-008",
    "amount_above_customer_10x": "AML-008",
    "amount_above_8x_avg": "AML-008",
    "amount_near_threshold": "AML-004",
    "amount_in_4900k_range": "AML-004",
    "amount_round_100k": "AML-012",
    "round_amount_flag": "AML-004",
    # Location
    "location_anomaly_km": "AML-016",
    # Velocity / channel
    "account_tier_limit_utilization": "AML-001",
    "channel_switching_score": "AML-015",
    "is_ussd_high_value": "AML-015",
    "is_ussd_near_limit": "AML-015",
    "is_web_mobile_near_limit": "AML-015",
    "ussd_frequency": "AML-015",
    # Device
    "device_fingerprint_change": "AML-007",
    "is_new_device_high_value": "AML-007",
    # Sanctions / PEP
    "pep_sanctions_match": "AML-005",
    # Beneficiary
    "beneficiary_bank_differs": "AML-018",
    "pos_to_transfer_ratio": "AML-015",
}


# ============================================================
# BUSINESS-LANGUAGE TEMPLATES
# ============================================================

EXPLANATION_TEMPLATES = {
    "amount_deviation_from_peer": (
        "Transaction amount is {value:.1f}x the customer's 90-day median — "
        "significant outlier for this account"
    ),
    "amount_zscore_90d": (
        "Transaction amount deviates {value:.1f} standard deviations from "
        "the customer's personal baseline"
    ),
    "amount_above_customer_10x": (
        "Amount exceeds 10x the customer's typical transaction size"
    ),
    "amount_above_8x_avg": (
        "Amount is more than 8x the customer's average — consistent with "
        "social engineering fraud"
    ),
    "amount_near_threshold": (
        "Amount (₦{amount:,.0f}) is just below the ₦5M CBN reporting threshold — "
        "consistent with structuring"
    ),
    "amount_in_4900k_range": (
        "Amount (₦{amount:,.0f}) is in the narrow ₦4.9M–₦4.99M band — "
        "strong structuring indicator"
    ),
    "amount_round_100k": (
        "Round amount (₦{amount:,.0f}) typical of mule account transfers"
    ),
    "round_amount_flag": (
        "Amount ₦{amount:,.0f} is an exact round figure — could indicate structuring"
    ),
    "location_anomaly_km": (
        "Transaction originated ~{value:.0f}km from the customer's previous "
        "location — possible account takeover"
    ),
    "account_tier_limit_utilization": (
        "Transaction uses {value:.0%} of the customer's daily KYC tier limit"
    ),
    "channel_switching_score": (
        "Unusual channel switching pattern — possible account compromise"
    ),
    "is_ussd_high_value": (
        "High-value USSD transaction — common in SIM swap fraud"
    ),
    "is_ussd_near_limit": (
        "USSD transaction near daily limit — strong SIM swap indicator"
    ),
    "is_web_mobile_near_limit": (
        "Web/mobile transaction near daily limit — possible account takeover"
    ),
    "ussd_frequency": (
        "USSD channel usage — SIM swap fraud typically uses USSD"
    ),
    "device_fingerprint_change": (
        "New device detected — possible SIM swap or account takeover"
    ),
    "is_new_device_high_value": (
        "High-value transaction from a new device — strong account takeover signal"
    ),
    "pep_sanctions_match": (
        "Counterparty flagged on sanctions or PEP list"
    ),
    "beneficiary_bank_differs": (
        "Beneficiary bank is atypical for this customer"
    ),
    "pos_to_transfer_ratio": (
        "Atypical POS-to-transfer ratio — deviation from customer's usual pattern"
    ),
}


# Neutral templates used when the transaction is CLEARED (not flagged)
NEUTRAL_TEMPLATES = {
    "channel_switching_score": "Channel usage within normal range for this customer",
    "ussd_frequency": "USSD usage consistent with customer's typical behavior",
    "pos_to_transfer_ratio": "POS-to-transfer ratio within expected bounds",
    "round_amount_flag": "Amount pattern consistent with customer history",
    "beneficiary_bank_differs": "Beneficiary bank within customer's normal network",
    "amount_deviation_from_peer": "Amount within customer's normal range",
    "amount_zscore_90d": "Amount consistent with customer's baseline",
    "amount_above_customer_10x": "Amount below customer's high-value threshold",
    "amount_above_8x_avg": "Amount below customer's escalation threshold",
    "amount_near_threshold": "Amount below regulatory reporting threshold",
    "amount_in_4900k_range": "Amount outside structuring-typical band",
    "amount_round_100k": "Amount not an exact round figure",
    "location_anomaly_km": "Location consistent with customer's usual geography",
    "account_tier_limit_utilization": "Tier utilization within normal bounds",
    "is_ussd_high_value": "No high-value USSD activity",
    "is_ussd_near_limit": "USSD activity within normal range",
    "is_web_mobile_near_limit": "Web/mobile usage consistent with baseline",
    "device_fingerprint_change": "Device consistent with customer's known devices",
    "is_new_device_high_value": "No new-device high-value activity",
    "pep_sanctions_match": "No sanctions or PEP matches",
}


# ============================================================
# FIXED NORMALIZATION REFERENCE RANGES
# ============================================================
# Derived from the training score distributions. Do NOT normalize on the
# current batch — that breaks single-transaction inference (single sample
# has max == min). These ranges are calibrated from the v1.3.0 training run.

IF_LOW_REF = 0.40    # normal IF scores start around here
IF_HIGH_REF = 0.65   # fraud IF scores end around here

AE_LOW_REF = 0.05    # normal AE reconstruction error
AE_HIGH_REF = 1.50   # fraud AE reconstruction error


# ============================================================
# EXPLAINER
# ============================================================

class Explainer:
    """
    Loads trained models and provides explanations for individual transactions.

    Degraded mode:
        If any model file is missing, `is_ready` stays False. The `explain()`
        method still returns a response (with a placeholder explanation) so
        the API doesn't crash. Check `is_ready` before relying on real output.
    """

    def __init__(self):
        self.is_ready: bool = False
        self.device = get_device(prefer_cuda=False)  # CPU for SHAP stability

        # Model handles
        self.iforest = None
        self.autoencoder: Optional[Autoencoder] = None
        self.scaler = None
        self.shap_background = None
        self.if_explainer: Optional[shap.TreeExplainer] = None

        # Learned fusion weights (from metadata if present, else 50/50)
        self.weight_ae: float = 0.5
        self.weight_if: float = 0.5

        # Decision threshold (from metadata if present, else 0.5)
        self.threshold: float = 0.5

        self._load_artifacts()

    # ---------------------------------------------------------
    def _load_artifacts(self) -> None:
        """Try to load every artifact. Log what's missing."""
        model_dir = Path(settings.MODEL_DIR)
        version = settings.MODEL_VERSION

        # ---- 1. Isolation Forest ----
        if_path = model_dir / f"iforest_{version}.pkl"
        if if_path.exists():
            try:
                self.iforest = joblib.load(if_path)
                logger.info(f"✅ Loaded Isolation Forest: {if_path.name}")
            except Exception as e:
                logger.warning(f"⚠️  Failed to load {if_path.name}: {e}")
        else:
            logger.warning(f"⚠️  Missing model file: {if_path}")

        # ---- 2. Scaler ----
        scaler_path = model_dir / f"scaler_{version}.pkl"
        if scaler_path.exists():
            try:
                self.scaler = joblib.load(scaler_path)
                logger.info(f"✅ Loaded Scaler: {scaler_path.name}")
            except Exception as e:
                logger.warning(f"⚠️  Failed to load {scaler_path.name}: {e}")
        else:
            logger.warning(f"⚠️  Missing scaler file: {scaler_path}")

        # ---- 3. Autoencoder ----
        ae_path = model_dir / f"autoencoder_{version}.pt"
        if ae_path.exists():
            try:
                self.autoencoder = load_autoencoder(
                    weights_path=ae_path,
                    input_dim=FEATURE_DIM,
                    device=self.device,
                )
            except Exception as e:
                logger.warning(f"⚠️  Failed to load {ae_path.name}: {e}")
        else:
            logger.warning(f"⚠️  Missing autoencoder file: {ae_path}")

        # ---- 4. SHAP background ----
        bg_path = model_dir / f"shap_background_{version}.pt"
        if bg_path.exists():
            try:
                self.shap_background = torch.load(
                    bg_path, map_location="cpu", weights_only=True
                )
                logger.info(f"✅ Loaded SHAP background: {bg_path.name}")
            except Exception as e:
                logger.warning(f"⚠️  Failed to load {bg_path.name}: {e}")
        else:
            logger.warning(f"⚠️  Missing SHAP background: {bg_path}")

        # ---- 5. TreeExplainer for Isolation Forest ----
        if self.iforest is not None:
            try:
                self.if_explainer = shap.TreeExplainer(self.iforest)
                logger.info("✅ SHAP TreeExplainer initialized for Isolation Forest")
            except Exception as e:
                logger.warning(f"⚠️  Failed to init SHAP TreeExplainer: {e}")

        # ---- 6. Load fusion weights + threshold from metadata ----
        meta_path = model_dir / "training_metadata.json"
        if meta_path.exists():
            try:
                with open(meta_path) as f:
                    meta = json.load(f)
                m = meta.get("metrics", {})
                self.weight_ae = float(m.get("fusion_weight_ae", 0.5))
                self.weight_if = float(m.get("fusion_weight_if", 0.5))
                self.threshold = float(m.get("threshold", 0.5))
                logger.info(
                    f"✅ Loaded fusion weights from metadata: "
                    f"AE={self.weight_ae:.3f}  IF={self.weight_if:.3f}  "
                    f"threshold={self.threshold:.4f}"
                )
            except Exception as e:
                logger.warning(f"⚠️  Failed to read metadata: {e}")

        # ---- Overall readiness ----
        self.is_ready = all([
            self.iforest is not None,
            self.scaler is not None,
            self.autoencoder is not None,
            self.if_explainer is not None,
        ])

        if self.is_ready:
            logger.info("🎉 Explainer is fully ready")
        else:
            logger.warning(
                "⚠️  Explainer running in DEGRADED mode — some artifacts missing. "
                "Run `python -m ml.train_anomaly` to train."
            )

    # ---------------------------------------------------------
    def score(self, features: np.ndarray) -> Dict[str, np.ndarray]:
        """
        Score a batch of feature vectors.

        Uses FIXED reference ranges for normalization so single-transaction
        inference works correctly (min-max on a single value is degenerate).

        Args:
            features: np.ndarray of shape (n, FEATURE_DIM) or (FEATURE_DIM,) — UNSCALED.

        Returns:
            Dict with:
                fused_scores:      np.ndarray (n,) in [0, 1]
                ae_scores:         np.ndarray (n,)
                if_scores:         np.ndarray (n,)
                is_flagged:        np.ndarray (n,) of bool
        """
        features = np.asarray(features, dtype=np.float32)
        if features.ndim == 1:
            features = features.reshape(1, -1)

        # ---- Degraded mode fallback ----
        if not self.is_ready:
            n = features.shape[0]
            return {
                "fused_scores": np.full(n, 0.5, dtype=np.float32),
                "ae_scores": np.zeros(n, dtype=np.float32),
                "if_scores": np.zeros(n, dtype=np.float32),
                "is_flagged": np.zeros(n, dtype=bool),
            }

        if features.shape[1] != FEATURE_DIM:
            raise ValueError(
                f"Expected {FEATURE_DIM} features, got {features.shape[1]}"
            )

        # ---- Scale ----
        X_scaled = self.scaler.transform(features).astype(np.float32)

        # ---- Isolation Forest score ----
        if_scores = -self.iforest.score_samples(X_scaled)

        # ---- Autoencoder reconstruction error ----
        X_t = torch.tensor(X_scaled, dtype=torch.float32, device=self.device)
        ae_scores = self.autoencoder.reconstruction_error(X_t).cpu().numpy()

        # ---- Fixed-range normalization (works for any batch size) ----
        def _norm_fixed(a: np.ndarray, low_ref: float, high_ref: float) -> np.ndarray:
            a = a.astype(np.float64)
            span = high_ref - low_ref
            if span < 1e-9:
                return np.full_like(a, 0.5)
            return np.clip((a - low_ref) / span, 0.0, 1.0)

        ae_norm = _norm_fixed(ae_scores, AE_LOW_REF, AE_HIGH_REF)
        if_norm = _norm_fixed(if_scores, IF_LOW_REF, IF_HIGH_REF)

        # ---- AUC-weighted fusion ----
        fused = self.weight_ae * ae_norm + self.weight_if * if_norm
        is_flagged = fused >= self.threshold

        return {
            "fused_scores": fused.astype(np.float32),
            "ae_scores": ae_scores.astype(np.float32),
            "if_scores": if_scores.astype(np.float32),
            "is_flagged": is_flagged,
        }

    # ---------------------------------------------------------
    def explain(
        self,
        features: np.ndarray,
        transaction: Optional[Dict[str, Any]] = None,
        top_k: int = 5,
    ) -> Dict[str, Any]:
        """
        Score a single transaction and generate a SHAP-based explanation.

        Args:
            features: np.ndarray of shape (FEATURE_DIM,) or (1, FEATURE_DIM).
            transaction: optional dict with amount, channel, etc. for templates.
            top_k: number of top contributing features to include.

        Returns:
            Dict with keys: summary, primary_reasons, cbn_reason_codes,
            model_contributions, risk_score, risk_level, is_flagged.
        """
        transaction = transaction or {}

        if not self.is_ready:
            return self._fallback_explanation(transaction)

        features = np.asarray(features, dtype=np.float32).reshape(1, -1)
        if features.shape[1] != FEATURE_DIM:
            raise ValueError(
                f"Expected {FEATURE_DIM} features, got {features.shape[1]}"
            )

        # ---- Score ----
        scores = self.score(features)
        risk_score = float(scores["fused_scores"][0])
        is_flagged = bool(scores["is_flagged"][0])

        # ---- SHAP values from Isolation Forest TreeExplainer ----
        X_scaled = self.scaler.transform(features).astype(np.float32)
        try:
            shap_values = self.if_explainer.shap_values(X_scaled)
            if isinstance(shap_values, list):
                shap_values = shap_values[0]
            shap_vec = np.asarray(shap_values).reshape(-1)
        except Exception as e:
            logger.warning(f"SHAP failed: {e}; using zero attributions")
            shap_vec = np.zeros(FEATURE_DIM, dtype=np.float32)

        # ---- Top K features by |shap| ----
        top_idx = np.argsort(np.abs(shap_vec))[::-1][:top_k]

        reasons: List[Dict[str, Any]] = []
        for idx in top_idx:
            fname = FEATURE_NAMES[idx]
            fval = float(features[0, idx])
            sval = float(shap_vec[idx])
            reasons.append(
                self._format_reason(fname, fval, sval, transaction, is_flagged)
            )

        cbn_codes = self._map_to_cbn_codes([FEATURE_NAMES[i] for i in top_idx])

        # Deduplicate CBN codes while preserving order
        seen = set()
        unique_cbn_codes = []
        for code in cbn_codes:
            if code not in seen:
                seen.add(code)
                unique_cbn_codes.append(code)
        cbn_codes = unique_cbn_codes

        summary = self._generate_summary(reasons, risk_score, is_flagged)

        return {
            "summary": summary,
            "primary_reasons": reasons,
            "cbn_reason_codes": cbn_codes,
            "model_contributions": {
                "isolation_forest": round(self.weight_if, 3),
                "autoencoder": round(self.weight_ae, 3),
            },
            "risk_score": round(risk_score, 4),
            "risk_level": self._risk_level(risk_score),
            "is_flagged": is_flagged,
        }

    # ---------------------------------------------------------
    # Internal helpers
    # ---------------------------------------------------------

    def _fallback_explanation(self, transaction: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "summary": (
                "⚠️ Explanations unavailable — model artifacts not loaded. "
                "Run `python -m ml.train_anomaly` to train."
            ),
            "primary_reasons": [],
            "cbn_reason_codes": [],
            "model_contributions": {
                "isolation_forest": self.weight_if,
                "autoencoder": self.weight_ae,
            },
            "risk_score": 0.5,
            "risk_level": "UNKNOWN",
            "is_flagged": False,
        }

    def _format_reason(
        self,
        feature: str,
        value: float,
        shap_value: float,
        transaction: Dict[str, Any],
        is_flagged: bool = True,
    ) -> Dict[str, Any]:
        """
        Format a feature into a plain-English explanation.

        Always returns a well-formed dict — never None.
        Uses NEUTRAL_TEMPLATES when the transaction was cleared.
        """
        amount = float(transaction.get("amount", 0.0) or 0.0)

        # Choose the template set based on flag status
        if is_flagged:
            template = EXPLANATION_TEMPLATES.get(feature)
        else:
            template = NEUTRAL_TEMPLATES.get(feature)

        if template:
            try:
                description = template.format(value=abs(value), amount=amount)
            except Exception:
                # Template exists but formatting failed — fall back to generic
                description = f"Anomalous value in {feature}: {value:.3f}"
        else:
            # No template for this feature — use a generic description
            description = f"Anomalous value in {feature}: {value:.3f}"

        return {
            "feature": feature,
            "value": round(float(value), 4),
            "shap_value": round(float(shap_value), 4),
            "impact": abs(round(float(shap_value), 4)),
            "description": description,
            "cbn_code": CBN_REASON_CODES.get(feature, "AML-099"),
        }

    def _generate_summary(
        self,
        reasons: List[Dict[str, Any]],
        risk_score: float,
        is_flagged: bool,
    ) -> str:
        """Generate a plain-English summary. Skips any malformed reasons."""
        if not reasons:
            return "No significant contributing factors."

        # Defensive: only keep well-formed reasons with descriptions
        valid_reasons = [
            r for r in reasons
            if isinstance(r, dict) and r.get("description")
        ]

        if not valid_reasons:
            return "No significant contributing factors."

        top_descriptions = [r["description"] for r in valid_reasons[:3]]
        joined = " ".join(f"• {d}" for d in top_descriptions)
        prefix = (
            f"🚨 FLAGGED (risk {risk_score:.0%}): "
            if is_flagged else
            f"✓ Cleared (risk {risk_score:.0%}): "
        )
        return prefix + joined

    def _map_to_cbn_codes(self, features: List[str]) -> List[str]:
        return [CBN_REASON_CODES.get(f, "AML-099") for f in features]

    def _risk_level(self, score: float) -> str:
        if score >= 0.85:
            return "CRITICAL"
        if score >= 0.70:
            return "HIGH"
        if score >= 0.40:
            return "MEDIUM"
        return "LOW"


# ============================================================
# SINGLETON
# ============================================================

explainer = Explainer()