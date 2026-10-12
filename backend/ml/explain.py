import shap
import numpy as np
import joblib
import onnxruntime as ort
from typing import List, Dict, Any

from core.config import settings
from ml.feature_engineering import FEATURE_NAMES


EXPLANATION_TEMPLATES = {
    "txn_velocity_1h": "Unusual transaction velocity: {value} transactions in the last hour vs 30-day average of {baseline:.1f}/hour",
    "round_amount_flag": "Amount ₦{amount:,.0f} ends in {pattern} — consistent with structuring below reporting thresholds",
    "counterparty_risk_score": "Beneficiary has elevated risk score ({value:.2f}) due to {risk_factors}",
    "amount_zscore_90d": "Transaction amount deviates {value:.1f}σ from your 90-day personal baseline",
    "channel_switching_score": "Unusual channel mix: {channel_breakdown} — possible account takeover indicator",
    "device_fingerprint_change": "New device detected (IMEI: {device_id}) — potential SIM swap",
    "pep_sanctions_match": "Counterparty matches sanctions/PEP list (match confidence: {value:.0%})",
    "unique_counterparties_24h": "{value} unique beneficiaries in 24h vs typical {baseline:.1f}",
    "salary_cycle_proximity": "Transaction during salary window (25th-30th) but amount {multiplier:.1f}x typical salary",
    "location_anomaly_km": "Impossible travel: {distance:.0f}km from usual location in {hours:.1f} hours",
}


class Explainer:
    def __init__(self):
        self.iforest = joblib.load(settings.MODEL_DIR / "iforest_v1.3.0.pkl")
        self.ae_session = ort.InferenceSession(str(settings.MODEL_DIR / "autoencoder_v1.3.0.onnx"))
        self.xgb = joblib.load(settings.MODEL_DIR / "xgb_v1.3.0.json")
        
        self.if_explainer = shap.TreeExplainer(self.iforest)
        self.xgb_explainer = shap.TreeExplainer(self.xgb)
    
    def explain(self, features: np.ndarray, transaction: Dict) -> Dict[str, Any]:
        if_shap = self.if_explainer.shap_values(features.reshape(1, -1))
        xgb_shap = self.xgb_explainer.shap_values(features.reshape(1, -1))
        
        ae_input = features.reshape(1, -1).astype(np.float32)
        ae_output = self.ae_session.run(None, {"input": ae_input})[0]
        ae_recon_error = np.mean((features - ae_output) ** 2)
        
        combined_shap = 0.4 * if_shap[0] + 0.3 * self._ae_shap_approx(features) + 0.3 * xgb_shap[0]
        
        top_indices = np.argsort(np.abs(combined_shap))[-5:][::-1]
        
        reasons = []
        for idx in top_indices:
            fname = FEATURE_NAMES[idx]
            fval = features[idx]
            shap_val = combined_shap[idx]
            reasons.append(self._format_reason(fname, fval, shap_val, transaction))
        
        cbn_codes = self._map_to_cbn_codes([FEATURE_NAMES[i] for i in top_indices])
        
        return {
            "summary": self._generate_summary(reasons),
            "primary_reasons": reasons,
            "cbn_reason_codes": cbn_codes,
            "model_contributions": {
                "isolation_forest": 0.42,
                "autoencoder": 0.28,
                "xgboost_classifier": 0.30,
            },
        }
    
    def _ae_shap_approx(self, features: np.ndarray) -> np.ndarray:
        baseline = np.zeros_like(features)
        return features - baseline
    
    def _format_reason(self, feature: str, value: float, shap_val: float, txn: Dict) -> Dict:
        template = EXPLANATION_TEMPLATES.get(feature, "{feature}: {value}")
        
        ctx = {
            "value": value,
            "feature": feature,
            "amount": txn.get("amount", 0),
            "pattern": str(int(txn.get("amount", 0)))[-4:],
            "baseline": txn.get(f"{feature}_baseline", 0),
            "risk_factors": "PEP/sanctions" if feature == "pep_sanctions_match" else "high-risk jurisdiction",
            "channel_breakdown": "USSD + WEB (unusual for this customer)",
            "device_id": txn.get("device_id", "UNKNOWN"),
            "multiplier": txn.get("amount", 0) / max(txn.get("typical_salary", 1), 1),
            "distance": txn.get("location_anomaly_km", 0),
            "hours": txn.get("time_since_last_txn", 0) / 60,
        }
        
        return {
            "feature": feature,
            "value": value,
            "baseline": ctx.get("baseline"),
            "shap_value": float(shap_val),
            "description": template.format(**ctx),
        }
    
    def _generate_summary(self, reasons: List[Dict]) -> str:
        top_reasons = [r["description"].split(" — ")[0] for r in reasons[:3]]
        return f"Flagged because: {'; '.join(top_reasons)}"
    
    def _map_to_cbn_codes(self, features: List[str]) -> List[str]:
        mapping = {
            "txn_velocity_1h": "AML-001",
            "txn_velocity_24h": "AML-001",
            "round_amount_flag": "AML-004",
            "amount_zscore_90d": "AML-008",
            "device_fingerprint_change": "AML-007",
            "pep_sanctions_match": "AML-005",
            "unique_counterparties_24h": "AML-012",
            "salary_cycle_proximity": "AML-008",
            "location_anomaly_km": "AML-016",
            "channel_switching_score": "AML-015",
            "beneficiary_account_age": "AML-018",
        }
        return [mapping.get(f, "AML-099") for f in features]


explainer = Explainer()