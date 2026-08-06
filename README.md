# LLM-Guard 🛡️

**Know what you're spending on LLMs. In 3 lines of code.**

LLM-Guard is a lightweight cost monitoring dashboard for AI applications. Track OpenAI, Anthropic Claude, Google Gemini, and other LLM API spending in real-time with instant alerts.

## The Problem

You integrate Claude API into your app. Everything works great. Then the bill comes: **$500 you didn't expect**.

- ❌ No visibility into LLM costs
- ❌ Surprises on billing day
- ❌ No way to alert when spending is high
- ❌ Manual cost tracking is tedious

## The Solution

**3 lines of code. Full visibility.**

```python
from finops import FinopsClient

client = FinopsClient(api_key="pk_live_xxx")
response = client.chat.completions.create(model="gpt-4o", messages=[...])
# Cost is logged automatically + visible in dashboard
```

## Features (MVP)

- ✅ Real-time cost tracking (OpenAI, Anthropic, Gemini, DeepSeek)
- ✅ Dashboard with KPIs (total spend, budget, % used, trend)
- ✅ Cost breakdown by model & provider
- ✅ Usage logs (filterable, searchable)
- ✅ Budget alerts (Email, Slack, Discord, Webhooks)
- ✅ API key management
- ✅ GitHub OAuth authentication

## Early Access

We're looking for early adopters to test LLM-Guard with.

👉 **[Join the waitlist](https://finops.app)** (launches Semana 8)

## Tech Stack

**Backend:** FastAPI + Supabase PostgreSQL  
**Frontend:** Next.js 14 + Tailwind CSS  
**Deployment:** Fly.io (backend), Vercel (frontend)

## Timeline

| Phase | Weeks | Status |
|-------|-------|--------|
| 0: Validation | 1-2 | 🔄 Early adopter recruitment in progress |
| 1: Core Infrastructure | 3-4 | ✅ Done — schema, FastAPI backend, Python SDK, Fly.io deploy |
| 1.5: Security & Hardening | 5 | 🔄 Encryption/RLS/HMAC done; test coverage + lint being finished |
| 2: Dashboard MVP | 6-7 | 🔄 In progress — Next.js scaffold |
| 3: Alerts | 8 | ✅ AlertDispatcher (Discord/Telegram) done in backend |
| Launch | 11-12 | 🚀 Target |

## What's Implemented

- **Database** ([supabase/schema.sql](supabase/schema.sql)): all core tables, indexes, RLS policies, encrypted API key storage, audit log, optional TimescaleDB hypertable block. Alembic migration + seed script included.
- **Backend** ([backend/](backend/)): FastAPI app with `/v1/ingest`, `/v1/projects`, `/v1/projects/{id}/usage`, `/v1/alerts`, `/v1/me`, LGPD data export/delete endpoints. JWT auth via Supabase, HMAC-signed ingest, rate limiting, structured logging, Sentry hook.
- **SDK** ([sdk/python/finops-monitor/](sdk/python/finops-monitor/)): zero-dependency Python client wrapping OpenAI/Anthropic/Gemini, async telemetry with local SQLite retry queue.
- **Deploy**: Dockerfile (multi-stage) + `fly.toml` (rolling deploy, health checks) + GitHub Actions (test → deploy → auto-rollback on failure).

## Support

- 📧 Email: [support@llm-guard.dev](mailto:support@llm-guard.dev)
- 💬 Discord: [Join community](#)
- 🐦 Twitter: [@llmguard](#)

---

**Status:** Phase 1 (core infrastructure) complete — Phase 2 (dashboard) in progress  
**Last Updated:** August 2026
