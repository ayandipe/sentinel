# SentinelAML

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-18+-61dafb.svg)](https://react.dev)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Explainable AI copilot for CBN-compliant anti-money laundering. Real-time detection. Plain-English explanations. Audit-ready governance.**

## The Problem

Nigerian banks lost **₦25.85 billion to fraud in 2025** (NIBSS Annual Fraud Report). The Central Bank of Nigeria's **March 2026 AML Regulations** now mandate that all banks deploy AI-powered anti-money laundering systems within 18 months. The regulation requires: real-time anomaly detection, explainable AI (every alert must have a human-readable reason), false positive reduction, KYC integration, drift detection, and governance dashboards.

Most Nigerian banks lack in-house ML talent to build this. Rule-based systems generate **90%+ false positives**, drowning compliance officers in noise while real fraud slips through. The CBN deadline is enforceable — non-compliance attracts heavy fines and license risk.

## The Solution

**SentinelAML** is an explainable AI copilot built specifically for CBN compliance — not generic fraud detection. It combines:

- **Real-time anomaly detection** via ensemble (Isolation Forest + Autoencoder + XGBoost) scoring transactions in <500ms
- **SHAP-powered explainability** — every alert includes a plain-English reason: *"Flagged because: unusual transaction velocity (8 txns/hr vs 1.2 baseline) + amount structuring pattern (₦499k)"*
- **60%+ false positive reduction** vs rule-based baselines through behavioral baselining and supervised typology classification
- **CBN-mapped governance** — drift monitoring (PSI/KS), compliance report generator, auditor access, annual validation pipeline
- **Nigerian context native** — salary cycles (25th-30th), Detty December, Eid, POS/USSD/Transfer channel mix, BVN/NIN integration, NIBSS watchlists

## Architecture

```
DATA INGESTION → FEATURE STORE → ML INFERENCE → EXPLAINABILITY → ALERT UI → GOVERNANCE
     (NIBSS)       (Redis+PG)    (Ensemble)      (SHAP+LIME)     (React)    (Dashboard)
```

## Quick Start

```bash
# Clone
git clone https://github.com/your-org/sentinel-aml.git
cd sentinel-aml

# Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your keys
python scripts/seed_database.py
uvicorn main:app --reload

# Frontend (new terminal)
cd frontend
npm install
npm run dev

# Generate synthetic data & train models
cd backend
python data/generate_synthetic.py
python ml/train_anomaly.py
python ml/train_classifier.py
```

## Demo

[Demo Video Placeholder](https://demo.sentinelaml.ng) | [Live Demo](https://sentinelaml.vercel.app)

## Team

| Name | Role | Background |
|------|------|------------|
| **Adaeze Okonkwo** | ML Lead | 4 years anomaly detection at Flutterwave; MSc ML (CMU) |
| **Chinedu Eze** | Backend/ML Engineer | 3 years fintech backend (Paystack); ML deployment specialist |
| **Fatima Bello** | Frontend/ML Engineer | 2 years React dashboards (Kuda); Data viz + ML UI |

## License

MIT License — see [LICENSE](LICENSE) for details.