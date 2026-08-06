# 🎯 PROMPTS ESPECÍFICOS DO SEU PROJETO: LLM-Guard

Você forneceu 4 prompts específicos do seu projeto que foram integrados ao arquivo `07_PROMPTS_PARA_ASSISTENTES.md`. Aqui está um índice rápido para referência.

---

## 📌 PROMPT 1: Database Schema (Fase 1.1)

**Localização:** 07_PROMPTS_PARA_ASSISTENTES.md → "Prompt 1.1: Database Schema"

**O que faz:**
Gera o schema SQL completo para LLM-Guard com todas as tabelas, RLS policies e índices otimizados.

**Tabelas criadas:**
- `organizations` - Entidades clientes
- `projects` - Projetos dentro de organizações
- `api_keys` - Chaves para autenticação
- `usage_logs` - Logs de consumo de IA
- `alert_rules` - Regras de alertas (Discord, Telegram, Webhook)

**Como usar:**
```markdown
Copie o "Prompt Específico do Seu Projeto (LLM-Guard)" de 07_PROMPTS_PARA_ASSISTENTES.md

Cole em: Claude, Cursor, ou ChatGPT

Resultado: Script SQL pronto para rodar no Supabase
```

**Esperado:**
- Schema SQL com RLS
- Índices otimizados
- Migration Alembic
- Comments explicativos

---

## 📌 PROMPT 2: Ingest Endpoint `/v1/ingest` (Fase 1.2)

**Localização:** 07_PROMPTS_PARA_ASSISTENTES.md → "Prompt 1.2: FastAPI Setup & Project Structure" → "Prompt Específico: Ingest Endpoint"

**O que faz:**
Cria o endpoint FastAPI que recebe logs de consumo de IA, valida API keys, calcula custos e persiste no banco sem bloquear.

**Funcionalidades:**
1. Validação de `api_key` contra banco de dados
2. Cálculo automático de custo baseado na tabela de preços:
   - GPT-4o: $0.003 / $0.006 por 1k tokens
   - Claude 3.5 Sonnet: $0.003 / $0.015
   - Gemini 1.5 Pro: $0.0035 / $0.014
   - DeepSeek Chat: $0.00014 / $0.00028
3. Background task assíncrona (não bloqueia resposta)
4. Retorna 202 Accepted com `{"status": "queued"}`

**Como usar:**
```bash
Copie o "Prompt Específico: Ingest Endpoint" de 07_PROMPTS_PARA_ASSISTENTES.md

Cole em: Claude ou Cursor

Adicione contexto: "Meu projeto está em /home/projeto/backend"

Resultado: Código Python pronto para integrar
```

**Esperado:**
- Classe `UsageLogIngestor`
- Pydantic schemas
- Background task handler
- Logging estruturado
- Testes unitários

**Integração:**
```python
# No seu main.py
from app.routers.ingest import router as ingest_router
app.include_router(ingest_router, prefix="/api")

# Usar
POST /api/v1/ingest
Content-Type: application/json

{
  "api_key": "sk_live_xxx",
  "provider": "openai",
  "model": "gpt-4o",
  "input_tokens": 150,
  "output_tokens": 45,
  "latency_ms": 280
}

# Resposta imediata
HTTP 202 Accepted
{"status": "queued"}
```

---

## 📌 PROMPT 3: AlertDispatcher (Fase 3.1)

**Localização:** 07_PROMPTS_PARA_ASSISTENTES.md → "Prompt 3.1: Alert Dispatcher (Backend)"

**O que faz:**
Cria classe Python assíncrona que envia notificações para Discord, Telegram e Webhooks customizados quando projetos atingem limites de orçamento.

**Métodos:**
1. `send_discord_alert()` - Webhook Discord com Embed formatado (cores vermelhas para alerta)
2. `send_telegram_alert()` - Mensagem Telegram em Markdown
3. `dispatch_alert()` - Método genérico que roteia para o canal correto

**Como usar:**
```bash
Copie o "Prompt Específico: AlertDispatcher (Backend)"

Cole em: Claude, Cursor ou ChatGPT

Resultado: Classe AlertDispatcher pronta para usar
```

**Esperado:**
- Classe assíncrona com tipo hints
- Error handling robusto (falha em um canal não impede outros)
- Retry automático para falhas transientes
- Logging estruturado
- Testes unitários

**Integração:**
```python
from app.services.alerts import AlertDispatcher

dispatcher = AlertDispatcher()

# Enviar alerta
await dispatcher.dispatch_alert(
    rule={
        "channel": "discord",
        "target_url": "https://discord.com/api/webhooks/xxx"
    },
    project_data={
        "name": "My AI App",
        "current_spend": 450.50,
        "budget": 500.00
    }
)
```

---

## 📌 PROMPT 4: UsageOverviewCard (Fase 2.2)

**Localização:** 07_PROMPTS_PARA_ASSISTENTES.md → "Prompt 2.2: Dashboard Overview Page" → "Prompt Específico do Seu Projeto"

**O que faz:**
Cria componente React que exibe dashboard completo com KPIs, gráficos de custo diário e distribuição por provedor.

**Componentes:**
1. **3 Cards de Resumo:**
   - Total Gasto no Mês (USD)
   - Total de Tokens Processados
   - Média de Latência das APIs

2. **AreaChart (Recharts):**
   - Custo diário dos últimos 30 dias
   - Animações suaves
   - Tooltip interativo

3. **PieChart:**
   - Distribuição por provedor (OpenAI, Anthropic, Google)
   - Cores customizadas
   - Labels com percentuais

4. **Design:**
   - Dark mode por padrão (estilo Vercel/Linear)
   - Bordas suaves (rounded corners)
   - Tipografia limpa (Geist)
   - Totalmente responsivo

**Como usar:**
```bash
Copie o "Prompt Específico do Seu Projeto (LLM-Guard)" da seção 2.2

Cole em: Claude, Cursor ou ChatGPT

Resultado: Componente React TypeScript pronto para usar
```

**Esperado:**
- Componente funcional com TypeScript
- Props com tipos completos
- Loading states e error boundaries
- Otimização de performance (React.memo)
- Testes com Jest
- Storybook stories

**Integração:**
```typescript
import { UsageOverviewCard } from '@/components/UsageOverviewCard'

export default function DashboardPage() {
  const data = useQuery({
    queryKey: ['project-metrics'],
    queryFn: fetchMetrics
  })

  return (
    <UsageOverviewCard
      totalSpentUsd={data.totalSpent}
      monthlyBudget={data.budget}
      totalTokens={data.tokens}
      avgLatency={data.latency}
      dailyCosts={data.dailyCosts}
      costByProvider={data.providers}
      loading={data.isLoading}
      error={data.error}
    />
  )
}
```

---

## 🚀 FLUXO RECOMENDADO

### Semana 1 (Fase 1):
1. Use **PROMPT 1** para criar database schema
2. Use **PROMPT 2** para criar ingest endpoint
3. Teste end-to-end: criar projeto → enviar log → verificar DB

### Semana 2-3 (Fase 2):
4. Use **PROMPT 4** para criar dashboard frontend
5. Integrar com API (fetch de dados)
6. Testar visualização de dados

### Semana 4 (Fase 3):
7. Use **PROMPT 3** para criar alertas
8. Testar: criar alerta → simular custo alto → receber Discord/Telegram
9. Validar com early adopters

---

## 💡 DICAS DE USO

### Para Máxima Produtividade:

**1. Customize o prompt:**
```
Copie o prompt base do arquivo

Adicione contexto seu:
- Seu stack específico
- Estrutura de pastas
- Convenções de código

Cole no assistente
```

**2. Iteração rápida:**
```
1. Gere código com prompt
2. Se precisar ajuste: peça refinamento específico
3. Integre e teste
4. Feedback → próximo prompt
```

**3. Reutilize para outros features:**
```
Padrão do PROMPT 2 (ingest) funciona para:
- Ingest de logs
- Webhooks incoming
- Qualquer recebimento de dados

Padrão do PROMPT 3 (alertas) funciona para:
- Notificações de qualquer tipo
- Integrações de terceiros
- Múltiplos canais
```

---

## 📋 CHECKLIST: Antes de Usar os Prompts

- [ ] Leu o arquivo `07_PROMPTS_PARA_ASSISTENTES.md` completo
- [ ] Entende a estrutura do projeto
- [ ] Tem as dependências instaladas (FastAPI, SQLAlchemy, Recharts, etc)
- [ ] Sabe qual prompt precisa agora (1, 2, 3, ou 4)
- [ ] Customizou o prompt com seu contexto
- [ ] Testou o código gerado

---

## 🔄 PRÓXIMOS PROMPTS (Quando Precisar)

**Se precisar de mais prompts específicos para seu projeto LLM-Guard:**

1. **SDK Python cliente** - Similar ao genérico em 07_PROMPTS, mas customizado para seu ingest endpoint
2. **Análise de custo** - Gráficos de economia/desperdício
3. **Autenticação OAuth** - Login via GitHub/Google
4. **Rate limiting** - Proteger endpoint `/v1/ingest`
5. **Tests E2E** - Playwright para testar fluxo completo

Sinta-se livre para solicitar novos prompts conforme avança! 🚀

---

## 📞 REFERÊNCIA RÁPIDA

| Prompt | Arquivo | Linha | Fase | Tempo |
|--------|---------|-------|------|-------|
| Database Schema | 07_PROMPTS | ~54 | 1.1 | 45min |
| Ingest Endpoint | 07_PROMPTS | ~144 | 1.2 | 60min |
| AlertDispatcher | 07_PROMPTS | ~307 | 3.1 | 45min |
| UsageOverviewCard | 07_PROMPTS | ~308 | 2.2 | 60min |

---

**Criado:** Agosto 2026  
**Atualizado com:** 4 prompts específicos de LLM-Guard  
**Status:** Pronto para uso ✅

Bom desenvolvimento! 🎉
