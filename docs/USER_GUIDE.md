# SentinelAML User Guide

## For Compliance Officers

### Getting Started

1. **Login**: Navigate to `https://sentinelaml.vercel.app/login`
   - Use your bank-issued credentials (SSO via Azure AD / Okta)
   - Select your institution from dropdown

2. **Dashboard Overview** (Home page)
   - **Key Metrics**: Today's alerts, False positive rate, Model health, Fraud prevented (₦)
   - **Risk Heatmap**: Geographic distribution of alerts
   - **Trend Charts**: Alert volume, FP rate, Drift indicators (7/30 day)

### Managing Alerts

1. **View Alerts** → Click "Alerts" in sidebar
2. **Filter**: Use filter bar (Status, Risk Level, Date Range, Assigned To)
3. **Sort**: Click column headers (default: newest first)
4. **Bulk Actions**: Select multiple → Assign / Mark FP / Export

### Reading Explanations

1. Click any alert row → **Alert Detail Panel** opens on right
2. **Explanation Tab** shows:
   - **Summary**: One-sentence reason
   - **Top Reasons**: Ranked by SHAP impact
   - **CBN Codes**: Regulatory reason codes (AML-XXX)
   - **Model Breakdown**: How each model contributed
3. **Evidence Tab**: Raw transaction data, KYC context, counterparty info

### Marking False Positives

1. In Alert Detail → Click **"Mark False Positive"**
2. Select reason: `Legitimate business expansion`, `Salary/bonus payment`, `Known vendor`, `Other`
3. Add notes (optional but recommended)
4. Click **Confirm** → Feedback logged, model retraining queued

### Generating Compliance Reports

1. **Reports** → Click "Generate Report"
2. Select: Period (Monthly/Quarterly), Format (PDF/CSV)
3. Click **Generate** → Report queued (typically < 30 seconds)
4. Download from **Report History** table
5. **Auto-schedule**: Set monthly auto-generation + email delivery

### CBN Audit Preparation

1. **Auditor Access**: Create read-only API key in Settings → API Keys
2. **Scope**: Limit to `/models/drift`, `/compliance/report`, `/alerts` (sample only)
3. **Evidence Package**: One-click export of:
   - Model cards (training data, hyperparameters, metrics)
   - Drift history (PSI/KS charts)
   - Alert explanations (sampled)
   - FP reduction trend
   - KYC integration logs

---

## For Fraud Analysts

### Daily Workflow

```
1. Open Dashboard → Review HIGH/CRITICAL alerts first
2. Click alert → Read explanation (30 sec)
3. Check Evidence tab → Verify counterparty, device, location
4. Decision:
   - TRUE POSITIVE → Click "Escalate to Investigations"
   - FALSE POSITIVE → Click "Mark FP" + select reason
   - UNSURE → Click "Need More Info" + assign to senior
5. Next alert (keyboard shortcut: `J` / `K`)
```

### Keyboard Shortcuts
| Key | Action |
|-----|--------|
| `J` / `K` | Next / Previous alert |
| `F` | Mark False Positive |
| `E` | Escalate |
| `N` | Need More Info |
| `/` | Focus search/filter |
| `?` | Show shortcuts |

### Investigation Tips

- **Structuring (AML-004)**: Look for amounts just below ₦500k, ₦5M, ₦10M thresholds
- **SIM Swap (AML-007)**: New device + high-value USSD + unusual hour
- **Mule Account (AML-018)**: New beneficiary (<30 days) + rapid succession + POS cash-out
- **Account Takeover (AML-016)**: Impossible travel + channel switch + password reset prior

---

## For CBN Auditors

### Read-Only Dashboard Access

1. Receive API key from bank compliance team
2. Access: `https://api.sentinelaml.ng/v1/compliance/requirements`
3. Verify all 14 requirements show `COMPLIANT`
4. Download latest compliance report: `GET /compliance/report?period=monthly&format=pdf`

### Key Metrics to Verify

| Metric | CBN Expectation | Where to Find |
|--------|-----------------|---------------|
| Real-time scoring latency | < 500ms p99 | `/models/drift` → `processing_time_ms` |
| Explainability coverage | 100% alerts | `/alerts/{id}/explanation` (sample 10+) |
| False positive rate | < 30% | Compliance report → `false_positive_rate` |
| Drift monitoring | Automated + alerting | `/models/drift` → `drift_checks` |
| KYC integration | Real-time | Check `kyc_tier` in alert context |
| STR generation | One-click | Alert detail → "Generate STR" |

---

## Screenshots (Placeholders)

| Screen | Description |
|--------|-------------|
| `login.png` | SSO login with bank selector |
| `dashboard.png` | KPI cards, heatmap, trend charts |
| `alerts_list.png` | Filterable, sortable alert table |
| `alert_detail.png` | Split view: transaction + explanation + evidence |
| `explanation_panel.png` | SHAP bar chart + natural language reasons |
| `drift_monitor.png` | PSI trend lines + threshold bands |
| `compliance_report.png` | PDF report with CBN compliance matrix |
| `auditor_view.png` | Read-only requirement mapping table |

---

## FAQ

**Q: How often are models retrained?**
A: Automatically when drift detected (PSI > 0.2) or 50+ false positives for same pattern. Minimum monthly.

**Q: Can we customize the anomaly threshold per branch?**
A: Yes — thresholds configurable per KYC tier, branch, or customer segment via API.

**Q: What happens if the ML service is down?**
A: Automatic fallback to rule-based engine (configurable rules) with alert tagging `ML_FALLBACK`.

**Q: Is our transaction data used to train models for other banks?**
A: **Never**. Each bank's data trains only their model. Models are deployed in your VPC/on-prem.

**Q: How do you handle BVN/NIN data?**
A: Tokenized at ingestion. Original encrypted in HSM. Only tokens flow through feature store.

**Q: Can we export raw SHAP values for our own analysis?**
A: Yes — `/alerts/{id}/explanation` includes full SHAP vector; CSV export available.

**Q: What's the false positive reduction vs our current rule engine?**
A: 62% reduction measured on synthetic data mimicking Nigerian patterns. Pilot with your data for exact figure.

**Q: How long to deploy in production?**
A: 3-month pilot → 6-month production. We provide integration APIs, not core banking changes.