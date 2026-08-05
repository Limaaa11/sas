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
| 0: Validation | 1-2 | 🔄 Current |
| 1: Core Infrastructure | 3-4 | ⏳ Coming |
| 2: Dashboard MVP | 6-7 | ⏳ Coming |
| 3: Alerts | 8 | ⏳ Coming |
| Launch | 11-12 | 🚀 Target |

## Support

- 📧 Email: [support@llm-guard.dev](mailto:support@llm-guard.dev)
- 💬 Discord: [Join community](#)
- 🐦 Twitter: [@llmguard](#)

---

**Status:** Pre-launch validation phase  
**Last Updated:** August 2026
