# Product Requirements Document

## User Personas

### 1. Compliance Officer (Primary)
- **Role**: Head of AML/CFT Compliance at Tier-1 bank
- **Pain**: Drowning in 500+ daily alerts from rule engine; 95% false positives; CBN audit in 3 months
- **Goal**: Reduce alert volume, prove CBN compliance, sleep at night
- **Tech comfort**: Low — needs plain English, not SHAP charts

### 2. Fraud Analyst (Secondary)
- **Role**: Level 1/2 analyst investigating alerts
- **Pain**: No context on *why* alert fired; manual lookup across 5 systems; no feedback loop
- **Goal**: Quick triage, one-click false positive marking, learn from decisions
- **Tech comfort**: Medium — comfortable with dashboards, not code

### 3. CBN Auditor (Tertiary)
- **Role**: Regulatory examiner reviewing bank's AML program
- **Pain**: Banks show generic fraud tools; no evidence of explainability, drift monitoring, KYC integration
- **Goal**: Read-only access to governance dashboard; download compliance report; verify requirement mapping
- **Tech comfort**: Low — needs executive summary, not technical details

---

## User Stories

### Epic: Real-Time Detection & Alerting

**US-001** As a **Compliance Officer**, I want **transactions scored in real-time (<500ms)**, so that **suspicious activity is caught before funds leave the bank**.
- AC: 99th percentile latency < 500ms; 99.9% uptime; horizontal scaling

**US-002** As a **Fraud Analyst**, I want **alerts streamed to my dashboard instantly**, so that **I can investigate while the trail is hot**.
- AC: WebSocket push < 1s after scoring; audible/visual notification; persistent across refresh

**US-003** As a **Compliance Officer**, I want **alerts prioritized by risk level (HIGH/MEDIUM/LOW)**, so that **my team focuses on the most dangerous first**.
- AC: Configurable thresholds; HIGH = score > 0.85; auto-assignment rules

### Epic: Explainable AI

**US-004** As a **Fraud Analyst**, I want **every alert to show a plain-English explanation**, so that **I understand why it fired without reading model weights**.
- AC: Top-3 reasons in natural language; CBN reason codes; generated in < 200ms

**US-005** As a **Compliance Officer**, I want **explanations to reference CBN regulation sections**, so that **I can justify decisions to auditors**.
- AC: Each reason maps to AML-XXX code; regulation section cited (e.g., "Section 4.2: Transaction Monitoring")

**US-006** As a **CBN Auditor**, I want **to sample 10 alerts and see consistent, auditable explanations**, so that **I can verify explainability requirement is met**.
- AC: Explanation immutable once generated; stored with alert; exportable

### Epic: False Positive Reduction

**US-007** As a **Fraud Analyst**, I want **to mark alerts as false positive with one click**, so that **the model learns and stops repeating the same mistake**.
- AC: Single button; reason dropdown + free text; feedback triggers retraining queue

**US-008** As a **Compliance Officer**, I want **false positive rate tracked and reported weekly**, so that **I can prove 60%+ reduction to CBN**.
- AC: Dashboard metric; trend chart; exportable CSV; baseline comparison

**US-009** As a **ML Lead**, I want **false positive feedback to automatically queue model retraining**, so that **improvements happen without manual intervention**.
- AC: 50+ FPs for same pattern → retraining job; notification on completion

### Epic: KYC Integration

**US-010** As a **Compliance Officer**, I want **customer risk tier (BVN/NIN) to automatically adjust alert thresholds**, so that **Tier 1 accounts get tighter monitoring**.
- AC: Tier 1 threshold = 0.65; Tier 2 = 0.75; Tier 3 = 0.85; real-time KYC refresh

**US-011** As a **Fraud Analyst**, I want **PEP/sanctions matches highlighted in alert context**, so that **I prioritize high-risk customers immediately**.
- AC: Red badge on alert; sanctions list auto-updated daily from NIBSS

### Epic: Governance & Drift

**US-012** As a **Compliance Officer**, I want **a governance dashboard showing model health**, so that **I can prove to CBN our AI is not degrading**.
- AC: PSI/KS charts; prediction distribution; retraining history; one-click PDF report

**US-013** As a **ML Lead**, I want **automated drift alerts via Slack/email**, so that **I catch model decay before it causes compliance failure**.
- AC: PSI > 0.2 → immediate alert; KS p < 0.01 → daily digest; ADWIN → instant

**US-014** As a **CBN Auditor**, I want **read-only API access to governance metrics**, so that **I can automate compliance verification**.
- AC: API key scoped to `/models/drift` and `/compliance/report`; rate limited; logged

---

## Non-Functional Requirements

| Requirement | Target | Measurement |
|-------------|--------|-------------|
| **Latency (p99)** | < 500ms per transaction | Load test: 1000 TPS sustained |
| **Uptime** | 99.9% | Monthly uptime report |
| **Explainability latency** | < 200ms per alert | SHAP computation time |
| **False positive rate** | < 25% (vs 90% rule-based) | Weekly measurement on labeled data |
| **Precision @ 87% recall** | > 90% | Monthly evaluation on holdout |
| **Drift detection** | PSI alert < 1 hour | Automated monitoring |
| **Data encryption** | AES-256 at rest, TLS 1.3 in transit | Security audit |
| **PII handling** | No raw PII in logs; tokenized in DB | Privacy audit |
| **Audit trail** | Immutable log of all alert actions | Tamper-proof log |
| **Scalability** | 10,000 TPS horizontal | Kubernetes HPA ready |