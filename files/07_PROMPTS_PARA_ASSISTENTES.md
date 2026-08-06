# 🤖 PROMPTS PARA ASSISTENTES DE CÓDIGO

Prompts otimizados para usar com Claude, Cursor, ou ChatGPT para acelerar desenvolvimento do FinOps Monitor.

---

## FASE 1: SETUP & CORE

### Prompt 1.1: Database Schema (Supabase/PostgreSQL)

**Prompt Genérico:**

```markdown
Você é um especialista em PostgreSQL e arquitetura de dados.

Contexto:
- App: FinOps Monitor (rastreador de custo de LLMs)
- Database: Supabase (PostgreSQL 15)
- Usuários: 500-10k
- Logs: 100k-1M por mês

Crie um schema SQL otimizado com:
1. Tabelas: users, organizations, projects, api_keys, usage_logs, alerts, alert_history
2. Indexes para queries comuns (filtrar por project_id, timestamp)
3. Constraints (PK, FK, CHECK)
4. RLS policies (users veem apenas seus próprios dados)
5. Comments explicativos

Requisitos:
- Sem N+1 queries
- Suportar TimescaleDB para séries temporais
- Encriptação de sensitive data (chaves de API)
- Audit trail automática

Use este template:

```sql
CREATE TABLE users (
    -- Campos aqui
);

CREATE TABLE projects (
    -- Campos aqui
);

-- Continuar com outras tabelas
```

Incluir também:
- Migrations usando Alembic format (UP/DOWN)
- Script de teste com dados fictícios
```

**Prompt Específico do Seu Projeto (LLM-Guard):**

```markdown
Atue como um arquiteto de software sênior especialista em PostgreSQL e Supabase.
Preciso modelar o banco de dados para um SaaS de FinOps de IA chamado "LLM-Guard", que monitora consumo de tokens, custos de APIs de IA e envia alertas.

Gere o script SQL para as seguintes tabelas com RLS (Row Level Security) ativado:
1. `organizations`: id, name, created_at, owner_id.
2. `projects`: id, organization_id, name, monthly_budget_usd, created_at.
3. `api_keys`: id, project_id, key_hash, name, is_active, created_at.
4. `usage_logs`: id, project_id, provider (ex: openai, gemini, anthropic), model, input_tokens, output_tokens, estimated_cost_usd, latency_ms, status_code, timestamp.
5. `alert_rules`: id, project_id, threshold_usd, channel (discord, telegram, webhook), target_url, trigger_type (percentage_budget, anomaly), is_active.

Adicione índices para consultas rápidas em `usage_logs` filtrando por `project_id` e `timestamp`.

Requisitos:
- RLS policies implementadas
- Migração Alembic pronta
- Índices otimizados
- Comments explicativos
- Considerar TimescaleDB para séries temporais
```

---

### Prompt 1.2: FastAPI Setup & Project Structure

**Prompt Genérico:**

```markdown
Você é um especialista em FastAPI (Python), estrutura de projetos, e best practices.

Crie a estrutura de projeto FastAPI para o backend do FinOps Monitor:

Requisitos:
1. Suportar PostgreSQL (SQLAlchemy + asyncpg)
2. Autenticação via Supabase (JWT)
3. API rate limiting
4. Pydantic v2 para validação
5. OpenAPI/Swagger automático
6. Environment variables (pydantic-settings)
7. Error handling centralizado
8. Logging estruturado

Estrutura desejada:
```
backend/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py (settings)
│   ├── dependencies.py
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── projects.py
│   │   ├── usage.py
│   │   └── alerts.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── usage.py
│   ├── models/
│   │   ├── __init__.py
│   │   └── database.py (SQLAlchemy models)
│   ├── services/
│   │   ├── __init__.py
│   │   └── cost_calculator.py
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── security.py (JWT, HMAC)
│   │   └── logger.py
│   └── middleware/
│       └── error_handler.py
├── migrations/ (Alembic)
├── tests/
├── requirements.txt
├── .env.example
└── Dockerfile
```

Incluir:
- main.py com instância FastAPI configurada
- config.py com todas as settings
- Middleware para CORS
- Exception handlers globais
- Health check endpoint
- Exemplo de rota simples
- requirements.txt completo
```

**Prompt Específico: Ingest Endpoint (`/v1/ingest`)**

```markdown
Atue como um desenvolvedor Python especialista em FastAPI e sistemas assíncronos.
Crie um endpoint `/v1/ingest` em FastAPI que recebe os logs de consumo de IA emitidos por uma aplicação cliente.

Requisitos do Endpoint:
1. Receber um JSON com: `api_key`, `provider`, `model`, `input_tokens`, `output_tokens`, `latency_ms`.
2. Validar a `api_key` recebida contra o banco de dados.
3. Calcular o custo estimado (`estimated_cost_usd`) com base em um dicionário estático contendo o preço por 1.000 tokens dos principais modelos (gpt-4o, gpt-4o-mini, claude-3-5-sonnet, gemini-1.5-pro, deepseek-chat).
4. Usar FastAPI `BackgroundTasks` para salvar o log na tabela `usage_logs` do Supabase sem travar a resposta HTTP da requisição.
5. Retornar status 202 Accepted rapidamente com `{"status": "queued"}`.

Escreva o código em Python limpo, tipado com Pydantic e otimizado para baixíssima latência.

Dicas de implementação:
- Usar `httpx` para chamadas async
- Validação de API key via banco de dados
- Pydantic schema para validação de entrada
- Logging estruturado
- Error handling robusto
- Testes unitários
```

---

### Prompt 1.3: SDK Python (finops-monitor)

```markdown
Você é especialista em Python, SDKs, e PyPI packaging.

Crie um SDK Python para o FinOps Monitor que:

Requisitos:
1. Wrapper para OpenAI (chat.completions.create)
2. Wrapper para Anthropic (claude)
3. Wrapper para Google Gemini
4. Enviar telemetria async (não-bloqueante)
5. Local queue se API down (retry)
6. 0 dependências externas obrigatórias (apenas stdlib)
7. Type hints completos (mypy strict)
8. Testes com pytest
9. Publicável no PyPI
10. Documentação completa (README + examples)

Uso esperado (3 linhas):
```python
from finops import FinopsClient

client = FinopsClient(api_key="pk_live_xxx")
response = client.chat.completions.create(model="gpt-4o", messages=[...])
```

Entregáveis:
1. Arquivo finops/__init__.py (exports públicas)
2. Arquivo finops/client.py (FinopsClient class)
3. setup.py (para PyPI)
4. tests/test_client.py (testes)
5. README.md com exemplos
6. ARCHITECTURE.md explicando fluxo

Considere:
- Rate limiting local
- Retry policy
- Config via env vars (FINOPS_API_KEY, FINOPS_API_URL)
- Logging
- Graceful degradation (se FinOps API down, forward request mesmo assim)
```

---

### Prompt 1.4: Docker & Deployment

```markdown
Você é especialista em Docker, CI/CD, e deployment em Fly.io.

Crie arquivos para deployar FastAPI no Fly.io:

Entregáveis:
1. Dockerfile otimizado (multi-stage, slim Python image)
2. .dockerignore
3. fly.toml (configuração Fly.io)
4. github/workflows/deploy.yml (CI/CD automático)
5. Makefile para comum tasks (build, test, deploy)

Requisitos:
- Python 3.11 slim
- Poetry or pip freeze para reproducibilidade
- Health check endpoint configurado
- Environment variables via secrets (Fly)
- Auto-deploy em push para main
- Rollback automático se falhar
- Zero-downtime deploys

Incluir também:
- Script de setup local (./scripts/setup.sh)
- Script de run local (./scripts/run.sh)
```

---

## FASE 2: DASHBOARD FRONTEND

### Prompt 2.1: Next.js 14 Setup

```markdown
Você é especialista em Next.js 14, TypeScript, e arquitetura frontend.

Crie o scaffold inicial para o Next.js 14 (App Router) do FinOps Monitor:

Requisitos:
1. TypeScript (strict mode)
2. Tailwind CSS + Shadcn/UI
3. Supabase Auth integration
4. Dark mode (next-themes)
5. API routes como proxy
6. Environment variables seguras
7. ESLint + Prettier (automático)

Estrutura desejada:
```
app/
├── layout.tsx (root layout)
├── page.tsx (landing)
├── (auth)/
│   ├── login/
│   │   └── page.tsx
│   └── callback/
│       └── page.tsx
├── (app)/
│   ├── dashboard/
│   │   └── page.tsx
│   ├── logs/
│   │   └── page.tsx
│   ├── settings/
│   │   └── page.tsx
│   └── layout.tsx (navbar + sidebar)
├── api/
│   ├── auth/[...nextauth].ts
│   └── proxy.ts
└── components/
    ├── Navbar.tsx
    ├── Sidebar.tsx
    └── Charts/
        ├── CostTrend.tsx
        └── CostByModel.tsx
```

Incluir:
1. next.config.js configurado
2. tsconfig.json (strict)
3. tailwind.config.js
4. .env.local.example
5. Componente de Auth Context
6. Hook useAuth() customizado
7. Protected route middleware
8. API proxy example (/api/proxy)
9. Exemplo de página com gráfico (Tremor)
```

---

### Prompt 2.2: Dashboard Overview Page - UsageOverviewCard

**Prompt Específico do Seu Projeto (LLM-Guard):**

```markdown
Atue como um desenvolvedor Frontend Sênior especializado em React, Next.js (App Router) e Tailwind CSS.

Crie um componente React de dashboard chamado `UsageOverviewCard` que exibe métricas financeiras de consumo de LLM.

O componente deve conter:
1. Três cards superiores de resumo (Total Gasto no Mês em US$, Total de Tokens Processados e Média de Latência das APIs).
2. Um gráfico de área (AreaChart usando Recharts) mostrando a evolução do custo diário nos últimos 30 dias.
3. Um gráfico de rosca (PieChart) mostrando a distribuição do custo por Provedor (OpenAI, Anthropic, Google Gemini).
4. Design moderno estilo Vercel/Linear (dark mode por padrão, bordas suaves, tipografia limpa).

Requisitos técnicos:
- TypeScript strict mode
- Tailwind CSS para styling
- Recharts para gráficos
- Shadcn/UI components onde aplicável
- Responsive (mobile + desktop)
- Loading states + error boundaries
- Performance otimizada (memoization, lazy loading)

Props esperadas:
```typescript
interface UsageOverviewCardProps {
  totalSpentUsd: number;
  monthlyBudget: number;
  totalTokens: number;
  avgLatency: number;
  dailyCosts: Array<{date: string; cost: number}>;
  costByProvider: Array<{name: string; value: number}>;
  loading?: boolean;
  error?: string;
}
```

Entrega esperada:
- Componente funcional
- Testes (jest)
- Storybook stories (opcional)
```

**Prompt Genérico - Dashboard Overview Page:**

```markdown
Você é especialista em React, Tremor charts, e design UI/UX.

Crie a página de Overview do FinOps dashboard:

Requisitos:
1. KPI cards (4 cards: Custo, Budget, %, Trend)
2. Gráfico de linha (Custo diário últimos 7 dias)
3. Gráfico de barra (Custo por modelo)
4. Gráfico de donut (Custo por provedor)
5. Loading states
6. Error boundaries
7. Refresh button
8. Filtro por data range
9. Responsivo (mobile + desktop)
10. Dark mode support

Stack:
- React Hook Form para filters
- TanStack Query para data fetching
- Tremor para charts
- Shadcn/UI para components
- Tailwind para styling

Dados esperados (do backend):
```json
{
  "total_cost": 287.50,
  "budget_monthly": 500,
  "usage_percent": 57.5,
  "trend_7days": 45.20,
  "daily_costs": [
    {"day": "2026-08-01", "cost": 40.50},
    ...
  ],
  "costs_by_model": [
    {"model": "gpt-4o", "cost": 120.50},
    ...
  ],
  "costs_by_provider": [
    {"provider": "openai", "cost": 275.00},
    ...
  ]
}
```

Incluir:
1. Componente Overview.tsx com estado
2. Componentes de KPI Card
3. Componentes de charts (separados)
4. Hook customizado useProjectUsage()
5. Error handling visual
6. Skeleton loading states
7. Testes (jest + react-testing-library)
```

---

### Prompt 2.3: Logs Table Component

```markdown
Você é especialista em tabelas de dados, filtros, e React.

Crie um componente de tabela interativa para logs de uso:

Requisitos:
1. TanStack Table v8 (headless, poderoso)
2. Colunas: Timestamp, Model, Provider, In, Out, Cost, Status
3. Paginação (100 por página)
4. Sorting (clicável em colunas)
5. Filtros:
   - Por modelo (select)
   - Por status (success/error)
   - Por date range (date picker)
   - Search por request_id
6. Hover details
7. Copy to clipboard (custo)
8. Loading state
9. Empty state
10. Responsivo

Dados do backend:
```json
{
  "logs": [
    {
      "id": "uuid",
      "timestamp": "2026-08-05T14:30:00Z",
      "model": "gpt-4o",
      "provider": "openai",
      "tokens_input": 150,
      "tokens_output": 45,
      "status": "success",
      "cost_usd": 0.00287
    },
    ...
  ],
  "total": 1250,
  "page": 1,
  "per_page": 100
}
```

Incluir:
1. Componente LogsTable.tsx
2. Tipos TypeScript para logs
3. Componente de filtros (separado)
4. Hook useLogsQuery()
5. Formato de cost (2 decimais)
6. Badge de status (success=green, error=red)
7. Tests
```

---

## FASE 3: ALERTAS

### Prompt 3.1: Alert Dispatcher (Backend)

```markdown
Crie uma classe em Python chamada `AlertDispatcher` responsável por enviar notificações assíncronas quando um projeto atinge limites de orçamento de IA.

Funcionalidades necessárias:
1. Método `send_discord_alert(webhook_url: str, project_name: str, current_spend: float, budget: float)` utilizando a API de Webhooks do Discord em formato Embed bonito (com cores indicando perigo/alerta).
2. Método `send_telegram_alert(bot_token: str, chat_id: str, project_name: str, current_spend: float, budget: float)` enviando uma mensagem formatada em Markdown.
3. Método genérico `dispatch_alert(rule, project_data)` que decide qual serviço chamar baseado no canal da regra.

Utilize a biblioteca `httpx` para chamadas HTTP assíncronas.

Requisitos:
- Classe assíncrona
- Error handling (falha em Discord não impede Telegram)
- Logging estruturado
- Type hints completos
- Testes unitários
- Retry automático para falhas transientes

Estrutura esperada:
```python
class AlertDispatcher:
    async def send_discord_alert(...): pass
    async def send_telegram_alert(...): pass
    async def dispatch_alert(...): pass
```
```

### Prompt 3.2: Alert Management Component (Frontend)

```markdown
Você é especialista em React, forms, e lógica de alertas.

Crie a página/componente de gerenciamento de alertas:

Requisitos:
1. Listar alertas existentes (tabela)
2. Criar novo alerta (modal + form)
3. Editar alerta (in-line ou modal)
4. Deletar alerta (com confirmação)
5. Testar conexão (para Slack/Discord)

Form de criar alerta:
- Nome (text input)
- Tipo (select: budget_limit, anomaly)
- Threshold (number input com % suffix)
- Canal (select: email, slack, discord, webhook)
- Configuração do canal (dinâmica baseada no tipo)

Se Slack:
- Mostrar "Connect Slack" button
- OAuth flow
- Select channel

Se Discord:
- Input de webhook URL
- Testar conexão button

Se Webhook customizado:
- Input de URL
- Método (POST/PUT)
- Headers customizados (JSONB editor)

Entregáveis:
1. AlertsPage.tsx
2. AlertsTable.tsx
3. CreateAlertModal.tsx
4. Componentes de configuração por canal
5. Hook useAlerts() (CRUD)
6. Hook useSlackAuth() (OAuth)
7. Tests

API esperada:
```
GET /v1/alerts
POST /v1/alerts
PATCH /v1/alerts/{id}
DELETE /v1/alerts/{id}
POST /v1/alerts/{id}/test (testar)
GET /v1/integrations/slack/authorize (OAuth start)
```
```

---

## FASE 4: SEGURANÇA & TESTING

### Prompt 4.1: Security Testing Suite

```markdown
Você é especialista em segurança, testes, e Python.

Crie uma suite de testes de segurança para o backend:

Testes necessários:
1. JWT validation (token inválido, expirado)
2. API key validation (key inválido, revogado)
3. HMAC signature verification
4. Rate limiting (exceder 1000/hora)
5. SQL injection (impossível com ORM, mas testar)
6. CORS (origin inválido)
7. XSS protection
8. CSRF (se houver forms)
9. Data access control (usuário B não vê dados do usuário A)
10. Encryption (keys não vazam em logs)

Usar:
- pytest + pytest-asyncio
- httpx (async client)
- faker (dados fictícios)

Estrutura:
```
tests/
├── test_security.py
│   ├── test_jwt_validation
│   ├── test_api_key_validation
│   ├── test_hmac_signature
│   ├── test_rate_limiting
│   ├── test_sql_injection
│   ├── test_cors
│   └── test_data_access_control
├── test_endpoints.py
│   ├── test_auth
│   ├── test_projects
│   ├── test_usage
│   └── test_alerts
└── conftest.py (fixtures)
```

Incluir:
1. Fixtures para usuários/projects/keys
2. Mocking do Supabase Auth
3. Helpers para assinar requests
4. Coverage report (target: 70%+)
```

---

### Prompt 4.2: End-to-End Testing

```markdown
Você é especialista em testes E2E com Playwright.

Crie testes E2E críticos para o fluxo do FinOps:

Fluxos a testar:
1. Signup (GitHub OAuth) → Create project → See empty dashboard
2. Generate API key → Copy to clipboard
3. Send log via SDK → See in logs table → See cost in overview
4. Create alert → Get email → Verify format
5. Trigger alert (via fake log) → See in Slack
6. Update project budget → See in KPI card
7. Delete API key → Key stop working

Stack:
- Playwright (Chromium)
- Page Object Model (abstração)
- Screenshots on failure
- Video recording (optional)

Estrutura:
```
e2e/
├── pages/
│   ├── LoginPage.ts
│   ├── DashboardPage.ts
│   ├── SettingsPage.ts
│   └── AlertsPage.ts
├── tests/
│   ├── auth.spec.ts
│   ├── flow.spec.ts
│   └── alerts.spec.ts
└── fixtures.ts (setup)
```

Rodar em CI/CD:
- Após cada push
- Headless mode
- Timeout de 5 min
- Report com screenshots
```

---

## FASES 1-4: Prompts Integrados

### Prompt Meta: "Implemente [Feature] Completo"

```markdown
Você é um senior fullstack developer de SaaS.

Implemente [FEATURE] do FinOps Monitor completamente:

Requisitos:
1. Backend (FastAPI):
   - Endpoints (OpenAPI spec included)
   - Database models (SQLAlchemy)
   - Services layer (lógica)
   - Tests (unit + integration)
   - Documentação (docstrings)

2. Frontend (Next.js):
   - Pages/components (React)
   - Styling (Tailwind + Shadcn/UI)
   - Data fetching (TanStack Query)
   - Tests (jest)
   - Accessibility (a11y)

3. Security:
   - Input validation
   - Error handling (não vaza info)
   - Logging (sensitivo encriptado)
   - Rate limiting

4. Documentation:
   - Code comments (inline)
   - README (como usar)
   - API schema (OpenAPI)

Tipo de feature: [projects CRUD | alerts management | data export]

Entrega esperada:
- Código production-ready
- Testes (70%+ coverage)
- Documentação
- Exemplos de uso

Use as melhores práticas:
- Clean code (DRY, KISS, YAGNI)
- Type safety (Python types, TypeScript)
- Error handling robusto
- Performance (caching, queries otimizadas)
- Segurança (encryption, validação)
```

---

## PROMPTS DE TROUBLESHOOTING

### Quando ficar stuck:

**Prompt: "Debugar erro [ERROR_MESSAGE]"**
```markdown
Estou recebendo esse erro:

[Cole o error message completo]

Contexto:
- Stack: [FastAPI / Next.js / Database]
- O que tentei:
  1. [Tentativa 1]
  2. [Tentativa 2]
- Dados/código relevantes:

```python
# Código que causa erro
```

Por favor, ajude a:
1. Entender causa raiz
2. Listar 3 soluções possíveis
3. Implementar a melhor
4. Adicionar teste para evitar repetir
```

**Prompt: "Otimizar performance [COMPONENT/QUERY]"**
```markdown
[COMPONENTE] está lento. Preciso otimizar.

Contexto:
- Dados sendo processados: [N items]
- Latência atual: [Xms]
- Target: [Yms]

Análise:
- Perfil com [Lighthouse / Python profiler]
- Bottleneck identificado: [Query N+1 / render re-renders / etc]

Solução esperada:
1. Explique o problema em profundidade
2. Sugira 3 abordagens (com trade-offs)
3. Código otimizado
4. Benchmark antes/depois
```

---

## DICAS DE USO

### 1. Especificidade
- ✅ "Crie um endpoint POST /v1/alerts com validação de Slack URL"
- ❌ "Crie um endpoint"

### 2. Contexto
- ✅ "Estamos usando FastAPI + Supabase, a tabela é..."
- ❌ "Como fazer autenticação?"

### 3. Formato esperado
- ✅ "Quero receber: código Python pronto, testes, comentários"
- ❌ "Escreva código"

### 4. Constraints
- ✅ "Sem dependências externas extra, apenas stdlib + list [packages]"
- ❌ "Implemente"

### 5. Exemplos
- ✅ Incluir input/output esperado
- ❌ Deixar vago

---

## CHECKLIST: PROMPTS BEM ESTRUTURADOS

- [ ] Contexto claro (o que é o projeto, tech stack)
- [ ] Requisitos específicos (o que precisa fazer)
- [ ] Formato esperado (código, testes, docs)
- [ ] Constraints (sem libs extra, performance targets, etc)
- [ ] Exemplos (input/output)
- [ ] Referência a docs/specs (links, estrutura de dados)

---

**Próximo Passo:** Copie um prompt, customize com seus detalhes específicos, e paste em Claude/Cursor/ChatGPT.

Boa sorte! 🚀
