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

LLM-Guard is live and looking for early adopters.

👉 **[Try it now](https://sas-steel.vercel.app)** — sign in with GitHub, create a
project, and grab an API key. Free during beta.

## Tech Stack

**Backend:** FastAPI + Supabase PostgreSQL  
**Frontend:** Next.js 14 + Tailwind CSS  
**Deployment:** Fly.io (backend), Vercel (frontend)

## Timeline

| Phase | Weeks | Status |
|-------|-------|--------|
| 0: Validation | 1-2 | 🔄 Not started — early adopter recruitment is the open blocker |
| 1: Core Infrastructure | 3-4 | ✅ Done — schema, FastAPI backend, Python SDK, deployed to Fly.io |
| 1.5: Security & Hardening | 5 | 🔄 Encryption/RLS done, test coverage + lint clean; HMAC signing helper exists but isn't wired into `/v1/ingest` yet |
| 2: Dashboard MVP | 6-7 | ✅ Live — deployed to Vercel, verified end-to-end (GitHub OAuth → create project → SDK ingest → dashboard) |
| 3: Alerts | 8 | ✅ AlertDispatcher (Discord/Telegram) done in backend |
| Launch | 11-12 | 🚀 Target |

## What's Implemented

- **Database** ([supabase/schema.sql](supabase/schema.sql)): all core tables, indexes, RLS policies, encrypted API key storage, audit log, optional TimescaleDB hypertable block. Applied to a live Supabase project, with a synced `auth.users` → `public.users` trigger.
- **Backend** ([backend/](backend/)): FastAPI app with `/v1/ingest`, `/v1/projects`, `/v1/projects/{id}/usage`, `/v1/alerts`, `/v1/me`, LGPD data export/delete endpoints. Deployed to Fly.io. Session auth is verified against Supabase's own `/auth/v1/user` endpoint (not a local shared secret), rate limiting, structured logging, Sentry hook.
- **Frontend** ([frontend/](frontend/)): Next.js 14 dashboard deployed to Vercel — GitHub OAuth login, project creation, usage charts, logs table. Talks to the backend through a same-origin `/api/proxy/*` route so the browser never holds a backend-scoped token.
- **SDK** ([sdk/python/finops-monitor/](sdk/python/finops-monitor/)): zero-dependency Python client wrapping OpenAI/Anthropic/Gemini, async telemetry with local SQLite retry queue.
- **Deploy**: Dockerfile (multi-stage, repo-root build context) + `fly.toml` (rolling deploy, health checks) + GitHub Actions (test → deploy → auto-rollback on failure).

## Support

Open a [GitHub issue](https://github.com/Limaaa11/sas/issues) — that's the
fastest way to reach us during beta.

---

**Status:** Phase 1 & 2 complete and live — [dashboard](https://sas-steel.vercel.app) and [backend](https://llm-guard-api.fly.dev) deployed. Phase 0 (early adopter validation) is the open item.  
**Last Updated:** August 2026
