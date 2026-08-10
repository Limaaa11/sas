# 📋 Próximos Passos - LLM-Guard

## 🎯 Fase 0 - Status: INICIADA (paralela à Fase 1, já concluída em código)

### ✅ Completo
- [x] README.md com proposta de valor
- [x] Landing page (HTML)
- [x] API design document
- [x] Early adopters strategy
- [x] GitHub setup (issues templates)
- [x] Commit inicial

> **Nota:** As Fases 1 e 2 (Core Infrastructure + Dashboard) já foram implementadas
> e **deployadas** antes da validação de PMF ter sido formalmente fechada — schema
> SQL aplicado num projeto Supabase real, backend FastAPI no ar no Fly.io
> (https://llm-guard-api.fly.dev), SDK Python testado contra o backend real, e
> dashboard Next.js no ar na Vercel (https://sas-steel.vercel.app), com login
> GitHub OAuth, criação de projeto e ingest de uso verificados de ponta a ponta.
> O recrutamento de early adopters abaixo continua sendo o passo real pendente;
> não é mais um bloqueador técnico, é validação de mercado.

### 🔄 Em Progresso (Fazer AGORA)

**1. Recrutar Early Adopters (Dias 1-5)**

```bash
# Step 1: Create Google Form
# URL: https://forms.google.com/
# Copy template from docs/EARLY_ADOPTERS.md

# Step 2: Post to Indie Hackers
# - Title: "Show IH: LLM-Guard - Know What You're Spending on LLMs"
# - Link landing page: https://github.com/limaaa11/sas/blob/main/landing/index.html
# - Ask for feedback + form link

# Step 3: Post to Reddit
# - r/entrepreneur
# - r/llm
# - r/webdev

# Step 4: Send emails
# - List 20 contacts (devs using LLMs)
# - Use template from docs/EARLY_ADOPTERS.md

# Target: 10+ confirmados por fim da semana
```

**2. Create Discord Server**

```bash
1. Go to discord.com
2. Create "LLM-Guard Early Access" server
3. Channels:
   - #announcements
   - #feedback
   - #bugs
   - #ideas
   - #general
4. Invite early adopters (as they confirm interest)
```

**3. Schedule Early Adopter Calls (Day 5-7)**

```bash
# Pick top 5-10 interested people
# 15-min call: Understanding their pain points
# Record learnings in: docs/EARLY_ADOPTERS.md (section: "Learnings")
```

---

## 📅 Timeline

| Date | What | Deliverable |
|------|------|-------------|
| Today | Repository setup | ✅ Done |
| Days 1-5 | Recruit early adopters | 10+ confirmados |
| Days 4-5 | Schedule calls | 5 calls booked |
| Days 6-7 | Early adopter calls | Feedback doc |
| End of Week 2 | Validate PMF | "Green light" for Phase 1 |

---

## 🎬 When to Start Phase 1

**Go to Phase 1 if:**
- ✅ 10+ early adopters confirmed
- ✅ Positive feedback (> 80% "yes")
- ✅ Calls show real pain point
- ✅ API design validated
- ✅ Database schema agreed

**Pivot if:**
- ❌ < 5 people interested → Adjust messaging
- ❌ Most feedback: "Nice but I don't need it" → New positioning
- ❌ "It's too complex" → Simplify MVP

---

## 📊 Success Metrics (Fase 0)

```
Early Adopter Goal:     15-20 people
Strong Interest:        10+ saying "YES, want to test"
Call Conversions:       5+ willing to call
NPS Feedback:           +40 (0-10 scale)
Pain Point Validation:  3+ mentions same problem
```

---

## 🚀 Phase 1 & 2 — Status: ✅ Done, deployed, verified end-to-end

**What was built and is live:**
1. ✅ Supabase schema applied to a live project — [supabase/schema.sql](supabase/schema.sql)
2. ✅ FastAPI backend (projects, usage, alerts, ingest, auth/LGPD routers), deployed to Fly.io — https://llm-guard-api.fly.dev
3. ✅ SDK Python (`finops-monitor`, zero required deps, local retry queue) — tested against the live backend
4. ✅ Ingest endpoint `/v1/ingest` (rate-limited, cost calculator) — verified with a real SDK call end-to-end
5. ✅ Fly.io deploy pipeline (Dockerfile, `fly.toml`, GitHub Actions with auto-rollback)
6. ✅ Dashboard (Next.js), deployed to Vercel — https://sas-steel.vercel.app — GitHub OAuth login, project creation, usage charts, logs table all working against the live backend

**Known gaps (small, not blockers):**
- [ ] HMAC request signing exists (`sign_payload`/`verify_signature`, tested) but isn't enforced on `/v1/ingest` yet
- [ ] `/logs` page has no route yet (sidebar links to it; `LogsTable` component exists, just needs a page)
- [ ] `FLY_API_TOKEN` GitHub secret unconfirmed — needed for CI to auto-deploy on push to `main`

See: `PHASE_0.md` for full Fase 0 details

---

## 📞 Support

Questions? Open a GitHub Issue or check:
- `README.md` - Product overview
- `docs/EARLY_ADOPTERS.md` - Recruitment strategy
- `docs/API_DESIGN.md` - Technical design
- `PHASE_0.md` - Phase details

---

**Current Date:** August 10, 2026  
**Phase Status:** Phases 1 & 2 live and verified end-to-end. Phase 0 (early adopter validation) is the open item.  
**Target Launch:** Week 11-12 (public)
