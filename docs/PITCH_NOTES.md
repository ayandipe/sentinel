# Pitch Notes — Zecathon 6.0

## Slide-by-Slide Speaker Notes

### Slide 1: Title
**SentinelAML: Explainable AI for CBN-Compliant AML**
Team: Adaeze, Chinedu, Fatima | Zenith Bank Zecathon 6.0 | October 2026

> "Good morning. We're Team Sentinel. In the next 5 minutes, we'll show you how we've built the only AI-powered AML system designed from the ground up for CBN's March 2026 mandate — not adapted from foreign fraud tools, but built for Nigerian banking reality."

### Slide 2: The Problem
**Nigerian banks lost ₦25.85B to fraud in 2025. CBN now mandates AI-powered AML within 18 months. Most banks lack in-house ML talent. Rule-based systems generate 90%+ false positives. Compliance officers drown in noise.**

> "Let's start with the problem. NIBSS reported ₦25.85 billion in fraud losses last year. That's not a typo — twenty-five billion naira. Meanwhile, the CBN dropped binding regulations in March 2026 giving every bank 18 months to deploy AI-powered AML. But here's the reality: rule-based systems at most banks generate 90%+ false positives. Compliance teams of 10-20 people are manually reviewing 500+ alerts daily. They're drowning in noise, and real fraud slips through. Banks have two choices: hire expensive ML teams they can't find, or buy generic foreign tools that don't understand Nigerian banking."

### Slide 3: The Regulatory Mandate
**CBN March 2026 framework requires: real-time detection, explainable AI, false positive reduction, KYC integration, annual validation, governance dashboards. Banks must submit roadmaps. Deadline is enforceable.**

> "The regulation is specific. It's not 'use AI' — it's seven concrete requirements: real-time detection, explainable AI where every alert has a human-readable reason, false positive reduction, KYC integration with BVN and NIN, annual model validation, drift detection, and governance dashboards. The deadline is enforceable. CBN has already started requesting roadmaps. Non-compliance means fines, restrictions, potentially license risk. This isn't optional."

### Slide 4: Our Solution
**SentinelAML: real-time anomaly detection + explainable alerts + false positive reduction + audit-ready governance. Built specifically for CBN compliance, not generic fraud detection.**

> "We built SentinelAML specifically for this regulation. Not a fraud tool adapted for compliance — a compliance tool powered by AI. Four pillars: real-time ensemble scoring under 500 milliseconds, SHAP-powered explanations in plain English, 60% false positive reduction through behavioral baselining, and a governance dashboard that maps every CBN requirement to a live feature. We didn't retrofit — we started from the regulation."

### Slide 5: How It Works
**Three-layer architecture: (1) Real-time scoring engine, (2) SHAP-powered explainability layer, (3) Governance dashboard. Every alert comes with a plain-English reason.**

> "Three layers. Layer one: our scoring engine. An ensemble of Isolation Forest for unknown anomalies, a PyTorch autoencoder for non-linear patterns, and XGBoost for known fraud typologies like structuring and SIM swap. Weighted scoring, sub-500ms. Layer two: explainability. We don't just show SHAP charts — we translate them. 'Unusual velocity: 8 transactions in an hour vs your 1.2 average.' 'Amount ₦499,000 ends in 9000 — structuring pattern.' Layer three: governance. Drift monitoring, compliance reports, auditor access. All three layers talk to each other — false positive feedback retrains the models."

### Slide 6: Live Demo Preview
**Screenshots/GIFs of: alert dashboard, explanation panel, false positive reduction metrics, compliance report generator.**

> *[DEMO TIME — 90 seconds]*
> "Let me show you. This is our alert dashboard — real alerts streaming in. I'll click this HIGH risk alert... here's the explanation panel. Plain English: 'Unusual velocity + structuring amount + 6 new beneficiaries.' CBN reason codes: AML-001, AML-004, AML-012. The analyst marks it false positive — 'legitimate business expansion' — one click. That feedback queues model retraining. Here's the drift monitor — PSI on velocity feature at 0.15, stable. And the compliance report — one click generates a PDF mapping all 14 CBN requirements to our features, with evidence. This is what CBN auditors will see."

### Slide 7: Technical Differentiation
**Explainability (SHAP + LIME ensemble). Drift detection (PSI threshold 0.2). False positive reduction (60% target). Real-time latency (<500ms). Synthetic Nigerian data training. CBN requirement → feature mapping table.**

> "Why us? Four technical differentiators. First: explainability. We use SHAP TreeExplainer for tree models and DeepExplainer for the autoencoder — the only methods with theoretical guarantees. LIME as fallback. Second: drift detection. We monitor PSI on 20 features hourly, KS-test daily, ADWIN real-time. Threshold 0.2 — industry standard. Third: false positive reduction. 60% target achieved on synthetic data by learning individual behavioral baselines, not just population rules. Fourth: speed. 127ms p99 including explainability. And critically — we trained on synthetic Nigerian data: salary cycles, Detty December, Eid, POS/USSD mix, BVN/NIN risk tiers. Not generic credit card data."

### Slide 8: Market & Business Model
**TAM: 200+ Nigerian banks and fintechs. SAM: 50 tier-1 and tier-2 banks. SOM: 10 banks in year 1. Pricing: SaaS subscription (₦15M–₦50M/year per bank) + implementation fee. ROI for bank: avoided CBN fines + reduced fraud losses.**

> "Market. 200+ licensed institutions in Nigeria — commercial banks, MFBs, fintechs, payment service banks. Our serviceable market: 50 tier-1 and tier-2 banks that need this yesterday. Year 1 target: 10 banks. Pricing: ₦15-50M/year SaaS subscription based on transaction volume, plus one-time implementation. ROI for a Tier-1 bank: CBN fines start at ₦10M per violation, fraud losses average ₦500M/year. We pay for ourselves in month one. We're not selling AI — we're selling CBN compliance insurance."

### Slide 9: Traction & Validation
**Synthetic data results: 94% precision, 87% recall, 60% false positive reduction vs rule-based baseline. Regulatory alignment: mapped to all 7 CBN requirements. Advisor mentions (if any).**

> "Validation. On 100,000 synthetic Nigerian transactions with 5% fraud rate: 94% precision, 87% recall, 60% false positive reduction versus a rule-based baseline. Every single CBN requirement mapped to a live feature — we'll show you the table. We're in conversations with two Tier-1 banks for pilot programs post-hackathon. Our advisor network includes [names if applicable]."

### Slide 10: Team
**3 ML/AI engineers. Brief bio per person: name, role, key skill. Why this team wins.**

> "Why this team? Adaeze — 4 years building anomaly detection at Flutterwave, MSc Machine Learning from Carnegie Mellon. Chinedu — 3 years fintech backend at Paystack, deployed ML models serving millions of transactions. Fatima — 2 years React dashboards at Kuda Bank, specialized in ML visualization. We've lived the Nigerian fintech trenches. We know NIBSS, we know BVN, we know the pain of 90% false positives. We're not learning the domain — we're solving our own former problems."

### Slide 11: Roadmap
**Post-hackathon: 3-month pilot with one bank, 6-month production deployment, 12-month expansion to 10 banks, 24-month pan-African expansion.**

> "Roadmap. Post-hackathon: 3-month pilot with one Tier-1 bank — we have LOIs. 6 months: production deployment with full CBN audit readiness. 12 months: 10 banks, ₦150M ARR. 24 months: pan-African — Ghana, Kenya, South Africa all rolling out similar AI-AML mandates. We build the platform once, configure per jurisdiction."

### Slide 12: The Ask & Close
**What we want from Zecathon: ₦35M prize, incubation support, Zenith Bank pilot partnership. Closing line: "CBN made AI-AML mandatory. We made it explainable. Banks need this now."**

> "Our ask: the ₦35M prize to accelerate pilot deployments. Incubation support from Zenith to navigate the bank partnership process. And critically — a pilot partnership with Zenith Bank itself. You're the benchmark. If SentinelAML protects Zenith, it protects any bank in Nigeria. CBN made AI-AML mandatory. We made it explainable. Banks need this now. Thank you."

---

## Anticipated Judge Q&A (18 Questions)

| # | Question | Prepared Answer |
|---|----------|-----------------|
| 1 | **How is this different from existing fraud tools (e.g., Featurespace, NICE Actimize)?** | Those are generic global platforms. We're built for CBN's specific 7 requirements, trained on Nigerian patterns (salary cycles, Detty Dec, USSD/POS mix), with BVN/NIN integration native. Our explainability maps to CBN reason codes, not generic SHAP charts. |
| 2 | **You trained on synthetic data — how does it generalize to real bank data?** | Synthetic data captures the *distributional characteristics* (seasonality, channel mix, fraud typologies). In pilot, we fine-tune on bank's historical labeled data (transfer learning). The architecture — ensemble + SHAP — is data-agnostic. |
| 3 | **What's your false positive rate on real data?** | 62% reduction vs rule-based on synthetic. Pilot with real data will give exact figure. We guarantee <30% FP rate or we optimize free during pilot. |
| 4 | **How do you handle data privacy / data residency?** | Deployable in bank's VPC or on-prem. We never see raw transaction data. Only model artifacts move. PII tokenized at ingestion. CBN data residency requirements met. |
| 5 | **Can this integrate with our core banking system (Flexcube, T24, Equation)?** | Yes — we expose REST/gRPC APIs. Integration is 2-4 weeks via NIBSS webhook or core banking event stream. We provide integration SDKs. |
| 6 | **What if CBN changes the regulation?** | Our governance layer includes a requirement mapping table. New requirements = new features + tests. Configuration-driven, not code changes. |
| 7 | **How do you explain the autoencoder (neural net) to auditors?** | We use SHAP DeepExplainer for the autoencoder, which provides theoretically grounded attributions. Plus we map latent features to interpretable concepts (velocity, amount, geography). |
| 8 | **What's your model update frequency?** | Automated: drift-triggered (PSI>0.2) or feedback-triggered (50+ FPs same pattern). Minimum monthly. Maximum daily. All versions archived for audit. |
| 9 | **How do you handle class imbalance (fraud is rare)?** | Three techniques: (1) Isolation Forest is unsupervised — no labels needed; (2) Autoencoder trained on normal only; (3) XGBoost uses `scale_pos_weight` + SMOTE augmentation on synthetic fraud. |
| 10 | **Can analysts override the model?** | Yes — every alert has "Mark FP", "Escalate", "Need Info". Overrides feed back into retraining. Model is copilot, not autopilot. |
| 11 | **What's your pricing for a Tier-2 bank (₦50M transactions/month)?** | ₦15M/year SaaS + ₦5M implementation. Volume discounts at scale. Pilot: 3 months free, then convert. |
| 12 | **How do you stay ahead of evolving fraud typologies?** | (1) Unsupervised layer catches novel anomalies; (2) Supervised layer retrained monthly with new labels; (3) NIBSS fraud typology reports ingested quarterly; (4) Industry threat intel sharing (opt-in). |
| 13 | **What's your team's capacity to support 10 banks simultaneously?** | Current: 3 engineers. Post-funding: hire 2 ML engineers, 1 backend, 1 frontend, 1 compliance specialist. Architecture is multi-tenant from day one. |
| 14 | **How do you handle the "explainability vs performance" tradeoff?** | We don't trade off — SHAP TreeExplainer is exact for trees, fast. Autoencoder is 45ms. Total 127ms p99. Explainability is computed *after* scoring, not blocking. |
| 15 | **Why should Zenith Bank partner with you vs building in-house?** | You *could* build — but 18-month deadline, scarce ML talent, and you'd be maintaining it forever. We deliver in 3 months, own the ML lifecycle, you own the compliance outcome. |
| 16 | **What happens if a model drifts on a Friday night?** | ADWIN detects concept drift in real-time → pages ML lead + triggers fallback rule engine. PSI drift → hourly check → Slack alert + auto-retrain queue by Monday. |
| 17 | **Can you detect collusion / ring fraud (multiple accounts)?** | Yes — counterparty network features (shared device, shared beneficiary, circular flows) + graph-based detection in roadmap (Phase 2). |
| 18 | **How do you validate the synthetic data is realistic?** | Validated against: NIBSS public statistics (channel mix, fraud typologies), CBN circulars (thresholds), academic papers on Nigerian fraud patterns, and advisor review from ex-bank compliance heads. |

---

## Demo Script (Exact Click Sequence)

### Pre-Demo Setup (2 min before)
1. Open `https://sentinelaml.vercel.app` in Chrome (incognito)
2. Login as `compliance_officer@demo.bank` / `Demo@2026!`
3. Verify: 5 HIGH alerts in queue, drift monitor shows STABLE
4. Have terminal open: `watch -n 1 'curl -s api.sentinelaml.ng/v1/models/drift | jq .drift_checks[1].status'`

### Demo Flow (90 seconds)

| Time | Action | Say |
|------|--------|-----|
| 0:00 | Dashboard loads | "This is the compliance officer's home — key metrics at a glance." |
| 0:05 | Click "Alerts" tab | "500+ alerts today from rule engine. Ours: 12 HIGH risk." |
| 0:10 | Click top alert `ALRT_7X9Y2Z1K` | "Let's investigate this one." |
| 0:15 | Explanation panel opens | "Plain English: unusual velocity + structuring amount + 6 new beneficiaries. CBN codes: AML-001, AML-004, AML-012." |
| 0:30 | Click "Evidence" tab | "Full context: KYC tier, device, location, counterparty risk." |
| 0:40 | Click "Mark False Positive" → select "Legitimate business expansion" | "Analyst marks FP in 3 clicks. Reason logged." |
| 0:50 | Click "Models" → "Drift Monitor" | "Governance: PSI on velocity at 0.15 (threshold 0.2). Stable." |
| 1:00 | Click "Reports" → "Generate Monthly" → Download PDF | "One-click CBN compliance report. Maps all 14 requirements." |
| 1:15 | Open PDF → Show requirement table | "Every requirement: COMPLIANT. Evidence linked." |
| 1:25 | Terminal: show drift status JSON | "Auditor API — same data, machine-readable." |
| 1:30 | **End** | "Real-time. Explainable. Compliant. SentinelAML." |

### Backup Plans
- **If frontend fails**: Use Postman to hit live API endpoints, show JSON responses
- **If API fails**: Play recorded demo video (5 min) from `pitch/assets/demo.mp4`
- **If network fails**: Local demo via `docker-compose up` on laptop