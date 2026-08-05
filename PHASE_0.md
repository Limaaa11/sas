# 🚀 FASE 0: Validação & Planejamento

**Timeline:** Semanas 1-2 (condensado em 3-4 dias)  
**Objetivo:** Validar PMF, recrutar early adopters, preparar para Fase 1

---

## CHECKLIST - SEMANA 1

### Dia 1-2: Market Research

- [ ] Analisar concorrentes (Helicone, LiteLLM, Anthropic monitoring)
- [ ] 5+ posts sobre "LLM cost management" (HackerNews, Reddit)
- [ ] Entrevistar 3-5 devs que usam LLMs
  - "Como você rastreia custos?"
  - "O que causou surpresa?"
  - "Pagaria por solução?"

**Documento:** `docs/market_research.md`

### Dia 3: Landing Page & Brand

- [ ] Landing page HTML estática ✅ (criado: `landing/index.html`)
- [ ] Proposta de valor clara ✅ (3 linhas de código)
- [ ] Email: hello@llm-guard.dev
- [ ] Discord servidor privado (convite manual)

### Dia 4: Setup Inicial

- [ ] GitHub repo ✅ (em `/home/user/sas`)
- [ ] README.md ✅ 
- [ ] .gitignore
- [ ] GitHub Issues template
- [ ] GitHub Projects board (MVP)

### Dia 5: Recrutar Early Adopters

- [ ] Postar no Indie Hackers (descricao + link landing)
- [ ] Postar no r/llm, r/entrepreneur
- [ ] Email para 20 devs conhecidos
- [ ] Collect responses em Typeform/Google Forms
- [ ] **Target:** 10-15 interessados até fim da semana

**Template Email:**
```
Subject: Testing LLM-Guard (free cost monitor)

Hi [Name],

I'm building a lightweight cost monitor for LLM apps. 
You add 3 lines of code and see costs in real-time.

Early testers get lifetime discount (first 50 users).

Interested? → [Link]
```

---

## CHECKLIST - SEMANA 2

### Dia 1-2: API Design (Design-First)

- [ ] Criar `docs/API_DESIGN.md` com:
  - POST /v1/ingest schema
  - GET /v1/projects endpoints
  - Erro handling
  
### Dia 3: Database Schema Review

- [ ] Finalizar schema SQL (ver `docs/DATABASE_SCHEMA.md`)
- [ ] Validar com early adopters: "Faz sentido?"
- [ ] Lista de tabelas (users, projects, api_keys, usage_logs, alerts)

### Dia 4-5: SDK Design

- [ ] Escrever pseudocódigo do SDK Python
- [ ] Compartilhar com 3 early adopters
- [ ] Feedback: "Isso funciona? Falta algo?"

**Exemplo SDK:**
```python
from finops import FinopsClient

client = FinopsClient(api_key="pk_live_xxx")
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hi"}]
)
# Custo registrado automaticamente
```

---

## ENTREGÁVEIS FASE 0

### Must-Have ✅
- [x] README.md com proposta clara
- [x] Landing page estática (HTML)
- [x] GitHub repo setup
- [ ] 10+ early adopters confirmados
- [ ] Discord privado setup
- [ ] API design doc finalizado
- [ ] Database schema finalizado
- [ ] Commit inicial no repo

### Should-Have
- [ ] Market research doc
- [ ] SDK pseudocódigo doc
- [ ] Typeform para feedback
- [ ] Twitter/IndieHackers posts

### Nice-to-Have
- [ ] Pitch deck (Slides)
- [ ] Video pitch (Loom)
- [ ] Pricing page mock

---

## MÉTRICAS DE SUCESSO

**Fase 0 OK se:**
- ✅ 10+ early adopters confirmados
- ✅ Feedback positivo (> 80% "interessado")
- ✅ 0 pessoas disseram "não preciso disso"
- ✅ Documentação clara (schema, API, SDK)
- ✅ Ready to code (Fase 1 não deve ter perguntas sobre escopo)

**Se menos de 5 interessados:** Pivot na proposta de valor

---

## PRÓXIMO PASSO

Após Fase 0:
1. Review feedback com early adopters
2. Ajustar roadmap se necessário
3. Start Fase 1 (Semana 3): Core Infrastructure

---

**Status:** 🔄 In Progress  
**Last Updated:** August 5, 2026
