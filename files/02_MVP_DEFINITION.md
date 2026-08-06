# 📦 MVP DEFINITION - FinOps Monitor

**Objetivo:** Definir EXATAMENTE o mínimo que precisa estar pronto no Launch (Semana 6-8)

---

## VERSÃO 1.0 (MVP) - O QUE ENTRA

### 1. ✅ INGESTÃO DE DADOS

#### 1.1 SDK Python
```
Packages:
- finops-monitor (PyPI)

Uso (3 linhas):
from finops import FinopsClient
client = FinopsClient(api_key="pk_live_xxx")
response = client.completion(model="gpt-4o", messages=[...])

Features:
✅ Suporta OpenAI (chat, completion)
✅ Suporta Anthropic Claude
✅ Suporta Google Gemini
✅ Non-blocking (async internally)
✅ Retry automático
✅ Fallback se FinOps down
✅ 50ms latência máxima

Não suporta (v2):
❌ Custom LLMs locais
❌ Versionamento de requests
❌ Batch operations
```

#### 1.2 API de Webhook
```
POST /v1/ingest
Content-Type: application/json

Headers:
  Authorization: Bearer <api_key>
  X-Signature: <HMAC-SHA256>

Body:
{
  "project_id": "proj_xxx",
  "timestamp": "2026-08-05T14:30:00Z",
  "model": "gpt-4o",
  "provider": "openai",
  "tokens_input": 150,
  "tokens_output": 45,
  "status": "success" | "error",
  "error_code": "rate_limit" (optional),
  "request_id": "req_xxx"
}

Response:
{
  "received": true,
  "cost_usd": 0.00287,
  "timestamp_processed": "2026-08-05T14:30:00.123Z"
}
```

#### 1.3 Tabelas do Banco
```sql
-- Usuários e Autenticação
CREATE TABLE users (
  id UUID PRIMARY KEY,
  email VARCHAR UNIQUE NOT NULL,
  github_id VARCHAR,
  created_at TIMESTAMP,
  email_verified BOOLEAN DEFAULT false
);

-- Organizações
CREATE TABLE organizations (
  id UUID PRIMARY KEY,
  user_id UUID REFERENCES users,
  name VARCHAR NOT NULL,
  created_at TIMESTAMP
);

-- Projetos
CREATE TABLE projects (
  id UUID PRIMARY KEY,
  org_id UUID REFERENCES organizations,
  name VARCHAR NOT NULL,
  budget_monthly_usd DECIMAL,
  created_at TIMESTAMP
);

-- Chaves de API
CREATE TABLE api_keys (
  id UUID PRIMARY KEY,
  project_id UUID REFERENCES projects,
  key_hash VARCHAR UNIQUE,
  name VARCHAR,
  created_at TIMESTAMP,
  last_used TIMESTAMP
);

-- Logs de Uso (core)
CREATE TABLE usage_logs (
  id UUID PRIMARY KEY,
  project_id UUID REFERENCES projects,
  model VARCHAR,
  provider VARCHAR,
  tokens_input INTEGER,
  tokens_output INTEGER,
  cost_usd DECIMAL,
  timestamp TIMESTAMP,
  status VARCHAR,
  error_code VARCHAR
);

-- Alertas
CREATE TABLE alerts (
  id UUID PRIMARY KEY,
  project_id UUID REFERENCES projects,
  name VARCHAR,
  type VARCHAR (budget_limit | anomaly),
  threshold DECIMAL,
  channel VARCHAR (email | slack | discord | webhook),
  config JSONB,
  created_at TIMESTAMP
);

-- Histórico de Alertas Disparados
CREATE TABLE alert_history (
  id UUID PRIMARY KEY,
  alert_id UUID REFERENCES alerts,
  triggered_at TIMESTAMP,
  value DECIMAL,
  message TEXT
);
```

---

### 2. ✅ DASHBOARD WEB (MVP)

#### 2.1 Autenticação
- ✅ Login via GitHub OAuth (com Supabase Auth)
- ✅ Logout
- ✅ Perfil do usuário (mostrar chave API)
- ✅ Criar novo projeto
- ✅ Selecionar projeto ativo

#### 2.2 Tela Principal / Overview
```
Layout:
┌─────────────────────────────────────┐
│  FinOps Monitor                      │
│  Projeto: My AI App              [▼] │
├─────────────────────────────────────┤
│                                      │
│  KPI Cards (4 cards):                │
│  ┌──────────┬──────────┬────────┐   │
│  │ Custo    │ Orçamento│% Used  │   │
│  │ $287.50  │ $500     │ 57.5%  │   │
│  │ (este mês)          │███████ │   │
│  └──────────┴──────────┴────────┘   │
│                                      │
│  Custo Diário (últimos 7 dias):      │
│  $100 ┤     ╱╲                       │
│   $80 ┤   ╱  ╲     ╱╲               │
│   $60 ┤ ╱      ╲   ╱  ╲            │
│   $40 ┤╱        ╲╱    ╲╱          │
│   $20 ┤                              │
│    $0 ├────────────────────────────  │
│       Mon Tue Wed Thu Fri Sat Sun    │
│                                      │
│  Custo por Modelo (hoje):            │
│  GPT-4o      ████░ $120.50          │
│  Claude 3    ███░░ $95.20           │
│  Gemini      ██░░░ $45.30           │
│                                      │
│  Custo por Provedor (este mês):     │
│  OpenAI      ███████░ 55%           │
│  Anthropic   ███░░░░░ 35%           │
│  Google      ██░░░░░░ 10%           │
│                                      │
└─────────────────────────────────────┘
```

**Componentes:**
- [ ] Card de Orçamento (total / usado / % / aviso se > 80%)
- [ ] Gráfico de linha: Custo diário (últimos 7 dias)
- [ ] Gráfico de barra: Custo por modelo
- [ ] Gráfico de pizza: Custo por provedor
- [ ] Card de "Next Billing Date"
- [ ] Card de "Projections" (trending)

#### 2.3 Tela de Logs
```
Tabela Interativa:
┌────────────┬────────────┬───────┬───────┬────────┬────────┐
│ Timestamp  │ Model      │ Prov  │ In    │ Out    │ Cost   │
├────────────┼────────────┼───────┼───────┼────────┼────────┤
│ 14:30:00   │ gpt-4o     │ OpenAI│ 150   │ 45     │ $0.0029│
│ 14:29:45   │ claude-3   │ Anth  │ 200   │ 120    │ $0.0041│
│ 14:29:30   │ gemini-pro │ Google│ 100   │ 50     │ $0.0015│
└────────────┴────────────┴───────┴───────┴────────┴────────┘

Features:
✅ Paginação (100 logs por página)
✅ Filtro por modelo
✅ Filtro por status (success/error)
✅ Search por request_id
✅ Ordenação por timestamp/custo
❌ Export CSV (v1.1)
```

#### 2.4 Tela de Configurações
```
Seções:
1. Projeto
   - Nome do projeto
   - Budget mensal (input text)
   - Moeda (USD padrão)

2. Chaves de API
   - Listar chaves existentes
   - Criar nova chave (botão)
   - Revogar chave (ação)
   - Mostrar última data de uso

3. Alertas
   - Criar novo alerta (botão)
   - Listar alertas existentes
   - Editar/deletar alerta
```

#### 2.5 Tela de Criar/Editar Alerta
```
Formulário:
Nome do Alerta: [_____________________]
Tipo:           [Budget Limit v]
Threshold:      [___] % do orçamento
Canal:          [Email v]
            ou  [Slack v]
            ou  [Discord v]
            ou  [Webhook v]

[Configurar Slack]  [Cancelar]  [Salvar]

Se Slack selecionado:
- Mostrar "Clique aqui para autenticar Slack"
- OAuth flow
- Selecionar channel

Se Discord selecionado:
- Input de Discord Webhook URL
- Testar conexão (botão)

Se Webhook customizado:
- Input de URL
- Método (POST, PUT)
- Headers customizados (JSONB)
```

---

### 3. ✅ MOTOR DE ALERTAS

#### 3.1 Alertas de Orçamento
```
Lógica:
Se (custo_mensal_acumulado >= orçamento * 0.80):
  - Enviar 1ª alerta (80%)
  
Se (custo_mensal_acumulado >= orçamento):
  - Enviar 2ª alerta (100%, crítico)
  
Se (custo_mensal_acumulado >= orçamento * 1.20):
  - Bloquear requisições (opcional, hardstop)
  - Notificar usuário urgentemente

Debouncing:
- Máximo 1 alerta por hora por tipo
- Evitar spam
```

#### 3.2 Alertas por Modelo
```
Future (v1.1):
Tipo: Limites por modelo
Ex: "GPT-4 nunca usar > $50/dia"

Não incluir em MVP
```

#### 3.3 Sistema de Notificações
```
Canais suportados em MVP:

1. Email
   - Usar SendGrid ou Resend
   - Template HTML simples
   - Incluir link para dashboard
   
2. Slack
   - Integração OAuth
   - Mensagem formatada
   - Link para dashboard
   
3. Discord
   - Webhook URL customizado
   - Mensagem embeda
   - Ping opcional
   
4. Webhook Customizado
   - POST para URL do usuário
   - Body JSON com dados do alerta
   - Retry automático 3x

Template Padrão:
"⚠️ Alerta FinOps: Projeto 'My AI App' atingiu $400/$500 (80%) do orçamento mensal.
Ver detalhes: https://finops.app/projects/proj_xxx"
```

---

### 4. ✅ INFRAESTRUTURA & DEPLOYMENT

#### 4.1 Backend FastAPI
```
Endpoints em MVP:

POST /v1/auth/github
  - Callback do GitHub OAuth

GET /v1/me
  - Dados do usuário autenticado

POST /v1/projects
  - Criar novo projeto
  
GET /v1/projects
  - Listar projetos do usuário
  
PATCH /v1/projects/{project_id}
  - Atualizar nome/budget
  
POST /v1/projects/{project_id}/keys
  - Gerar nova chave API
  
GET /v1/projects/{project_id}/usage
  - Agregados de uso (query params: from, to)
  
POST /v1/ingest
  - Receber logs de uso (público, requer assinatura)
  
POST /v1/alerts
  - Criar alerta
  
GET /v1/alerts
  - Listar alertas
  
PATCH /v1/alerts/{alert_id}
  - Editar alerta
  
DELETE /v1/alerts/{alert_id}
  - Deletar alerta
```

#### 4.2 Hospedagem
- Frontend: Vercel (Next.js)
- Backend: Fly.io (FastAPI + Gunicorn)
- Database: Supabase (managed PostgreSQL)
- Cache: Upstash Redis
- Analytics DB: TimescaleDB (self-hosted em Fly ou Supabase extension)

---

## VERSÃO 1.0 (MVP) - O QUE NÃO ENTRA

### ❌ Detecção de Anomalias
- Razão: Algoritmo complexo requer histórico de dados (2-4 semanas)
- Timeline: v1.1 (Semana 10-12)
- Impacto: Não é bloqueador para MVP

### ❌ Support para Mais Provedores LLM
- Não incluir em MVP:
  - LLaMA 2 (via Replicate, Together AI, etc)
  - Custom fine-tuned models
  - Local LLMs
- Justificativa: 90% dos usuários usa OpenAI + Anthropic
- Timeline: v1.1+

### ❌ Telegram Bot
- Razão: Baixa prioridade, Discord/Slack cobrem 95% dos casos
- Timeline: v1.2

### ❌ Billing Automático (Stripe)
- MVP: Billing manual
- Usuários pagam via link Stripe, billing checado via API
- Razão: Acelera go-to-market, menos tokens gastos
- Timeline: v1.1 (2 semanas depois do launch)

### ❌ Conformidade Completa (SOC 2, GDPR)
- MVP: Implementar mínimo seguro (encryption, audit logs)
- Razão: Certificações levam 4-6 meses, não é crítico para tração inicial
- Timeline: v1.2 (quando receberíamos primeiros enterprise leads)

### ❌ Mobile App
- Foco 100% em web
- Razão: Validação via browser primeiro

### ❌ Machine Learning Avançado
- Sem modelos custom de detecção de anomalias
- Sem clustering automático de padrões
- Timeline: v2.0+

### ❌ Multi-tenant avançado
- MVP: Uma organização por usuário (simples)
- Timeline: v1.2 (quando receberíamos pedir por times/workspaces)

### ❌ Exportação de Dados
- Sem CSV export
- Sem API de data export
- Timeline: v1.1

### ❌ Integração com Plataformas de LLM
- Não integrar com LangChain, LiteLLM, etc (agora)
- Razão: Nosso SDK é suficiente
- Timeline: v1.2+ (partnerships)

---

## 🎯 CRITÉRIOS DE SUCESSO DO MVP

### Antes de Lançar

- [ ] **Segurança:** Não há vazamento de chaves de API em logs/analytics
- [ ] **Performance:** P95 do proxy é < 50ms de overhead
- [ ] **Reliability:** Uptime > 99.5% em staging por 7 dias
- [ ] **UX:** Onboarding completo (signup → first log) em < 2 minutos
- [ ] **Documentação:** README + 5 exemplos funcionais (Python, Node, etc)
- [ ] **Testing:** 70%+ coverage no backend, smoke tests no frontend

### Após Lançar

- [ ] **Tração:** 100 usuários na semana 1 pós-launch
- [ ] **Retenção:** < 5% churn/mês
- [ ] **Engagement:** 50%+ daily active users na primeira semana
- [ ] **Feedback:** NPS > 40 (via survey simples)
- [ ] **Bugs:** < 2 bugs críticos em primeira semana

---

## 📋 CHECKLIST PRÉ-LAUNCH

### Semana 6 (Soft Launch)
- [ ] Convidar 10 early adopters (amigos, comunidade)
- [ ] Testar cada fluxo (signup → alerta disparo)
- [ ] Testar alertas em todos os canais
- [ ] Testar SDK em Python, Node.js

### Semana 7 (Beta Público)
- [ ] Lançar link privado para beta testers
- [ ] Monitorar erros de servidor
- [ ] Coletar feedback via Typeform/Discord

### Semana 8 (Launch)
- [ ] Publicar no Product Hunt
- [ ] Anunciar em r/entrepreneur, Dev.to, Indie Hackers
- [ ] Email para early waitlist
- [ ] Post no Twitter/LinkedIn

---

## 📊 ESCOPO ESTIMADO (Engineer-Hours)

| Componente | Horas | Semanas |
|-----------|-------|---------|
| Database + Auth | 20h | 1 |
| SDK Python | 25h | 1.5 |
| API FastAPI | 40h | 2 |
| Dashboard Frontend | 50h | 2.5 |
| Motor de Alertas | 30h | 1.5 |
| Testes + QA | 30h | 1.5 |
| Deploy + DevOps | 15h | 1 |
| **TOTAL** | **210h** | **11 semanas** |

---

**Próximo Documento:** 03_TECH_STACK.md
