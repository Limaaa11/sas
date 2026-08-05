# 📡 API Design - LLM-Guard

Design-first approach: Definir a API antes de codificar.

---

## Ingest Endpoint (Público)

### POST /v1/ingest

Recebe logs de consumo de LLM sem autenticação JWT (apenas API key + signature).

**Request:**

```json
{
  "api_key": "sk_live_xxx",
  "provider": "openai",
  "model": "gpt-4o",
  "input_tokens": 150,
  "output_tokens": 45,
  "latency_ms": 280,
  "timestamp": "2026-08-05T14:30:00Z",
  "request_id": "req_xxx"
}
```

**Headers:**
```
Authorization: Bearer sk_live_xxx
X-Signature: hmac-sha256(payload)
Content-Type: application/json
```

**Response (202 Accepted):**
```json
{
  "status": "queued",
  "cost_usd": 0.00287,
  "timestamp_processed": "2026-08-05T14:30:00.123Z"
}
```

**Error Handling:**
```json
400 Bad Request:
{
  "error": "invalid_request",
  "message": "Missing required fields"
}

401 Unauthorized:
{
  "error": "invalid_api_key",
  "message": "API key not found or revoked"
}

429 Too Many Requests:
{
  "error": "rate_limit_exceeded",
  "message": "1000/hour limit reached"
}
```

---

## Authenticated Endpoints (com JWT)

### Authentication

**GET /v1/auth/github**
- Redirect to GitHub OAuth
- Supabase handles exchange
- Returns JWT token

### Projects

**POST /v1/projects**
```json
{
  "name": "My AI App",
  "monthly_budget_usd": 500
}
```
Response: `201 Created` with project object

**GET /v1/projects**
- List all projects for authenticated user
- Response: `[{id, name, budget_monthly_usd, created_at, total_spend, % used}]`

**PATCH /v1/projects/{id}**
- Update name or budget
- Request: `{name?, monthly_budget_usd?}`

**DELETE /v1/projects/{id}**
- Soft delete (archive)

---

### API Keys

**POST /v1/projects/{id}/keys**
- Generate new API key
- Response: `{key: "sk_live_xxx", created_at}`
- ⚠️ Only shown once!

**GET /v1/projects/{id}/keys**
- List all keys for project
- Response: `[{id, name, prefix, created_at, last_used, is_active}]`

**DELETE /v1/projects/{id}/keys/{key_id}**
- Revoke key

---

### Usage Data

**GET /v1/projects/{id}/usage**

Query params:
- `from`: ISO date (default: 30 days ago)
- `to`: ISO date (default: now)
- `group_by`: day | model | provider (default: day)

Response:
```json
{
  "project_id": "proj_xxx",
  "total_cost_usd": 287.50,
  "total_tokens": 45000,
  "daily_costs": [
    {"date": "2026-08-05", "cost": 40.50},
    ...
  ],
  "by_model": [
    {"model": "gpt-4o", "cost": 120.50, "tokens": 20000},
    ...
  ],
  "by_provider": [
    {"provider": "openai", "cost": 275.00, "percentage": 95.6},
    ...
  ]
}
```

**GET /v1/projects/{id}/usage/logs**

Query params:
- `page`: 1 (default)
- `limit`: 100 (default, max 1000)
- `model`: filter by model
- `status`: success | error
- `from`, `to`: date range

Response:
```json
{
  "logs": [
    {
      "id": "log_xxx",
      "timestamp": "2026-08-05T14:30:00Z",
      "model": "gpt-4o",
      "provider": "openai",
      "tokens_input": 150,
      "tokens_output": 45,
      "cost_usd": 0.00287,
      "status": "success",
      "latency_ms": 280
    },
    ...
  ],
  "total": 1250,
  "page": 1,
  "per_page": 100
}
```

---

### Alerts

**POST /v1/projects/{id}/alerts**
```json
{
  "name": "Budget Alert",
  "type": "budget_limit",
  "threshold_usd": 400,
  "channel": "slack",
  "config": {
    "webhook_url": "https://hooks.slack.com/xxx"
  }
}
```

**GET /v1/projects/{id}/alerts**
- List alerts
- Response: `[{id, name, type, threshold, channel, created_at}]`

**PATCH /v1/projects/{id}/alerts/{id}**
- Update alert

**DELETE /v1/projects/{id}/alerts/{id}**
- Delete alert

**POST /v1/projects/{id}/alerts/{id}/test**
- Send test alert to verify channel works
- Response: `{status: "sent"}` or error

---

### Privacy Endpoints (LGPD/GDPR)

**GET /v1/privacy/export-my-data**
- Download all user data as JSON
- Response: `{user, projects, logs, alerts, ...}`

**DELETE /v1/privacy/delete-account**
- Request soft delete of account
- All data removed in 30 days
- Response: `{status: "requested"}`

---

## Error Codes

| Code | Status | Meaning |
|------|--------|---------|
| `invalid_request` | 400 | Missing/malformed data |
| `invalid_api_key` | 401 | API key not found |
| `unauthorized` | 401 | No JWT token |
| `forbidden` | 403 | No permission (wrong project) |
| `not_found` | 404 | Resource doesn't exist |
| `rate_limit_exceeded` | 429 | Too many requests |
| `internal_error` | 500 | Server error |

---

## Response Format

All responses:
```json
{
  "data": {...},
  "status": "success",
  "timestamp": "2026-08-05T14:30:00Z"
}
```

Errors:
```json
{
  "error": "error_code",
  "message": "Human readable message",
  "timestamp": "2026-08-05T14:30:00Z"
}
```

---

## Rate Limiting

**Per API Key:**
- Ingest: 1000 requests/hour
- API: 100 requests/minute

**Headers returned:**
```
X-RateLimit-Limit: 1000
X-RateLimit-Remaining: 950
X-RateLimit-Reset: 1628096400
```

---

## Security

- All endpoints require HTTPS
- Ingest accepts either JWT or API key + HMAC
- Sensitive data (api keys) never in logs
- Audit trail for all mutations
- CORS restricted to finops.app

---

**Status:** 🔄 Design phase  
**Next:** Implement in FastAPI (Fase 1)
