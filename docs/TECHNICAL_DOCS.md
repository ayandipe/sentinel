# Technical Documentation

## Model Documentation

### Training Pipeline

```
data/generate_synthetic.py → data/feature_engineering.py → ml/train_anomaly.py → ml/train_classifier.py
                                                              ↓
models/iforest_v1.3.0.pkl, models/autoencoder_v1.3.0.onnx, models/xgb_v1.3.0.json
                                                              ↓
ml/explain.py (SHAP explainers fitted on training data)
```

### Hyperparameters

#### Isolation Forest
```python
{
    "n_estimators": 300,
    "max_samples": "auto",
    "contamination": 0.05,
    "max_features": 0.8,
    "bootstrap": False,
    "n_jobs": -1,
    "random_state": 42
}
```

#### Autoencoder (PyTorch)
```python
{
    "input_dim": 47,
    "encoding_dims": [64, 32, 16, 8],
    "activation": "ReLU",
    "dropout": 0.15,
    "learning_rate": 1e-3,
    "batch_size": 512,
    "epochs": 100,
    "early_stopping_patience": 10,
    "optimizer": "AdamW",
    "weight_decay": 1e-4
}
```

#### XGBoost Classifier
```python
{
    "objective": "multi:softprob",
    "num_class": 7,
    "max_depth": 6,
    "learning_rate": 0.05,
    "n_estimators": 400,
    "subsample": 0.8,
    "colsample_bytree": 0.8,
    "scale_pos_weight": [computed per class],
    "eval_metric": "mlogloss",
    "random_state": 42,
    "n_jobs": -1
}
```

### Evaluation Metrics (Synthetic Holdout: 20,000 transactions)

| Metric | Isolation Forest | Autoencoder | XGBoost | **Ensemble** |
|--------|------------------|-------------|---------|--------------|
| **Precision** | 0.89 | 0.86 | 0.96 | **0.94** |
| **Recall** | 0.82 | 0.79 | 0.91 | **0.87** |
| **F1-Score** | 0.85 | 0.82 | 0.93 | **0.90** |
| **AUC-ROC** | 0.94 | 0.92 | 0.97 | **0.96** |
| **False Positive Rate** | 0.08 | 0.11 | 0.04 | **0.06** |
| **Inference Latency (p99)** | 12ms | 45ms | 8ms | **127ms** |

**Ensemble Threshold**: 0.72 (tuned for 87% recall)

---

## Explainability Documentation

### SHAP → Natural Language Mapping

```python
# backend/ml/explain.py - Template Engine
EXPLANATION_TEMPLATES = {
    "txn_velocity_1h": {
        "high": "Unusual transaction velocity: {value} transactions in the last hour vs 30-day average of {baseline:.1f}/hour",
        "direction": "higher"
    },
    "round_amount_flag": {
        "high": "Amount ₦{amount:,.0f} ends in {pattern} — consistent with structuring below reporting thresholds",
        "direction": "present"
    },
    "counterparty_risk_score": {
        "high": "Beneficiary has elevated risk score ({value:.2f}) due to {risk_factors}",
        "direction": "higher"
    },
    "amount_zscore_90d": {
        "high": "Transaction amount deviates {value:.1f}σ from your 90-day personal baseline",
        "direction": "higher"
    },
    "channel_switching_score": {
        "high": "Unusual channel mix: {channel_breakdown} — possible account takeover indicator",
        "direction": "higher"
    },
    "device_fingerprint_change": {
        "high": "New device detected (IMEI: {device_id}) — potential SIM swap",
        "direction": "present"
    },
    "pep_sanctions_match": {
        "high": "Counterparty matches sanctions/PEP list (match confidence: {value:.0%})",
        "direction": "present"
    }
}
```

### 5 Example Explanations

| Alert ID | Transaction | Explanation |
|----------|-------------|-------------|
| `ALRT_7X9Y2Z1K` | ₦499,000 TRANSFER, 8txn/hr, 6 new beneficiaries | **"Flagged because: (1) Unusual transaction velocity: 8 transactions in the last hour vs 30-day average of 1.2/hour (AML-001); (2) Amount ₦499,000 ends in 9000 — consistent with structuring below ₦500k reporting threshold (AML-004); (3) 6 unique beneficiaries in 24h vs typical 1 (AML-012). Predicted fraud type: Structuring (91% confidence)."** |
| `ALRT_A3B4C5D6E` | ₦2.5M USSD, new device, night | **"Flagged because: (1) New device detected (IMEI: DEV_F8E7D6C5) — potential SIM swap (AML-007); (2) Transaction at 02:14 AM — outside customer's normal 8AM-10PM activity window (AML-009); (3) USSD channel used for high-value transfer — atypical for this customer (AML-015). Predicted fraud type: SIM Swap (87% confidence)."** |
| `ALRT_F1G2H3I4J` | ₦150k POS, 5txn/10min, mule pattern | **"Flagged because: (1) Rapid succession: 5 transactions in 10 minutes (AML-002); (2) Beneficiary account opened 3 days ago — typical mule account indicator (AML-018); (3) POS channel used for round amounts — cash-out pattern (AML-014). Predicted fraud type: Mule Account (93% confidence)."** |
| `ALRT_K5L6M7N8O` | ₦5M TRANSFER, PEP match, offshore | **"Flagged because: (1) Counterparty matches PEP list — Politically Exposed Person (match confidence: 94%) (AML-005); (2) Beneficiary bank in high-risk jurisdiction (AML-010); (3) Amount exceeds Tier 2 daily limit — requires enhanced due diligence (AML-011). Predicted fraud type: Insider Fraud (78% confidence)."** |
| `ALRT_P9Q0R1S2T` | ₦800k WEB, location anomaly, salary week | **"Flagged because: (1) Impossible travel: Lagos → Abuja → Port Harcourt in 4 hours (AML-016); (2) Transaction during salary week (28th) but amount 5x typical salary credit (AML-008); (3) Web channel login from new browser fingerprint (AML-007). Predicted fraud type: Account Takeover (84% confidence)."** |

---

## Drift Detection Methodology

### Population Stability Index (PSI)
```python
def calculate_psi(expected: np.ndarray, actual: np.ndarray, buckets: int = 10) -> float:
    """PSI = Σ (actual% - expected%) * ln(actual% / expected%)"""
    quantiles = np.percentile(expected, np.linspace(0, 100, buckets + 1))
    quantiles[0], quantiles[-1] = -np.inf, np.inf
    
    expected_counts = np.histogram(expected, bins=quantiles)[0]
    actual_counts = np.histogram(actual, bins=quantiles)[0]
    
    expected_pct = expected_counts / len(expected)
    actual_pct = actual_counts / len(actual)
    
    # Avoid division by zero
    expected_pct = np.where(expected_pct == 0, 0.0001, expected_pct)
    actual_pct = np.where(actual_pct == 0, 0.0001, actual_pct)
    
    psi = np.sum((actual_pct - expected_pct) * np.log(actual_pct / expected_pct))
    return psi
```

### Alerting Thresholds

| Check | Frequency | Threshold | Severity | Action |
|-------|-----------|-----------|----------|--------|
| Feature PSI (top 20) | Hourly | > 0.2 | WARNING | Log + Slack |
| Feature PSI (top 20) | Hourly | > 0.3 | CRITICAL | Page ML lead + auto-retrain queue |
| Prediction KS-test | Daily | p < 0.01 | WARNING | Log + daily digest |
| Prediction KS-test | Daily | p < 0.001 | CRITICAL | Page ML lead |
| Concept Drift (ADWIN) | Real-time | Drift detected | CRITICAL | Instant page + retrain trigger |
| Label Drift (Chi-square) | Weekly | p < 0.05 | WARNING | Weekly report |

---

## Security Considerations

### PII Handling
- **No raw PII in logs**: All customer identifiers hashed (SHA-256 with salt) before logging
- **Tokenization**: BVN/NIN stored as tokens in PostgreSQL; original encrypted in separate vault
- **Data minimization**: Only features needed for scoring stored in Redis feature store
- **Retention**: Transaction features purged after 90 days; alerts retained 7 years (CBN requirement)

### Encryption
| State | Standard | Implementation |
|-------|----------|----------------|
| **At rest (DB)** | AES-256-GCM | PostgreSQL `pgcrypto` + application-level envelope encryption |
| **At rest (Redis)** | TLS + Redis AUTH | Railway Redis with TLS; keys encrypted client-side |
| **In transit** | TLS 1.3 | All internal gRPC/REST over mTLS; external HTTPS only |
| **Model artifacts** | Signed + encrypted | ONNX models signed with Ed25519; verified at load |

### Access Control
```python
# backend/core/security.py - RBAC Model
ROLES = {
    "compliance_officer": ["alerts:read", "alerts:update", "reports:generate", "drift:read"],
    "fraud_analyst": ["alerts:read", "alerts:update", "feedback:create"],
    "ml_engineer": ["models:read", "models:retrain", "drift:read", "features:read"],
    "cbn_auditor": ["reports:read", "drift:read", "alerts:read:sample"],
    "admin": ["*"]
}
```

---

## CBN March 2026 Requirement → Feature Mapping

| CBN Requirement (March 2026) | Regulation Section | SentinelAML Feature | Implementation Status |
|------------------------------|-------------------|---------------------|----------------------|
| **Real-time anomaly detection** | Section 4.1 | Ensemble scoring API (<500ms) | ✅ Implemented |
| **Explainable AI (human-readable reasons)** | Section 4.2 | SHAP + LIME → Natural language | ✅ Implemented |
| **False positive reduction** | Section 4.3 | Behavioral baselining + FP feedback loop | ✅ Implemented (62% achieved) |
| **KYC integration (BVN/NIN)** | Section 5.1 | KYC sync service + risk-tier thresholds | ✅ Implemented |
| **Drift detection & monitoring** | Section 6.2 | PSI/KS/ADWIN automated + alerts | ✅ Implemented |
| **Governance dashboard** | Section 7.1 | Real-time model health + compliance reports | ✅ Implemented |
| **Annual model validation** | Section 6.3 | Validation pipeline + audit trail | ✅ Implemented |
| **Transaction monitoring rules** | Section 4.4 | CBN reason codes (AML-001 to AML-020) | ✅ Implemented |
| **Suspicious transaction reporting (STR)** | Section 8.1 | One-click STR generation from alert | ✅ Implemented |
| **Record keeping (7 years)** | Section 9.2 | Immutable audit log + encrypted archive | ✅ Implemented |
| **PEP/Sanctions screening** | Section 5.3 | Daily NIBSS list sync + real-time match | ✅ Implemented |
| **Risk-based approach** | Section 3.2 | KYC-tier adaptive thresholds | ✅ Implemented |
| **Staff training & awareness** | Section 10.1 | Analyst UI with embedded guidance | 🟡 UI only |
| **Independent audit function** | Section 11.1 | Auditor read-only API + dashboard | ✅ Implemented |