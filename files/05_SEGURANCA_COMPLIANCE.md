# 🔐 SEGURANÇA & COMPLIANCE

---

## 1. ARQUITETURA DE SEGURANÇA

### Princípios
1. **Defense in Depth:** Múltiplas camadas
2. **Least Privilege:** Acesso mínimo necessário
3. **Zero Trust:** Verificar tudo
4. **Encrypt Everything:** Em repouso e em trânsito

### Diagrama de Segurança

```
┌─────────────────────────────────────────────┐
│         CLIENTE (SDK PYTHON)                │
│ ├─ Requests assinados com HMAC-SHA256      │
│ └─ Via HTTPS (TLS 1.3)                     │
└────────────────┬────────────────────────────┘
                 │
┌─────────────────┴────────────────────────────┐
│         EDGE / WAF (Vercel/Fly)              │
│ ├─ Rate limiting                            │
│ ├─ DDoS protection                          │
│ └─ CORS validation                          │
└────────────────┬────────────────────────────┘
                 │
┌─────────────────┴────────────────────────────┐
│    BACKEND API (FastAPI)                    │
│ ├─ JWT validation (Supabase)                │
│ ├─ Signature verification (HMAC)            │
│ ├─ Input sanitization (Pydantic)            │
│ └─ SQL injection prevention (ORM)           │
└────────────────┬────────────────────────────┘
                 │
┌─────────────────┴────────────────────────────┐
│         DATABASE (Supabase/Postgres)        │
│ ├─ Encryption at rest (AES-256)            │
│ ├─ Row-Level Security (RLS)                │
│ ├─ Audit logging                            │
│ └─ Access control                           │
└─────────────────────────────────────────────┘
```

---

## 2. ENCRIPTAÇÃO

### Em Repouso (Database)

#### API Keys
**Status:** CRÍTICO - Não pode vazar

```python
# Usar Supabase Vault (built-in)
# Alternativa: NaCl/PyNaCl

from cryptography.fernet import Fernet
import os

cipher = Fernet(os.environ['ENCRYPTION_KEY'])

# Encrypting
api_key_secret = "pk_live_xxxx"
encrypted = cipher.encrypt(api_key_secret.encode())

# Storing in DB
api_key_encrypted = encrypted.decode()
db.save(ApiKey(key_hash=hash(api_key_secret), key_encrypted=api_key_encrypted))

# Retrieving
decrypted = cipher.decrypt(api_key_encrypted.encode()).decode()
```

**Schema Recomendado:**
```sql
CREATE TABLE api_keys (
    id UUID PRIMARY KEY,
    project_id UUID NOT NULL REFERENCES projects(id),
    name VARCHAR(255),
    
    -- Públicos (podem estar em logs)
    key_prefix VARCHAR(20),  -- pk_live_xxxx (primeiro 10 chars)
    key_hash VARCHAR(64),    -- SHA-256 do secret
    
    -- Privado (ENCRIPTADO em repouso)
    key_secret_encrypted BYTEA,  -- Usa Supabase Vault
    
    -- Meta
    created_at TIMESTAMP DEFAULT now(),
    last_used TIMESTAMP,
    revoked_at TIMESTAMP,
    
    CONSTRAINT only_one_active_per_project 
        CHECK (revoked_at IS NULL)
);
```

#### Dados de Usuário Sensíveis
```sql
-- Slack webhook URLs (encriptados)
CREATE TABLE integrations (
    id UUID PRIMARY KEY,
    project_id UUID REFERENCES projects(id),
    type VARCHAR(50),  -- slack, discord, webhook
    config JSONB,  -- {"webhook_url": "<encrypted>"}
    created_at TIMESTAMP
);

-- Método: Encrypt webhook URLs com Fernet antes de salvar em JSONB
```

### Em Trânsito (Network)

#### TLS 1.3
- Vercel: Automático (HTTPS)
- Fly.io: Automático via Let's Encrypt
- Redis (Upstash): TLS obrigatório
- PostgreSQL (Supabase): TLS obrigatório

#### Certificados
```bash
# Verificar TLS
openssl s_client -connect finops.app:443

# Deve mostrar TLS 1.3
# Subject deve ser *.finops.app ou finops.app
```

#### CORS
```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://finops.app"],  # Whitelist
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)
```

---

## 3. AUTENTICAÇÃO & AUTORIZAÇÃO

### JWT (JSON Web Tokens)

#### Fluxo
```
1. User clica "Sign in with GitHub"
2. Supabase OAuth flow
3. Supabase retorna JWT (RS256 signed)
4. SDK envia JWT em header: Authorization: Bearer <jwt>
5. Backend verifica assinatura com public key
6. Se válido, extrai user_id + valida claims
```

#### Validação JWT
```python
from jose import jwt, JWTError

ALGORITHM = "RS256"
SUPABASE_JWT_SECRET = os.environ['SUPABASE_JWT_SECRET']  # Public key

async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(
            token,
            SUPABASE_JWT_SECRET,
            algorithms=[ALGORITHM]
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            raise HTTPException(status_code=401)
    except JWTError:
        raise HTTPException(status_code=401)
    
    return user_id

# Usar em endpoints
@app.get("/projects")
async def list_projects(user_id: str = Depends(get_current_user)):
    # Apenas retornar projetos do user_id
    projects = db.query(Project).filter(Project.user_id == user_id)
    return projects
```

### API Key Authentication

#### Geração
```python
import secrets

def generate_api_key():
    # Gera: pk_live_<random>
    random_part = secrets.token_urlsafe(32)
    api_key = f"pk_live_{random_part}"
    
    # Armazena hash
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    
    return api_key, key_hash  # Apenas retorna api_key ao usuário uma vez
```

#### Validação
```python
async def get_api_key(request: Request) -> str:
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401)
    
    api_key = auth_header.split(" ")[1]
    
    # Verificar se key ainda é válido
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()
    db_key = db.query(ApiKey).filter(
        ApiKey.key_hash == key_hash,
        ApiKey.revoked_at == None
    ).first()
    
    if not db_key:
        raise HTTPException(status_code=401)
    
    # Update last_used
    db_key.last_used = datetime.utcnow()
    db.commit()
    
    return db_key.project_id

@app.post("/v1/ingest")
async def ingest(request: UsageLogRequest, project_id: str = Depends(get_api_key)):
    # project_id agora validado e seguro
    pass
```

### Row-Level Security (RLS)

#### Apenas users ver seus próprios dados
```sql
-- Enable RLS
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE usage_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE alerts ENABLE ROW LEVEL SECURITY;

-- Policies para projects
CREATE POLICY "Users can view their own projects"
ON projects FOR SELECT
USING (auth.uid() = user_id);

CREATE POLICY "Users can update their own projects"
ON projects FOR UPDATE
USING (auth.uid() = user_id);

-- Policies para usage_logs (através de project)
CREATE POLICY "Users can view usage of their projects"
ON usage_logs FOR SELECT
USING (
    project_id IN (
        SELECT id FROM projects WHERE user_id = auth.uid()
    )
);
```

---

## 4. DADOS PESSOAIS & PRIVACIDADE

### O que é PII (Personally Identifiable Information)?

Em nosso caso:
- ✅ Email do usuário → PII
- ✅ GitHub user ID → PII
- ❌ Project names → NÃO PII (genérico)
- ❌ Model names ("gpt-4o") → NÃO PII
- ❓ API endpoint do usuário → Possivelmente PII (se identifica negócio)

### Retenção de Dados

```
Política de Retenção:

1. Logs de Uso (usage_logs)
   - Manter: 90 dias (tempo para insights)
   - Deletar: Após 90 dias
   - Razão: Dados granulares, alto volume
   
2. Agregados (daily_cost, monthly_cost)
   - Manter: Permanentemente
   - Razão: Necessários para histórico de billing

3. Logs de Auditoria (audit_logs)
   - Manter: 1 ano
   - Deletar: Após 1 ano
   - Razão: Compliance, traz espaço

4. Dados de Autenticação (JWT, sessions)
   - Manter: Apenas durante sessão ativa
   - Deletar: Quando user logout
   
5. Backups
   - Retenção automática: 7 dias (Supabase)
   - Deletar logs antigos no backup? Não (muito caro)
```

**Implementar:**
```python
# Cronjob semanal (pode usar APScheduler)
@app.on_event("startup")
def schedule_tasks():
    scheduler = APScheduler()
    
    scheduler.add_job(
        cleanup_old_logs,
        "cron",
        day_of_week="sun",
        hour=2,  # 2 AM
        args=[90]  # Delete logs older than 90 days
    )
    scheduler.start()

async def cleanup_old_logs(days: int = 90):
    cutoff_date = datetime.utcnow() - timedelta(days=days)
    db.query(UsageLog).filter(UsageLog.timestamp < cutoff_date).delete()
    db.commit()
    logger.info(f"Deleted logs older than {cutoff_date}")
```

---

## 5. COMPLIANCE: LGPD (Lei Geral de Proteção de Dados)

### LGPD vs GDPR

| Aspecto | LGPD (Brasil) | GDPR (EU) |
|--------|---------------|----------|
| Escopo | Dados de pessoas (Brasil/no Brasil) | Dados de EU residents |
| Consentimento | Explícito (geralmente) | Explícito + purposes específicos |
| Right to Delete | Sim (direito ao esquecimento) | Sim (Article 17) |
| Right to Access | Sim | Sim (Article 15) |
| Data Transfers | Proibido pra fora (sem adequação) | Proibido pra fora (sem SCC) |
| Multas | Até 2% faturamento (cap ~R$50M) | Até 4% faturamento (global) |

### O que fazer para estar compliant com LGPD

#### 1. Coleta de Dados - Apenas necessário
```python
# ✅ LGPD compliant
# Coletar: email, GitHub ID
# Por quê? Necessário para autenticação e contato

# ❌ NÃO LGPD compliant
# Coletar: Telefone (não necessário)
# Coletar: Endereço físico (não necessário)
# Coletar: Dados de cookies de terceiros
```

#### 2. Privacidade Policy
```markdown
# FinOps Privacy Policy

## Dados Coletados
- Email (para autenticação)
- GitHub ID (para profile)
- Projeto nomes (configuração)
- Uso de API (para faturamento)

## Base Legal (LGPD Art. 7)
- Consentimento (usuário concorda ao signup)
- Contrato (necessário pra fornecer serviço)
- Conformidade com lei
- Proteção do usuário

## Direitos do Usuário (LGPD Art. 18)
- Acesso aos seus dados
- Correção de dados incorretos
- Exclusão de dados
- Portabilidade de dados

## Retenção
- Logs de uso: 90 dias
- Dados de perfil: Até revogar consentimento
- Backups: 7 dias (sem acesso manual)

## Requisições
Para exercer direitos, entre em contato: privacy@finops.app
Resposta em até 15 dias.

## Data Protection Officer
[email]
```

#### 3. Endpoint de Acesso a Dados (LGPD Art. 18)
```python
@app.get("/privacy/export-my-data")
async def export_data(user_id: str = Depends(get_current_user)):
    """
    Retorna TODOS os dados pessoais do usuário em JSON
    (para exercer direito de acesso/portabilidade)
    """
    user = db.query(User).filter(User.id == user_id).first()
    projects = db.query(Project).filter(Project.user_id == user_id).all()
    logs = db.query(UsageLog).filter(
        UsageLog.project_id.in_([p.id for p in projects])
    ).all()
    
    return {
        "user": user.to_dict(),
        "projects": [p.to_dict() for p in projects],
        "usage_logs": [l.to_dict() for l in logs]
    }
```

#### 4. Endpoint de Exclusão (LGPD Art. 18)
```python
@app.delete("/privacy/delete-account")
async def delete_account(user_id: str = Depends(get_current_user)):
    """
    Deleta TODOS os dados do usuário
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    # Soft-delete (preserva integridade de dados históricos)
    user.deleted_at = datetime.utcnow()
    user.email = f"deleted_{user.id}"  # Anonimizar
    
    # Deletar dados sensíveis
    api_keys = db.query(ApiKey).filter(
        ApiKey.project_id.in_([p.id for p in user.projects])
    ).delete()
    
    db.commit()
    
    return {"status": "Account deleted. Data purged in 30 days."}
    
    # Cron job (30 dias depois):
    # - Deletar projetos orfãos
    # - Deletar logs associados
```

#### 5. Audit Log (LGPD Art. 6)
```python
@app.post("/v1/ingest")
async def ingest(request: UsageLogRequest, project_id = Depends(get_api_key)):
    # Logar tudo (quem fez o quê, quando)
    audit_log = AuditLog(
        user_id=request.headers.get("X-User-ID"),  # Optional
        action="usage_log_created",
        resource_type="usage_log",
        resource_id=usage_log.id,
        changes={"model": request.model, "tokens_input": request.tokens_input},
        timestamp=datetime.utcnow(),
        ip_address=request.client.host
    )
    db.add(audit_log)
    db.commit()
```

---

## 6. COMPLIANCE: GDPR (General Data Protection Regulation)

### Diferenças GDPR vs LGPD
- GDPR é MAIS rigoroso (multas maiores)
- Se compliance com GDPR → compliance com LGPD (maioria)

### Checklist GDPR
- [ ] Data Processing Agreement (DPA) com provedores (Supabase, Fly.io, etc)
- [ ] Privacy by Design (dados encriptados, não coleta unnecessária)
- [ ] Legitimate Interest Assessment (LIA) - por que coletamos dados
- [ ] Sub-processors disclosure (quem processa dados)
- [ ] Data Breach Notification (notificar em 72h se vazar)

### Data Processing Agreement (DPA)

```markdown
# DPA - FinOps Monitor

Processador: FinOps Monitor Inc.
Controlador: User/Company

## Dados Pessoais
- Email
- GitHub ID
- Project names

## Propósito
- Autenticação
- Serviço de monitoring
- Faturamento

## Período
- Até que conta seja deletada

## Segurança
- Encriptação em repouso (AES-256)
- Encriptação em trânsito (TLS 1.3)
- Acesso restrito (Least Privilege)
- Audit logging

## Sub-processors
- Supabase (hosting)
- Fly.io (compute)
- Resend (email)

## Direitos do Controlador
- Acesso a dados
- Correção
- Exclusão
- Portabilidade
```

---

## 7. DADOS BREACH RESPONSE

### Se vazar uma API key?

1. **Imediato (< 1 hora)**
   - [ ] Invalidar key imediatamente (set revoked_at)
   - [ ] Notificar user via email (URGENTE)
   - [ ] Check logs (foi usada?)
   - [ ] Alert security team

2. **Curto prazo (< 24h)**
   - [ ] Audit: Como vazou?
   - [ ] Remediation: Corrigi a vulnerabilidade?
   - [ ] Communication: Avisar usuários afetadas
   - [ ] Report: Documentar incidente

3. **Se dados de usuários foram expostos (> 24h)**
   - [ ] Verificar se LGPD/GDPR obriga notificação
   - [ ] Notificar autoridades (se obrigatório)
   - [ ] Notify all affected users

### Template de Notificação

```
Subject: Security Alert: Your FinOps API Key Was Compromised

Dear [Name],

We detected that your API key was exposed. We have immediately:
1. Revoked the key (it no longer works)
2. Checked logs for unauthorized usage (none found ✓)

What you should do:
1. Generate a new API key: https://finops.app/settings/keys
2. Update your application with new key
3. Contact us if you see suspicious activity

Questions? support@finops.app

FinOps Security Team
```

---

## 8. SEGURANÇA DA SDK

### Assinatura de Requests (HMAC-SHA256)

```python
# Cliente (SDK)
import hmac
import hashlib
import json

api_key_secret = "pk_live_xxxx"
payload = {
    "model": "gpt-4o",
    "tokens_input": 150,
    "timestamp": "2026-08-05T14:30:00Z"
}

message = json.dumps(payload, sort_keys=True)
signature = hmac.new(
    api_key_secret.encode(),
    message.encode(),
    hashlib.sha256
).hexdigest()

headers = {
    "Authorization": f"Bearer {api_key}",
    "X-Signature": signature,
    "Content-Type": "application/json"
}

# Servidor verifica signature
def verify_request(payload, signature, api_key_secret):
    message = json.dumps(payload, sort_keys=True)
    expected_sig = hmac.new(
        api_key_secret.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(signature, expected_sig)
```

### Rate Limiting (Upstash)

```python
# Limite: 1000 requisições/hora por API key
from slowapi import Limiter

limiter = Limiter(
    key_func=lambda: request.headers.get("Authorization"),
    storage_uri="redis://upstash.redis.io:xxx"
)

@app.post("/v1/ingest")
@limiter.limit("1000/hour")
async def ingest(...):
    pass
```

---

## 9. CHECKLIST DE SEGURANÇA PRÉ-LAUNCH

### Autenticação & Autorização
- [ ] JWT validation works
- [ ] API key generation secure (secrets.token_urlsafe)
- [ ] RLS policies enabled (PostgreSQL)
- [ ] CORS whitelist configured

### Encriptação
- [ ] API keys encriptados (Supabase Vault)
- [ ] Database TLS enabled
- [ ] Backend-to-DB TLS enabled
- [ ] HTTPS redirect (HSTS)

### Input Validation
- [ ] Pydantic schemas validation
- [ ] SQL injection impossible (ORM)
- [ ] XSS protection (React/Next.js)
- [ ] CSRF tokens (if forms)

### Logging & Monitoring
- [ ] Sentry setup
- [ ] Audit logging (all sensitive ops)
- [ ] Error messages don't leak info
- [ ] Rate limiting working

### LGPD/GDPR
- [ ] Privacy policy published
- [ ] Data export endpoint (/privacy/export-my-data)
- [ ] Data deletion endpoint (/privacy/delete-account)
- [ ] Retention policy implemented
- [ ] DPA with sub-processors

### Infra
- [ ] TLS 1.3 on all endpoints
- [ ] Firewall rules configured
- [ ] Secrets in env vars (not code)
- [ ] Backups automated + tested
- [ ] Monitoring active

### Incident Response
- [ ] Incident response plan documented
- [ ] Contact info up-to-date
- [ ] Alert channels configured
- [ ] Runbooks written

---

## 10. FERRAMENTAS RECOMENDADAS

| Tool | Propósito | Custo |
|------|-----------|--------|
| Supabase Vault | Encrypt API keys | Free (built-in) |
| Sentry | Error tracking | Free tier ok |
| OpenTelemetry | Distributed tracing | Free (self-hosted) |
| Uptime.com | Uptime monitoring | $10-20/mês |
| 1Password | Secret management | $300/ano |
| Ory/Auth0 | (Alternativa se Supabase falhar) | $100+/mês |

---

## 📋 REFERÊNCIAS

- [LGPD Lei 13.709/2018](http://www.planalto.gov.br/ccivil_03/_ato2015-2018/2018/lei/l13709.html)
- [GDPR Official](https://gdpr.eu/)
- [OWASP Top 10](https://owasp.org/Top10/)
- [Cryptography.io](https://cryptography.io/)

---

**Próximo Documento:** 06_GO_TO_MARKET.md
