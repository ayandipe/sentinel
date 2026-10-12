# API Documentation (OpenAPI 3.0)

Base URL: `https://api.sentinelaml.ng/v1`

## Authentication
All endpoints require `Authorization: Bearer <JWT>` header.
CBN Auditor endpoints accept `X-API-Key` header.

## Endpoints

### Transactions

#### Score Transaction
```http
POST /transactions/score
```
Scores a single transaction in real-time.

**Request Body**:
```json
{
  "transaction_id": "string (UUID)",
  "customer_id": "string",
  "timestamp": "string (ISO 8601)",
  "amount": "number (float, NGN)",
  "channel": "enum: [POS, TRANSFER, USSD, ATM, WEB, MOBILE]",
  "beneficiary_bank": "string",
  "beneficiary_account": "string (10 digits)",
  "beneficiary_name": "string",
  "narration": "string (max 200)",
  "device_id": "string",
  "location": "string (Nigerian state)"
}
```

**Response (200)**:
```json
{
  "transaction_id": "string",
  "anomaly_score": "number (0-1)",
  "risk_level": "enum: [LOW, MEDIUM, HIGH, CRITICAL]",
  "alert_id": "string|null",
  "triggered_rules": "string[]",
  "processing_time_ms": "integer",
  "model_version": "string"
}
```

**Error Codes**:
- `400` - Validation error (missing/invalid fields)
- `401` - Invalid/expired token
- `422` - Unprocessable (e.g., duplicate transaction_id)
- `429` - Rate limit exceeded (1000 req/min)
- `503` - Model unavailable (fallback to rule engine)

**cURL Example**:
```bash
curl -X POST https://api.sentinelaml.ng/v1/transactions/score \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIs..." \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "TXN_A1B2C3D4E5F6",
    "customer_id": "CUST_0001234",
    "timestamp": "2026-01-15T14:30:00Z",
    "amount": 250000,
    "channel": "TRANSFER",
    "beneficiary_bank": "GTBank",
    "beneficiary_account": "0123456789",
    "beneficiary_name": "John Doe",
    "narration": "Invoice payment",
    "device_id": "DEV_ABC12345",
    "location": "Lagos"
  }'
```

#### Batch Score Transactions
```http
POST /transactions/batch-score
```
Scores up to 1000 transactions in one request.

**Request Body**:
```json
{
  "transactions": [TransactionObject, ...]
}
```

**Response (200)**:
```json
{
  "results": [ScoreResponse, ...],
  "batch_id": "string",
  "processing_time_ms": "integer"
}
```

---

### Alerts

#### List Alerts
```http
GET /alerts
```

**Query Parameters**:
| Param | Type | Default | Description |
|-------|------|---------|-------------|
| `status` | enum | `open` | `open`, `investigating`, `closed_fp`, `closed_tp`, `escalated` |
| `risk_level` | enum | - | `LOW`, `MEDIUM`, `HIGH`, `CRITICAL` |
| `assigned_to` | string | - | Analyst ID |
| `start_date` | date | - | ISO 8601 date |
| `end_date` | date | - | ISO 8601 date |
| `page` | integer | 1 | Page number |
| `size` | integer | 20 | Page size (max 100) |
| `sort` | string | `-timestamp` | Field to sort (prefix `-` for desc) |

**Response (200)**:
```json
{
  "alerts": [
    {
      "alert_id": "string",
      "transaction_id": "string",
      "customer_id": "string",
      "timestamp": "string",
      "amount": "number",
      "anomaly_score": "number",
      "risk_level": "string",
      "status": "string",
      "assigned_to": "string|null",
      "fraud_type_prediction": "string",
      "confidence": "number"
    }
  ],
  "pagination": {
    "page": 1,
    "size": 20,
    "total": 145,
    "pages": 8
  }
}
```

#### Get Alert Detail
```http
GET /alerts/{alert_id}
```

#### Get Alert Explanation
```http
GET /alerts/{alert_id}/explanation
```

**Response (200)**:
```json
{
  "alert_id": "string",
  "explanation": {
    "summary": "string",
    "primary_reasons": [
      {
        "feature": "string",
        "value": "number|boolean|string",
        "baseline": "number|null",
        "shap_value": "number",
        "description": "string"
      }
    ],
    "cbn_reason_codes": "string[]",
    "model_contributions": {
      "isolation_forest": "number",
      "autoencoder": "number",
      "xgboost_classifier": "number"
    },
    "generated_at": "string"
  }
}
```

#### Submit Alert Feedback
```http
POST /alerts/{alert_id}/feedback
```

**Request Body**:
```json
{
  "analyst_id": "string",
  "decision": "enum: [FALSE_POSITIVE, TRUE_POSITIVE, ESCALATE, NEED_MORE_INFO]",
  "reason": "string",
  "confidence": "enum: [LOW, MEDIUM, HIGH]"
}
```

---

### Models

#### Get Drift Status
```http
GET /models/drift
```

**Response (200)**:
```json
{
  "model_version": "string",
  "last_retrained": "string",
  "drift_checks": [
    {
      "feature": "string",
      "psi": "number",
      "threshold": "number",
      "status": "enum: [STABLE, WARNING, DRIFT_DETECTED]",
      "last_checked": "string"
    }
  ],
  "prediction_drift": {
    "ks_statistic": "number",
    "p_value": "number",
    "status": "enum: [STABLE, WARNING, DRIFT_DETECTED]"
  },
  "retraining_recommended": "boolean"
}
```

#### Trigger Retraining
```http
POST /models/retrain
```
*Requires `ml_engineer` role*

**Request Body**:
```json
{
  "trigger": "enum: [DRIFT, SCHEDULED, MANUAL, FEEDBACK_THRESHOLD]",
  "models": ["isolation_forest", "autoencoder", "xgboost"],
  "notes": "string"
}
```

---

### Compliance

#### Generate Compliance Report
```http
GET /compliance/report
```

**Query Parameters**:
| Param | Type | Required | Description |
|-------|------|----------|-------------|
| `period` | enum | Yes | `daily`, `weekly`, `monthly`, `quarterly`, `annual` |
| `format` | enum | No | `json`, `pdf`, `csv` (default: json) |
| `start_date` | date | Yes | ISO 8601 |
| `end_date` | date | Yes | ISO 8601 |

**Response (200 - JSON)**:
```json
{
  "report_id": "string",
  "period": "string",
  "generated_at": "string",
  "summary": { ... },
  "cbn_compliance": { ... },
  "download_url": "string"
}
```

#### Download Report
```http
GET /compliance/report/{report_id}/download
```
Returns PDF/CSV file stream.

#### Get CBN Requirement Mapping
```http
GET /compliance/requirements
```

**Response (200)**:
```json
{
  "requirements": [
    {
      "section": "string",
      "description": "string",
      "our_feature": "string",
      "status": "enum: [COMPLIANT, PARTIAL, NOT_IMPLEMENTED]",
      "evidence": "string"
    }
  ]
}
```

---

### Error Response Format

All errors follow RFC 7807:
```json
{
  "type": "https://api.sentinelaml.ng/errors/validation-error",
  "title": "Validation Error",
  "status": 400,
  "detail": "amount: must be positive",
  "instance": "/transactions/score",
  "errors": [
    {"field": "amount", "message": "must be positive"}
  ]
}
```

Common error types:
- `validation-error` (400)
- `unauthorized` (401)
- `forbidden` (403)
- `not-found` (404)
- `rate-limited` (429)
- `model-unavailable` (503)
- `internal-error` (500)