# 🏗️ FASES DE DESENVOLVIMENTO DETALHADAS

**Timeline Total:** 11-12 semanas até v1.0  
**Dedicação:** 1 dev full-time (ou 2 devs part-time 20h/semana)

---

## FASE 0: Validação & Planejamento
**Semanas 1-2 | 40 horas**

### Objetivo
Validar PMF antes de codar. Recrutar early adopters. Finmar arquitetura.

### Semana 1

#### Dia 1-2: Pesquisa de Mercado
- [ ] Analisar Helicone, LiteLLM, existing solutions
- [ ] Ler 5-10 posts sobre "LLM cost management" no HackerNews/Reddit
- [ ] Entrevistar 5 devs que usam LLMs (perguntas: "Como você rastreia custos?")
- [ ] Documento: Buyer journey + pain points

**Entrega:** Slide deck com insights

#### Dia 3-4: Positioning & Messaging
- [ ] Definir elevator pitch (30 segundos)
- [ ] Criar landing page básica (Carrd ou Webflow)
- [ ] Valor prop: "Monitor gastos com IA em 3 linhas de código"
- [ ] Setup de Early Waitlist (Convertkit, Substack, ou typeform)

**Código:**
```html
<h1>FinOps Monitor</h1>
<p>Know what you're spending on LLMs. In 3 lines of code.</p>
<button>Join Early Access</button>
```

#### Dia 5: Setup Inicial
- [ ] Criar GitHub org/repo
- [ ] Setup de Discord privado para early adopters
- [ ] Criar issue board (GitHub Projects)
- [ ] Setup Notion para documentação interna

**Checklist:**
```
repo: github.com/finops-monitor/finops-monitor
docs: notion.so/FinOps...
discord: https://discord.gg/...
landing: finops.app (Carrd)
```

### Semana 2

#### Dia 1-2: API Design (Design-First)
- [ ] Escrever OpenAPI 3.1 spec (ingest endpoint)
- [ ] Criar Mock Server (Prism ou Mockoon)
- [ ] Testar SDK contra mock (TDD style)

**Arquivo: openapi.yaml**
```yaml
openapi: 3.1.0
info:
  title: FinOps API
  version: 1.0.0
paths:
  /v1/ingest:
    post:
      summary: Submit usage log
      requestBody:
        content:
          application/json:
            schema:
              $ref: '#/components/schemas/UsageLog'
      responses:
        '200':
          description: Success
```

#### Dia 3: Database Schema Design
- [ ] Desenhar ER diagram (Excalidraw ou DBDocs)
- [ ] Escrever migrations SQL
- [ ] Validar com time (code review mental)

**Arquivo: schema.sql**
```sql
-- Validar índices, constraints, RLS
-- Testar com dados fictícios
```

#### Dia 4-5: SDK Mockup
- [ ] Escrever código SDK Python que você quer
- [ ] Deixar como pseudocódigo
- [ ] Compartilhar com 3 devs: "Isso faz sentido?"

**Exemplo:**
```python
from finops import FinopsClient

# Este é o código FINAL que vamos implementar
client = FinopsClient(api_key="pk_live_xxx")
response = client.chat.completions.create(...)
# Log automático para FinOps acontece internamente
```

#### Dia 5 (Final): Recrutar Early Adopters
- [ ] Postar no Indie Hackers: "Looking for early testers"
- [ ] Postar no r/entrepreneur: "Building X..."
- [ ] Email para 20 conhecidos (devs)
- [ ] Target: 10-15 interessados até Semana 3

**Template Email:**
```
Subject: Testing FinOps Monitor (simple LLM cost tracker)

Hi [Name],

I'm building a lightweight cost monitor for LLM apps. 
You just add 3 lines of code and get instant alerts on your Slack.

Interested in being an early tester (free during beta)?

[Link para formulário]
```

### Deliverables Phase 0
- ✅ PMF validated (10+ interviews done)
- ✅ Landing page live
- ✅ 10 early adopters commitados (list in notion)
- ✅ OpenAPI spec finalized
- ✅ Database schema approved
- ✅ GitHub repo setup (with README skeleton)

---

## FASE 1: Core Infrastructure
**Semanas 3-4 | 60 horas**

### Objetivo
Database + Auth + SDK funcionando. Dados sendo coletados.

### Semana 3

#### Dia 1: Environment Setup
- [ ] Python venv + pip requirements
- [ ] Node.js + npm setup
- [ ] Create Supabase project (free tier)
- [ ] Create Fly.io account + login
- [ ] Create Vercel account + login

**Checklist:**
```bash
# Backend
python3.11 -m venv venv
pip install -r requirements.txt
cp .env.example .env

# Frontend  
npm create next-app@latest finops-ui
cd finops-ui && npm install
```

#### Dia 2-3: Database Setup
- [ ] Create Supabase PostgreSQL instance
- [ ] Write migrations (Alembic)
- [ ] Create all tables (users, projects, api_keys, usage_logs, alerts)
- [ ] Enable RLS policies
- [ ] Enable TimescaleDB extension

**Terminal:**
```bash
# Create migration
alembic revision --autogenerate -m "Initial schema"

# Apply migration
alembic upgrade head

# Test with sample data
psql -c "INSERT INTO users..."
```

#### Dia 4: Supabase Auth Setup
- [ ] Create GitHub OAuth app (github.com/settings/developers)
- [ ] Configure Supabase Auth (GitHub provider)
- [ ] Test OAuth flow (sign in → callback → JWT)

**Test:**
```
1. Go to localhost:3000/login
2. Click "Sign in with GitHub"
3. Authorize
4. Redirected to dashboard
5. Check JWT in localStorage
```

#### Dia 5: FastAPI Base
- [ ] Create app/main.py with FastAPI instance
- [ ] Setup config via pydantic-settings
- [ ] Create database connection pool (asyncpg)
- [ ] Create health check endpoint (GET /health)
- [ ] Deploy skeleton to Fly.io

**Arquivo: app/main.py**
```python
from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI(title="FinOps API")

@app.get("/health")
async def health():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", reload=True)
```

### Semana 4

#### Dia 1-2: SDK Python Core
- [ ] Create finops package (pip-installable)
- [ ] Implement FinopsClient wrapper for OpenAI
- [ ] Implement request interceptor (non-blocking)
- [ ] Implement local queueing (if API down, retry later)

**Arquivo: finops/__init__.py**
```python
from finops.client import FinopsClient

class FinopsClient:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.http_client = httpx.AsyncClient()
    
    async def chat.completions.create(self, model, messages, **kwargs):
        # Call OpenAI normally
        response = await self.openai_client.create(...)
        
        # Send telemetry async (fire-and-forget)
        asyncio.create_task(self._record_usage(model, response))
        
        return response
```

#### Dia 3-4: Ingest Endpoint
- [ ] Create POST /v1/ingest endpoint
- [ ] Validate request signature (HMAC-SHA256)
- [ ] Parse usage_log schema
- [ ] Store in DB (async task)
- [ ] Return 200 immediately

**Arquivo: app/routers/ingest.py**
```python
from fastapi import APIRouter, Header, HTTPException
import hmac

router = APIRouter(prefix="/v1")

@router.post("/ingest")
async def ingest(
    request: UsageLogRequest,
    x_signature: str = Header(...)
):
    # Verify signature
    if not verify_signature(request, x_signature, api_key_secret):
        raise HTTPException(status_code=401, detail="Invalid signature")
    
    # Queue for processing
    process_usage_log.delay(request.dict())
    
    return {"received": True, "cost_usd": calculate_cost(request)}
```

#### Dia 5: Testing
- [ ] Write tests for SDK (pytest)
- [ ] Write tests for ingest endpoint
- [ ] Manual testing: End-to-end flow

**Test:**
```python
def test_sdk_records_usage():
    client = FinopsClient(api_key="test_key")
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": "Hi"}]
    )
    
    # Wait for async task
    time.sleep(1)
    
    # Verify log in database
    log = db.query(UsageLog).first()
    assert log.model == "gpt-4o"
    assert log.tokens_input == 1
```

### Deliverables Phase 1
- ✅ Supabase live (database + auth working)
- ✅ FastAPI running on Fly.io
- ✅ SDK published to PyPI (finops-monitor 0.1.0)
- ✅ Ingest endpoint working (tested with curl)
- ✅ 5 early adopters using SDK (collecting data)
- ✅ ~1000 logs in database

---

## FASE 1.5: Security & Hardening
**Semana 5 | 30 horas**

### Objetivo
Secure MVP antes de dashboard launch.

#### Dia 1-2: Encryption
- [ ] Encrypt API keys at rest (Supabase Vault)
- [ ] Rotate secrets safely
- [ ] Audit log all key access

**SQL:**
```sql
-- Supabase Vault
INSERT INTO vault.secrets (name, secret)
VALUES ('api_key_secret', 'pk_live_xxx');
```

#### Dia 3: Rate Limiting
- [ ] Setup Redis on Upstash
- [ ] Implement rate limiter middleware
- [ ] Limits: 1000/hour per API key

**Code:**
```python
from slowapi import Limiter

limiter = Limiter(key_func=get_api_key)

@app.post("/v1/ingest")
@limiter.limit("1000/hour")
async def ingest(...):
    pass
```

#### Dia 4-5: Testing & Monitoring
- [ ] Setup Sentry
- [ ] Add structured logging
- [ ] Manual security audit (OWASP top 10)

### Deliverables Phase 1.5
- ✅ API keys encrypted
- ✅ Rate limiting working
- ✅ Sentry errors being logged
- ✅ No critical security issues

---

## FASE 2: Dashboard MVP
**Semanas 6-7 | 80 horas**

### Objetivo
Web interface básica + visualizar dados de uso.

### Semana 6

#### Dia 1-2: Next.js Setup
- [ ] Create Next.js 14 project
- [ ] Setup Tailwind CSS + Shadcn/UI
- [ ] Setup Supabase auth integration
- [ ] Create layout/pages structure

**Estrutura:**
```
app/
├── layout.tsx
├── page.tsx (landing)
├── (auth)/
│   ├── login/page.tsx
│   └── logout/page.tsx
├── (app)/
│   ├── dashboard/page.tsx
│   ├── logs/page.tsx
│   ├── settings/page.tsx
│   └── layout.tsx (with navbar)
└── api/
    ├── auth/[...nextauth].ts
    └── proxy.ts (forward to backend)
```

#### Dia 3: Auth Flow
- [ ] Implement Supabase Auth hook (useAuth)
- [ ] Create Login page (GitHub button)
- [ ] Protect routes (middleware)
- [ ] Create User context

**Arquivo: hooks/useAuth.tsx**
```typescript
export function useAuth() {
  const [user, setUser] = useState(null)
  const supabase = useSupabase()
  
  useEffect(() => {
    supabase.auth.onAuthStateChange((event, session) => {
      setUser(session?.user)
    })
  }, [])
  
  return { user }
}
```

#### Dia 4-5: Dashboard Layout
- [ ] Create navbar (logo, user menu, project selector)
- [ ] Create sidebar (nav links)
- [ ] Create main layout (responsive)
- [ ] Setup dark mode toggle (next-themes)

**Components:**
```
components/
├── Navbar.tsx
├── Sidebar.tsx
├── ProjectSelector.tsx
└── Charts/
    ├── CostTrend.tsx
    ├── CostByModel.tsx
    └── CostByProvider.tsx
```

### Semana 7

#### Dia 1-2: Overview Page
- [ ] Fetch project data from API (GET /projects)
- [ ] Display KPI cards (Budget, Used, %, Trend)
- [ ] Add Tremor charts (Line, Bar, Donut)
- [ ] Add loading states + error boundaries

**Query:**
```typescript
const { data: project } = useQuery({
  queryKey: ['project', projectId],
  queryFn: async () => {
    const res = await fetch(`/api/projects/${projectId}`)
    return res.json()
  }
})

const { data: usage } = useQuery({
  queryKey: ['usage', projectId, 'last7days'],
  queryFn: () => fetchUsage(projectId, -7),
  staleTime: 60 * 1000 // 1 minute
})
```

#### Dia 3: Logs Table
- [ ] Create filterable table component
- [ ] Fetch logs from API (GET /usage/logs)
- [ ] Pagination (100 per page)
- [ ] Filters: model, status, date range

**Component:**
```typescript
const columns = [
  {
    accessorKey: "timestamp",
    header: "Time",
  },
  {
    accessorKey: "model",
    header: "Model",
  },
  {
    accessorKey: "tokens_input",
    header: "In",
  },
  {
    accessorKey: "cost_usd",
    header: "Cost",
    cell: ({row}) => `$${row.original.cost_usd.toFixed(4)}`
  }
]

<DataTable columns={columns} data={logs} />
```

#### Dia 4-5: Settings Page
- [ ] Form: Update budget
- [ ] List API keys
- [ ] Create new key (call API)
- [ ] Revoke key (delete)
- [ ] Show last used timestamp

**Form:**
```typescript
const form = useForm({
  resolver: zodResolver(settingsSchema),
  defaultValues: { budget: project.budget_monthly_usd }
})

<form onSubmit={form.handleSubmit(onSubmit)}>
  <label>Monthly Budget (USD)</label>
  <input {...form.register("budget")} type="number" />
  <button type="submit">Save</button>
</form>
```

### Deliverables Phase 2
- ✅ Dashboard deployed on Vercel
- ✅ Authentication working
- ✅ Overview page shows live data
- ✅ Logs table functional
- ✅ Settings page complete
- ✅ Responsive (mobile-friendly)

---

## FASE 3: Alertas
**Semana 8 | 40 horas**

### Objetivo
Alertas funcionando para Budget + Email, Slack, Discord.

#### Dia 1-2: Alert Model & Database
- [ ] Create alerts table (already in Phase 1)
- [ ] Create alert_history table
- [ ] Add alert endpoints (GET, POST, PATCH, DELETE)

**Endpoints:**
```
POST   /v1/alerts              -> Create
GET    /v1/alerts              -> List
PATCH  /v1/alerts/{id}         -> Update
DELETE /v1/alerts/{id}         -> Delete
GET    /v1/alerts/{id}/history -> History
```

#### Dia 3: Alert Engine (Background Job)
- [ ] Create Celery task: check_alerts()
- [ ] Logic: If budget exceeded -> trigger alert
- [ ] Debouncing: Max 1 alert/hour per type
- [ ] Scheduler: Run every 5 minutes

**Arquivo: app/tasks/alerts.py**
```python
@celery_app.task
def check_alerts():
    # Get all projects with alerts
    projects = db.query(Project).filter(Project.alerts.any()).all()
    
    for project in projects:
        cost_this_month = calculate_monthly_cost(project.id)
        
        for alert in project.alerts:
            if cost_this_month >= alert.threshold:
                # Check if already alerted in last hour
                last_alert = db.query(AlertHistory)\
                    .filter(AlertHistory.alert_id == alert.id)\
                    .order_by(AlertHistory.triggered_at.desc())\
                    .first()
                
                if not last_alert or last_alert.triggered_at < now() - timedelta(hours=1):
                    trigger_alert(alert, cost_this_month)
```

#### Dia 4: Email Notifications
- [ ] Setup Resend account + API key
- [ ] Create email template
- [ ] Implement send_email task

**Arquivo: app/services/notifications.py**
```python
from resend import Resend

def send_alert_email(user: User, alert: Alert, current_cost: float):
    client = Resend(api_key=RESEND_API_KEY)
    
    client.emails.send(
        from_="alerts@finops.app",
        to=user.email,
        subject=f"⚠️ Budget Alert: {alert.name}",
        html=f"""
        <h2>{alert.name}</h2>
        <p>Your project has reached ${current_cost:.2f} (threshold: ${alert.threshold:.2f})</p>
        <a href="https://finops.app/dashboard">View Dashboard</a>
        """
    )
```

#### Dia 5: Slack & Discord
- [ ] Implement Slack OAuth flow
- [ ] Store webhook URLs in DB
- [ ] Implement Discord webhook sending

**Slack OAuth Flow:**
```python
@router.get("/integrations/slack/callback")
async def slack_callback(code: str):
    # Exchange code for webhook URL
    response = httpx.post("https://slack.com/api/oauth.v2.access", json={
        "client_id": SLACK_CLIENT_ID,
        "client_secret": SLACK_CLIENT_SECRET,
        "code": code
    })
    
    webhook_url = response.json()["incoming_webhook"]["url"]
    
    # Save to DB
    db.update(Alert).set(
        config={"webhook_url": webhook_url}
    ).where(Alert.id == alert_id)
```

### Deliverables Phase 3
- ✅ Alert management UI functional
- ✅ Email alerts working
- ✅ Slack integration tested
- ✅ Discord integration tested
- ✅ Early adopters receiving alerts

---

## FASE 4: Polishing & Launch Prep
**Semana 9-10 | 50 horas**

### Objetivo
Dashboard bonito + documentação + preparar launch público.

### Semana 9

#### Dia 1-2: UI Polish
- [ ] Design review (com early adopters se possível)
- [ ] Fix layout issues
- [ ] Add animations (framer-motion basics)
- [ ] Improve error messages
- [ ] Dark mode refinement

#### Dia 3-4: Documentation
- [ ] Write SDK README + examples (Python, Node, etc)
- [ ] Write API docs (Swagger/Redoc)
- [ ] Write onboarding guide (3 steps)
- [ ] Create video tutorial (5 min)

**README Estrutura:**
```markdown
# FinOps Monitor

## Installation
\`\`\`bash
pip install finops-monitor
\`\`\`

## Quick Start
\`\`\`python
from finops import FinopsClient
client = FinopsClient(api_key="pk_live_xxx")
response = client.chat.completions.create(...)
\`\`\`

## Dashboard
Login at https://finops.app

## Support
Discord: [link]
Email: support@finops.app
```

#### Dia 5: Performance Tuning
- [ ] Optimize slow queries
- [ ] Add indexes where needed
- [ ] Reduce bundle size (Next.js analysis)
- [ ] Cache strategy review

### Semana 10

#### Dia 1-2: Testing & QA
- [ ] Full regression testing (checklist)
- [ ] Load testing (simulate 100 requests/sec)
- [ ] Test on mobile devices
- [ ] Browser compatibility (Chrome, Safari, Firefox)

**Checklist:**
```
[ ] Sign up flow
[ ] Create project
[ ] Generate API key
[ ] Send logs via SDK
[ ] View dashboard
[ ] Create alert (email)
[ ] Create alert (Slack)
[ ] Update settings
[ ] Mobile responsive
[ ] Dark mode works
```

#### Dia 3-4: Content & Marketing
- [ ] Prepare launch post (Dev.to, Medium)
- [ ] Prepare Product Hunt page
- [ ] Prepare Twitter thread
- [ ] Prepare Discord announcement

**Launch Post Outline:**
```
# FinOps Monitor: Know What You're Spending on LLMs

Problem: $50k LLM bills out of the blue?
Solution: 3-line SDK to track every API call

Features:
- Real-time cost tracking
- Slack/Discord alerts
- Dashboard with insights

Try now: [link]
Open source? Not yet (v2.0)
```

#### Dia 5: Pre-launch Checklist
- [ ] Sentry monitoring active
- [ ] Uptime monitoring active
- [ ] Support email/Discord ready
- [ ] Have fun! 🚀

### Deliverables Phase 4
- ✅ Dashboard production-ready
- ✅ Full documentation written
- ✅ Video tutorial created
- ✅ Launch content prepared
- ✅ All systems GO

---

## FASE 5: Launch & Iteration
**Semana 11-12+ | Continuous**

### Launch Day (Semana 11)

#### Morning
- [ ] Send email to waitlist (5000+)
- [ ] Post on Product Hunt
- [ ] Post on Dev.to, Indie Hackers
- [ ] Tweet thread + pin
- [ ] Discord announcement
- [ ] Monitor Sentry like a hawk

#### During Day
- [ ] Respond to all comments/emails
- [ ] Fix critical bugs immediately
- [ ] Celebrate wins 🎉

#### Evening
- [ ] Analyze early user behavior
- [ ] Identify quick wins

**Success Metrics (Day 1):**
- 100+ signups
- < 5 critical errors
- NPS feedback > 40

### Week 12+: Iteration

#### Daily
- [ ] Monitor errors
- [ ] Respond to user feedback
- [ ] Fix bugs
- [ ] Celebrate milestones

#### Weekly
- [ ] Product metrics review
- [ ] User feedback synthesis
- [ ] Prioritize next features
- [ ] Ship small improvements

**Metrics to Track:**
- Daily Active Users (DAU)
- Churn rate
- NPS score
- Error rate
- API latency P95
- Cost per user (your infra cost)

#### Roadmap (Post MVP)

**Semana 12-14 (v1.1):**
- [ ] Stripe Billing (automatic)
- [ ] Anomaly detection (simple ML)
- [ ] Telegram integration
- [ ] Export CSV
- [ ] Custom dashboard widgets
- [ ] API data export

**Semana 15-18 (v1.2):**
- [ ] SOC 2 certification
- [ ] Multi-team support
- [ ] Advanced analytics (cohort, retention)
- [ ] Integrations (Zapier, Make)
- [ ] Node.js SDK

**Semana 19+ (v2.0):**
- [ ] Open source SDK
- [ ] ML cost prediction
- [ ] GraphQL API option
- [ ] Mobile app
- [ ] On-premise option

---

## 📊 HORAS TOTAIS POR FASE

| Fase | Horas | Semanas |
|------|-------|---------|
| 0: Validação | 40h | 2 |
| 1: Core | 60h | 2 |
| 1.5: Security | 30h | 1 |
| 2: Dashboard | 80h | 2 |
| 3: Alertas | 40h | 1 |
| 4: Polish | 50h | 2 |
| 5: Launch | TBD | 1+ |
| **TOTAL** | **300h** | **11-12** |

---

## ⏰ CRONOGRAMA (GANTT)

```
Semana 1-2:   [Validação...............]
Semana 3-4:   [Core Infra..................]
Semana 5:     [Security...]
Semana 6-7:   [Dashboard........................]
Semana 8:     [Alertas..........]
Semana 9-10:  [Polish & Docs......................]
Semana 11-12: [Launch..............................]
Semana 13+:   [Iteration & Growth........(forever)]
```

---

## 🎯 DAILY STANDUP TEMPLATE

```
Yesterday:
- ✅ Completed X
- 🐛 Fixed bug Y

Today:
- [ ] Task A
- [ ] Task B
- [ ] Task C

Blockers:
- None | List any impediments

Notes:
- Any learnings?
```

---

## 🚀 GO/NO-GO CRITERIA

**Go-to-Launch Checklist:**

- [ ] No P0 bugs (crashes)
- [ ] No security issues (OWASP)
- [ ] 10+ verified early users testing
- [ ] < 100ms API latency P95
- [ ] Documentation complete
- [ ] Support channels ready
- [ ] Monitoring setup
- [ ] Backup & disaster recovery

**If ANY of above fails → Delay 1 week**

---

**Próximo Documento:** 05_SEGURANCA_COMPLIANCE.md
