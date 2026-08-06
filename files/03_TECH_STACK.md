# ⚙️ TECH STACK DETALHADO

---

## DECISÃO GERAL: Modern, Proven, Developer-Friendly

### Princípios de Seleção
1. **Simplicidade:** Reduzir complexidade operacional
2. **Velocidade:** Máxima produtividade do dev
3. **Escalabilidade:** Suportar 10-100k requisições/dia
4. **Custo:** Serverless/managed quando possível
5. **Community:** Ativa e bem documentada

---

## 📌 STACK RESUMIDO

```
┌─────────────────┐
│   Frontend      │ Next.js 14 + TypeScript + Tailwind + Shadcn/UI + Tremor
├─────────────────┤
│   Backend       │ Python 3.11 + FastAPI + Pydantic
├─────────────────┤
│   Database      │ Supabase (PostgreSQL 15)
├─────────────────┤
│   Cache/Queue   │ Upstash Redis + Bull Queue
├─────────────────┤
│   TimeSeries    │ TimescaleDB (extension do Postgres)
├─────────────────┤
│   Auth          │ Supabase Auth + OAuth GitHub
├─────────────────┤
│   Hosting       │ Vercel (Frontend) + Fly.io (Backend)
├─────────────────┤
│   Payments      │ Stripe Billing (v1.1)
├─────────────────┤
│   Monitoring    │ Sentry + OpenTelemetry + Uptime.com
├─────────────────┤
│   CDN/Assets    │ Vercel CDN (automático)
└─────────────────┘
```

---

## 🎨 FRONTEND

### Framework: Next.js 14 (App Router)

**Versão:** 14.0+

**Por que:**
- ✅ React 18 + Server Components (melhor performance)
- ✅ App Router (file-based routing, sem config)
- ✅ Built-in Image Optimization
- ✅ API Routes para proxy simples
- ✅ Deployment trivial em Vercel
- ✅ Incremental Static Regeneration (ISR)
- ✅ Middleware para rate limiting

**Alternativas Consideradas:**
- Remix: Mais poderoso, mas overkill para MVP
- SvelteKit: Comunidade menor, menos libs
- Astro: Foca em static sites, menos interativo

**Configuração Padrão:**
```javascript
// next.config.js
module.exports = {
  reactStrictMode: true,
  swcMinify: true,
  images: {
    domains: ['cdn.supabase.co'],
  },
  env: {
    NEXT_PUBLIC_SUPABASE_URL: process.env.NEXT_PUBLIC_SUPABASE_URL,
    NEXT_PUBLIC_SUPABASE_ANON_KEY: process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY,
  },
};
```

---

### Linguagem: TypeScript (Strict Mode)

**Versão:** 5.2+

**Por que:**
- ✅ Pega erros em build time (não produção)
- ✅ Autocomplete excelente
- ✅ Refactoring seguro
- ✅ Self-documenting (tipos são documentação)

**Config:**
```json
{
  "compilerOptions": {
    "strict": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "forceConsistentCasingInFileNames": true
  }
}
```

---

### Styling: Tailwind CSS + Shadcn/UI

**Tailwind:** v3.3+  
**Shadcn/UI:** Latest

**Por que Tailwind:**
- ✅ Utility-first, sem CSS duplication
- ✅ Performance (PurgeCSS automático)
- ✅ Theming via config
- ✅ Documentação excelente

**Por que Shadcn/UI (não Material/Chakra):**
- ✅ Componentes copiáveis (não npm package)
- ✅ Customização máxima
- ✅ Baseado em Radix UI (acessibilidade)
- ✅ Shadcn é conhecido (indie dev-friendly)
- ✅ Dark mode nativo

**Componentes que vamos usar:**
- Button, Input, Select, Modal, Alert, Badge
- Tabs, Card, Dropdown, Loader, Toast
- Table (simples), Form (react-hook-form)

---

### Gráficos: Tremor (não Recharts)

**Versão:** 3.0+

**Por que:**
- ✅ Designed para FinOps/Analytics
- ✅ Tema corporativo (premium look)
- ✅ Integrado com Tailwind
- ✅ KPI cards, line charts, bar charts
- ✅ Light/dark mode automático
- ✅ Responsivo
- ❌ Menos customizável que Recharts
- ❌ Mas para MVP, é perfeito

**Alternativas Rejeitadas:**
- Recharts: Bonito mas genérico
- Chart.js: Dated visual
- D3: Overkill, curva de aprendizado

**Gráficos que vamos usar:**
```jsx
<LineChart>  // Custo diário
<BarChart>   // Custo por modelo
<DonutChart> // Custo por provedor (ou AreaChart)
<AreaChart>  // Custo acumulado no mês
<KpiCard>    // Cards de métrica
```

---

### Autenticação Frontend: Supabase Auth + React

**Lib:** @supabase/auth-js + @supabase/supabase-js

**Fluxo:**
1. GitHub OAuth (botão "Sign in with GitHub")
2. Supabase Auth handle (seguro, JWTs)
3. Armazenar token no localStorage
4. Renovar token automaticamente antes de expirar

**Context/Provider:**
```typescript
// contexts/auth.tsx
import { useSupabase } from '@/hooks/useSupabase'

export function useAuth() {
  const { data: { user }, isLoading } = useSupabase()
    .auth.onAuthStateChange()
  return { user, isLoading }
}
```

---

### HTTP Client: TanStack Query (React Query)

**Versão:** v5+

**Por que:**
- ✅ Caching automático
- ✅ Refetch automático em background
- ✅ Deduplicação de requisições
- ✅ Retry automático
- ✅ Optimistic updates
- ✅ Sincronização entre abas do browser

**Exemplo:**
```typescript
const { data: usage } = useQuery({
  queryKey: ['usage', projectId],
  queryFn: async () => {
    const res = await fetch(`/api/usage?project=${projectId}`)
    return res.json()
  },
  staleTime: 30 * 1000, // 30s
})
```

---

### Form State: React Hook Form + Zod

**Versão:** React Hook Form 7.48+, Zod 3.22+

**Por que:**
- ✅ Zero overhead (não re-render toda form)
- ✅ Validação via Zod (type-safe)
- ✅ Erro messages automáticas
- ✅ Integrado com Shadcn/UI

**Exemplo:**
```typescript
const schema = z.object({
  budget: z.number().min(1),
  alertThreshold: z.number().min(1).max(100),
})

const form = useForm({ resolver: zodResolver(schema) })
```

---

### Monitoramento Frontend: Sentry

**Versão:** Latest

**Configuração:**
```typescript
import * as Sentry from "@sentry/nextjs"

Sentry.init({
  dsn: process.env.NEXT_PUBLIC_SENTRY_DSN,
  environment: process.env.NODE_ENV,
  integrations: [
    new Sentry.Replay({ maskAllText: true }),
  ],
})
```

---

## 🐍 BACKEND

### Framework: FastAPI (Python 3.11)

**Versão:** 0.104+

**Por que:**
- ✅ Async/await nativo (ASGI)
- ✅ Validação automática com Pydantic
- ✅ OpenAPI/Swagger automático
- ✅ Performance comparável a Node.js (benchmarks)
- ✅ Melhor que Flask para aplicações com complexidade média
- ✅ Type hints = documentação auto

**Alternativas Rejeitadas:**
- Django: Overkill, monolítico
- Flask: Sem validação automática
- Go: Reduz produtividade (não Python)

**Estrutura de Projeto:**
```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py (instância FastAPI)
│   ├── config.py (settings)
│   ├── dependencies.py (injeção)
│   ├── routers/
│   │   ├── auth.py
│   │   ├── projects.py
│   │   ├── usage.py
│   │   ├── alerts.py
│   │   └── ingest.py
│   ├── schemas/ (Pydantic models)
│   ├── models/ (SQLAlchemy ORM)
│   ├── services/ (lógica de negócio)
│   ├── utils/
│   ├── middleware/
│   └── exceptions.py
├── migrations/
├── tests/
├── requirements.txt
└── Dockerfile
```

---

### Dependências Python Essenciais

```txt
# Versões fixas recomendadas

# Core
fastapi==0.104.1
uvicorn==0.24.0
pydantic==2.4.2
pydantic-settings==2.0.3

# Database
sqlalchemy==2.0.23
alembic==1.12.1
asyncpg==0.29.0  # Driver PostgreSQL async

# Auth
supabase==2.3.4  # Supabase Python SDK
pyjwt==2.8.0

# Tasks/Queue
celery==5.3.4
redis==5.0.0

# Security
python-jose==3.3.0
passlib==1.7.4
bcrypt==4.1.1

# Utils
python-dotenv==1.0.0
httpx==0.25.1  # async HTTP client
pydantic-extra-types==2.2.0

# Monitoring
sentry-sdk==1.38.0
opentelemetry-api==1.20.0
opentelemetry-sdk==1.20.0

# Testing
pytest==7.4.3
pytest-asyncio==0.21.1
httpx==0.25.1

# Linting
ruff==0.1.8
black==23.12.0
```

---

### Validação & Schemas: Pydantic v2

**Exemplo:**
```python
from pydantic import BaseModel, Field
from datetime import datetime

class UsageLogRequest(BaseModel):
    project_id: str
    model: str
    provider: str  # openai, anthropic, google
    tokens_input: int
    tokens_output: int
    status: str  # success, error
    timestamp: datetime
    
    class Config:
        json_schema_extra = {
            "example": {
                "project_id": "proj_xxx",
                "model": "gpt-4o",
                "provider": "openai",
                "tokens_input": 150,
                "tokens_output": 45,
                "status": "success",
                "timestamp": "2026-08-05T14:30:00Z"
            }
        }
```

---

### Database ORM: SQLAlchemy 2.0 + async

**Versão:** 2.0.23

**Por que:**
- ✅ ORM poderoso
- ✅ Suporte async nativo
- ✅ Migrations automáticas (Alembic)
- ✅ Type hints suportados

**Exemplo Model:**
```python
from sqlalchemy import Column, DateTime, Numeric, String, Integer
from sqlalchemy.orm import declarative_base
from datetime import datetime

Base = declarative_base()

class UsageLog(Base):
    __tablename__ = "usage_logs"
    
    id = Column(String(36), primary_key=True)
    project_id = Column(String(36), ForeignKey("projects.id"))
    model = Column(String(100))
    provider = Column(String(50))
    tokens_input = Column(Integer)
    tokens_output = Column(Integer)
    cost_usd = Column(Numeric(10, 5))
    timestamp = Column(DateTime, default=datetime.utcnow)
    status = Column(String(20))  # success, error
```

---

### Async Database Driver: asyncpg

**Versão:** 0.29.0

**Por que:**
- ✅ Driver PostgreSQL mais rápido (C extension)
- ✅ Pool de conexões automático
- ✅ Integra perfeitamente com FastAPI

**Config no FastAPI:**
```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/finops"

engine = create_async_engine(DATABASE_URL, echo=False, pool_size=20)
```

---

### Background Tasks: Celery + Redis

**Versão:** Celery 5.3.4, Redis 5.0.0

**Por que:**
- ✅ Processamento async de logs
- ✅ Retry automático
- ✅ Rate limiting
- ✅ Monitoring via Flower (opcional)

**Tarefas em MVP:**
1. `process_usage_log` - Salvar log, calcular custo, verificar alertas
2. `send_alert` - Enviar notificação Slack/Discord/Email
3. `update_project_metrics` - Agregado diário/mensal

**Config:**
```python
from celery import Celery

celery_app = Celery(
    'finops',
    broker='redis://upstash.redis.io:xxx',
    backend='redis://upstash.redis.io:xxx',
)

@celery_app.task(bind=True, max_retries=3)
async def process_usage_log(self, usage_dict):
    try:
        # Logic aqui
        pass
    except Exception as exc:
        # Retry in 60 seconds
        self.retry(exc=exc, countdown=60)
```

---

### Autenticação: JWT via Supabase + Custom

**Fluxo:**
1. Supabase Auth handle login (via GitHub)
2. Supabase retorna JWT
3. Frontend envia JWT em header Authorization
4. Backend valida JWT com chave pública do Supabase
5. Se válido, injeta `current_user` via dependency

**Middleware:**
```python
from fastapi import Depends, HTTPException, status
from supabase import create_client

async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        user = supabase.auth.get_user(token)
        return user
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid token")
```

---

### Segurança: HMAC-SHA256 para Webhooks

**Assinatura de Requests:**
```python
import hmac
import hashlib

# Backend gera signature ao criar chave API
def create_api_key(project_id):
    secret = secrets.token_urlsafe(32)
    key_hash = hashlib.sha256(secret.encode()).hexdigest()
    return secret, key_hash  # Secret retorna ao cliente, hash salva em BD

# Cliente (SDK) assina request
def sign_request(payload: dict, api_secret: str) -> str:
    msg = json.dumps(payload, sort_keys=True)
    signature = hmac.new(
        api_secret.encode(),
        msg.encode(),
        hashlib.sha256
    ).hexdigest()
    return signature

# Server valida
def verify_signature(payload, signature, api_secret):
    msg = json.dumps(payload, sort_keys=True)
    expected = hmac.new(
        api_secret.encode(),
        msg.encode(),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(signature, expected)
```

---

### Rate Limiting: Upstash Redis + Middleware

**Versão:** Redis 5.0.0

**Middleware:**
```python
from slowapi import Limiter
from slowapi.util import get_remote_address

limiter = Limiter(key_func=get_remote_address)

# Aplicar a rotas específicas
@app.post("/v1/ingest")
@limiter.limit("1000/hour")
async def ingest(request: Request):
    ...
```

---

## 💾 DATABASE

### Primário: Supabase (PostgreSQL 15)

**Por que:**
- ✅ PostgreSQL gerenciado (sem ops)
- ✅ Auth integrada (OAuth, JWT)
- ✅ Row-level security (RLS)
- ✅ Realtime subscriptions (WebSocket)
- ✅ Backup automático
- ✅ Uptime 99.9%+ SLA

**Pricing:** Free até 500MB, $25/mês dopo (plenty para MVP)

**Configuração RLS (Row Level Security):**
```sql
-- Apenas usuário ver seus próprios projetos
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Users can view their own projects"
ON projects FOR SELECT
USING (auth.uid() = user_id);
```

---

### TimeSeries: TimescaleDB (extension do PostgreSQL)

**Por que:**
- ✅ Otimizado para dados de tempo
- ✅ Compressão automática de dados antigos
- ✅ Queries rápidas (indexes automáticos)
- ✅ Funciona como extension do Postgres (sem nova infra)

**Instalação em Supabase:**
```sql
CREATE EXTENSION timescaledb;

CREATE TABLE usage_logs_ts (
    timestamp TIMESTAMPTZ NOT NULL,
    project_id UUID NOT NULL,
    model VARCHAR NOT NULL,
    cost_usd DECIMAL,
    ...
);

SELECT create_hypertable('usage_logs_ts', 'timestamp');
CREATE INDEX ON usage_logs_ts (project_id, timestamp DESC);
```

**Queries Eficientes:**
```sql
-- Aggregação diária por modelo
SELECT 
    time_bucket('1 day', timestamp) AS day,
    model,
    SUM(cost_usd) as daily_cost
FROM usage_logs_ts
WHERE project_id = $1
    AND timestamp >= now() - interval '30 days'
GROUP BY day, model
ORDER BY day DESC;
```

---

### Cache: Upstash Redis

**Versão:** Redis 7.2+

**Por que:**
- ✅ Redis gerenciado (serverless)
- ✅ Sem setup local
- ✅ Pricing pay-as-you-go
- ✅ SSL/auth automático
- ✅ REST API (não precisa TCP)

**Uso em MVP:**
1. Sessões de usuário (caching)
2. Rate limiting (contadores)
3. Cache de agregados (queries pesadas)

**Exemplo Rate Limiting:**
```python
async def get_rate_limit_key(project_id: str, client):
    key = f"ratelimit:{project_id}"
    count = await client.incr(key)
    await client.expire(key, 3600)  # 1 hora
    if count > 1000:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
```

---

## 🔔 NOTIFICAÇÕES

### Email: Resend (não SendGrid)

**Versão:** Latest

**Por que:**
- ✅ Mais barato e simples que SendGrid
- ✅ Templates com React
- ✅ Suporte a indie hackers
- ✅ Python SDK

**Exemplo:**
```python
from resend import Resend

client = Resend(api_key=RESEND_API_KEY)

client.emails.send(
    from_="alerts@finops.app",
    to=user.email,
    subject="⚠️ Budget Alert",
    html=f"<p>Project '{project.name}' reached 80% of budget</p>"
)
```

---

### Slack: webhook + oauth

**Fluxo OAuth:**
1. User clica "Connect Slack"
2. Redireciona para Slack OAuth
3. Slack retorna webhook URL
4. Salvamos webhook em DB

**Envio:**
```python
import httpx

async def send_slack_alert(webhook_url: str, message: str):
    async with httpx.AsyncClient() as client:
        await client.post(webhook_url, json={
            "text": message,
            "blocks": [{
                "type": "section",
                "text": {"type": "mrkdwn", "text": message}
            }]
        })
```

---

### Discord: Webhook Customizado

**Fluxo Simples:**
1. User fornece webhook URL do Discord
2. Testamos conexão
3. Salvamos URL

**Envio:**
```python
async def send_discord_alert(webhook_url: str, embed: dict):
    async with httpx.AsyncClient() as client:
        await client.post(webhook_url, json={
            "embeds": [embed],
            "content": "@here Budget Alert"
        })
```

---

## 🚀 DEPLOYMENT & HOSTING

### Frontend: Vercel

**Por que:**
- ✅ Otimizado para Next.js
- ✅ Deploys automáticos do Git
- ✅ Edge functions inclusos
- ✅ CDN global
- ✅ Preview URLs
- ✅ Free tier capaz

**Setup:**
```bash
# Conectar GitHub repo
# Vercel cria workflow automático
# Push -> Build -> Deploy (5-10 min)
```

**Environment Variables:**
```
NEXT_PUBLIC_SUPABASE_URL=xxx
NEXT_PUBLIC_SUPABASE_ANON_KEY=xxx
NEXT_PUBLIC_SENTRY_DSN=xxx
```

---

### Backend: Fly.io

**Por que:**
- ✅ Python/Docker nativo
- ✅ Melhor latência que Heroku
- ✅ Autoscaling
- ✅ Preço razoável ($7/mês base)
- ✅ Redis managed (Fly Postgres)
- ✅ Migrate automática

**Dockerfile:**
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app/ app/

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Deploy:**
```bash
fly auth login
fly apps create finops-api
fly deploy

# Auto-deploys via CI/CD
```

---

## 📊 MONITORING & OBSERVABILITY

### Sentry (Errors)
```python
import sentry_sdk

sentry_sdk.init(
    dsn=SENTRY_DSN,
    environment=ENVIRONMENT,
    traces_sample_rate=0.1,
)
```

### OpenTelemetry (Tracing)
```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider

tracer = trace.get_tracer(__name__)

@app.post("/v1/ingest")
async def ingest(request: UsageLogRequest):
    with tracer.start_as_current_span("ingest_usage"):
        # Logic aqui é rastreado
        pass
```

### Uptime Monitoring
- Use Uptime.com ou Betteruptime
- Monitore `/health` endpoint
- Alerta via email se API cair

---

## 💳 PAYMENTS (v1.1)

### Stripe Billing API

**Por que não Lemonsqueezy/Gumroad:**
- Queremos estar prontos para enterprise billing
- Stripe tem melhor suporte a metered usage
- Tax compliance

**Setup:**
```python
import stripe

stripe.api_key = STRIPE_SECRET_KEY

# Criar cliente
customer = stripe.Customer.create(
    email=user.email,
    metadata={"user_id": user.id}
)

# Criar subscription
subscription = stripe.Subscription.create(
    customer=customer.id,
    items=[{"price": PRICE_ID_PRO}],
)
```

---

## 📦 SDK PYTHON (Client Library)

### Estrutura (PyPI: finops-monitor)

```python
# Instalação
pip install finops-monitor

# Uso
from finops import FinopsClient

client = FinopsClient(api_key="pk_live_xxx")
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[...]
)
# Response é idêntico à OpenAI, mas logs para FinOps

# Verificar uso
usage = client.get_project_usage(days=7)
print(usage.total_cost_usd)
```

**Implementação:**
```
sdk/
├── finops/
│   ├── __init__.py
│   ├── client.py (wrapper OpenAI)
│   ├── models/
│   ├── types.py
│   ├── http.py (HTTP client)
│   └── exceptions.py
├── setup.py
└── tests/
```

---

## 📋 CHECKLIST DE DECISÕES

- [x] Frontend: Next.js 14
- [x] Backend: FastAPI (Python 3.11)
- [x] Database: Supabase + TimescaleDB
- [x] Cache: Upstash Redis
- [x] Auth: Supabase Auth + JWT
- [x] Notifications: Resend + Slack + Discord
- [x] Hosting: Vercel + Fly.io
- [x] Monitoring: Sentry + OTel
- [x] SDK: Python + npm (depois)
- [ ] Payments: Stripe (v1.1)

---

**Próximo Documento:** 04_ARQUITETURA_DETALHADA.md
