-- ============================================================================
-- LLM-Guard (FinOps Monitor) - Database Schema
-- PostgreSQL 15 / Supabase
-- Scale target: 500-10k users, 100k-1M usage_logs/month
-- ============================================================================

-- Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
-- TimescaleDB: enable if available on the Supabase project (paid add-on).
-- Falls back to plain PostgreSQL partitioning-free tables otherwise.
-- CREATE EXTENSION IF NOT EXISTS timescaledb;

-- ============================================================================
-- 1. USERS
-- Mirrors auth.users (Supabase Auth) with app-specific profile data.
-- ============================================================================
CREATE TABLE users (
    id              UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    email           VARCHAR(255) NOT NULL UNIQUE,
    github_id       VARCHAR(64),
    email_verified  BOOLEAN NOT NULL DEFAULT false,
    deleted_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE users IS 'App-level user profile, 1:1 with auth.users (Supabase Auth)';
COMMENT ON COLUMN users.deleted_at IS 'Soft-delete marker for LGPD/GDPR account deletion requests';

CREATE INDEX idx_users_email ON users(email) WHERE deleted_at IS NULL;

-- ============================================================================
-- 2. ORGANIZATIONS
-- MVP: one organization per user (enforced at application layer).
-- ============================================================================
CREATE TABLE organizations (
    id          UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    owner_id    UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name        VARCHAR(255) NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE organizations IS 'Billing/ownership entity. MVP = 1 org per user, multi-team in v1.2';

CREATE INDEX idx_organizations_owner_id ON organizations(owner_id);

-- ============================================================================
-- 3. PROJECTS
-- ============================================================================
CREATE TABLE projects (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id     UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name                VARCHAR(255) NOT NULL,
    monthly_budget_usd  NUMERIC(12, 2) NOT NULL DEFAULT 0 CHECK (monthly_budget_usd >= 0),
    currency            VARCHAR(3) NOT NULL DEFAULT 'USD',
    archived_at         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE projects IS 'A monitored application/workload within an organization';

CREATE INDEX idx_projects_organization_id ON projects(organization_id) WHERE archived_at IS NULL;

-- ============================================================================
-- 4. API_KEYS
-- Secret is NEVER stored in plaintext. Only a SHA-256 hash (for lookup) and
-- an encrypted copy (for display/rotation) are persisted.
-- ============================================================================
CREATE TABLE api_keys (
    id                      UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id              UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name                    VARCHAR(255) NOT NULL DEFAULT 'Default Key',

    -- Public / safe to log
    key_prefix              VARCHAR(20) NOT NULL,          -- e.g. "pk_live_a1b2c3d4"
    key_hash                VARCHAR(64) NOT NULL UNIQUE,   -- SHA-256(secret), used for O(1) lookup

    -- Private, encrypted at rest (Supabase Vault / pgcrypto). Only decrypted
    -- when the user explicitly requests to view/rotate the key.
    key_secret_encrypted    BYTEA,

    is_active               BOOLEAN NOT NULL DEFAULT true,
    last_used_at            TIMESTAMPTZ,
    revoked_at              TIMESTAMPTZ,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT chk_revoked_implies_inactive
        CHECK (revoked_at IS NULL OR is_active = false)
);

COMMENT ON TABLE api_keys IS 'SDK/ingest credentials. Secret hashed (lookup) + encrypted (display), never plaintext';
COMMENT ON COLUMN api_keys.key_hash IS 'SHA-256 hex digest of the full secret, indexed for fast auth lookups';
COMMENT ON COLUMN api_keys.key_secret_encrypted IS 'Fernet/Vault-encrypted secret, decrypted only for authorized reveal/rotate flows';

CREATE UNIQUE INDEX idx_api_keys_key_hash ON api_keys(key_hash);
CREATE INDEX idx_api_keys_project_id ON api_keys(project_id) WHERE revoked_at IS NULL;

-- ============================================================================
-- 5. USAGE_LOGS (core, high-volume table)
-- Expect 100k-1M rows/month. If TimescaleDB is available, convert to a
-- hypertable (see bottom of file) partitioned by `timestamp`.
-- ============================================================================
CREATE TABLE usage_logs (
    id                  UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id          UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    api_key_id          UUID REFERENCES api_keys(id) ON DELETE SET NULL,

    provider            VARCHAR(50) NOT NULL,   -- openai | anthropic | google | deepseek
    model               VARCHAR(100) NOT NULL,  -- gpt-4o, claude-3-5-sonnet, etc.

    tokens_input        INTEGER NOT NULL CHECK (tokens_input >= 0),
    tokens_output       INTEGER NOT NULL CHECK (tokens_output >= 0),
    cost_usd            NUMERIC(14, 8) NOT NULL CHECK (cost_usd >= 0),
    latency_ms          INTEGER CHECK (latency_ms >= 0),

    status              VARCHAR(20) NOT NULL DEFAULT 'success', -- success | error
    error_code          VARCHAR(50),
    request_id          VARCHAR(100),

    "timestamp"         TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT chk_status CHECK (status IN ('success', 'error'))
);

COMMENT ON TABLE usage_logs IS 'One row per LLM API call, ingested via POST /v1/ingest. Retention: 90 days (see cleanup job)';

-- Primary access pattern: filter by project + time range, ordered by time.
CREATE INDEX idx_usage_logs_project_timestamp ON usage_logs(project_id, "timestamp" DESC);
CREATE INDEX idx_usage_logs_project_model ON usage_logs(project_id, model);
CREATE INDEX idx_usage_logs_project_status ON usage_logs(project_id, status) WHERE status = 'error';
CREATE INDEX idx_usage_logs_request_id ON usage_logs(request_id) WHERE request_id IS NOT NULL;
-- Covers "cost this month" aggregation without touching unrelated columns.
CREATE INDEX idx_usage_logs_project_timestamp_cost ON usage_logs(project_id, "timestamp") INCLUDE (cost_usd);

-- ============================================================================
-- 6. ALERTS (alert_rules)
-- ============================================================================
CREATE TABLE alerts (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id      UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    name            VARCHAR(255) NOT NULL,
    type            VARCHAR(30) NOT NULL,   -- budget_limit | anomaly
    threshold_usd   NUMERIC(12, 2) NOT NULL CHECK (threshold_usd >= 0),
    channel         VARCHAR(20) NOT NULL,   -- email | slack | discord | telegram | webhook
    config          JSONB NOT NULL DEFAULT '{}'::jsonb, -- {"webhook_url": "<encrypted>", ...}
    is_active       BOOLEAN NOT NULL DEFAULT true,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT chk_alert_type CHECK (type IN ('budget_limit', 'anomaly')),
    CONSTRAINT chk_alert_channel CHECK (channel IN ('email', 'slack', 'discord', 'telegram', 'webhook'))
);

COMMENT ON TABLE alerts IS 'Alert rules. config JSONB holds channel-specific secrets (webhook URLs), encrypted at rest';

CREATE INDEX idx_alerts_project_id ON alerts(project_id) WHERE is_active = true;

-- ============================================================================
-- 7. ALERT_HISTORY
-- ============================================================================
CREATE TABLE alert_history (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    alert_id        UUID NOT NULL REFERENCES alerts(id) ON DELETE CASCADE,
    triggered_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    value_usd       NUMERIC(12, 2) NOT NULL,
    message         TEXT,
    delivery_status VARCHAR(20) NOT NULL DEFAULT 'sent', -- sent | failed

    CONSTRAINT chk_delivery_status CHECK (delivery_status IN ('sent', 'failed'))
);

COMMENT ON TABLE alert_history IS 'Audit trail of fired alerts, used for debouncing (max 1/hour per rule)';

CREATE INDEX idx_alert_history_alert_triggered ON alert_history(alert_id, triggered_at DESC);

-- ============================================================================
-- 8. AUDIT_LOGS
-- Generic audit trail for sensitive operations (key access, account deletion).
-- ============================================================================
CREATE TABLE audit_logs (
    id              UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id         UUID REFERENCES users(id) ON DELETE SET NULL,
    action          VARCHAR(100) NOT NULL,      -- e.g. "api_key.created", "account.deleted"
    resource_type   VARCHAR(50) NOT NULL,
    resource_id     UUID,
    changes         JSONB,
    ip_address      INET,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

COMMENT ON TABLE audit_logs IS 'Compliance audit trail (LGPD Art. 6). Retention: 1 year';

CREATE INDEX idx_audit_logs_user_created ON audit_logs(user_id, created_at DESC);
CREATE INDEX idx_audit_logs_resource ON audit_logs(resource_type, resource_id);

-- ============================================================================
-- updated_at auto-touch trigger (applied to mutable tables)
-- ============================================================================
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_organizations_updated_at BEFORE UPDATE ON organizations
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_projects_updated_at BEFORE UPDATE ON projects
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER trg_alerts_updated_at BEFORE UPDATE ON alerts
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- ============================================================================
-- ROW-LEVEL SECURITY
-- Users only ever see rows belonging to organizations/projects they own.
-- All access flows through the ownership chain: users -> organizations ->
-- projects -> (api_keys | usage_logs | alerts -> alert_history).
-- ============================================================================

ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE projects ENABLE ROW LEVEL SECURITY;
ALTER TABLE api_keys ENABLE ROW LEVEL SECURITY;
ALTER TABLE usage_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE alerts ENABLE ROW LEVEL SECURITY;
ALTER TABLE alert_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

-- users: self-access only
CREATE POLICY "Users can view own profile"
    ON users FOR SELECT
    USING (auth.uid() = id);

CREATE POLICY "Users can update own profile"
    ON users FOR UPDATE
    USING (auth.uid() = id);

-- organizations: owner-only
CREATE POLICY "Users can view their organizations"
    ON organizations FOR SELECT
    USING (auth.uid() = owner_id);

CREATE POLICY "Users can create organizations"
    ON organizations FOR INSERT
    WITH CHECK (auth.uid() = owner_id);

CREATE POLICY "Users can update their organizations"
    ON organizations FOR UPDATE
    USING (auth.uid() = owner_id);

CREATE POLICY "Users can delete their organizations"
    ON organizations FOR DELETE
    USING (auth.uid() = owner_id);

-- projects: via organization ownership
CREATE POLICY "Users can view projects in their orgs"
    ON projects FOR SELECT
    USING (organization_id IN (SELECT id FROM organizations WHERE owner_id = auth.uid()));

CREATE POLICY "Users can create projects in their orgs"
    ON projects FOR INSERT
    WITH CHECK (organization_id IN (SELECT id FROM organizations WHERE owner_id = auth.uid()));

CREATE POLICY "Users can update projects in their orgs"
    ON projects FOR UPDATE
    USING (organization_id IN (SELECT id FROM organizations WHERE owner_id = auth.uid()));

CREATE POLICY "Users can delete projects in their orgs"
    ON projects FOR DELETE
    USING (organization_id IN (SELECT id FROM organizations WHERE owner_id = auth.uid()));

-- api_keys: via project -> organization ownership
CREATE POLICY "Users can view keys of their projects"
    ON api_keys FOR SELECT
    USING (project_id IN (
        SELECT p.id FROM projects p
        JOIN organizations o ON o.id = p.organization_id
        WHERE o.owner_id = auth.uid()
    ));

CREATE POLICY "Users can create keys for their projects"
    ON api_keys FOR INSERT
    WITH CHECK (project_id IN (
        SELECT p.id FROM projects p
        JOIN organizations o ON o.id = p.organization_id
        WHERE o.owner_id = auth.uid()
    ));

CREATE POLICY "Users can revoke keys of their projects"
    ON api_keys FOR UPDATE
    USING (project_id IN (
        SELECT p.id FROM projects p
        JOIN organizations o ON o.id = p.organization_id
        WHERE o.owner_id = auth.uid()
    ));

-- usage_logs: read-only for owners; writes happen via service_role from the
-- ingest endpoint (bypasses RLS), never directly by end users.
CREATE POLICY "Users can view usage logs of their projects"
    ON usage_logs FOR SELECT
    USING (project_id IN (
        SELECT p.id FROM projects p
        JOIN organizations o ON o.id = p.organization_id
        WHERE o.owner_id = auth.uid()
    ));

-- alerts: via project -> organization ownership
CREATE POLICY "Users can view alerts of their projects"
    ON alerts FOR SELECT
    USING (project_id IN (
        SELECT p.id FROM projects p
        JOIN organizations o ON o.id = p.organization_id
        WHERE o.owner_id = auth.uid()
    ));

CREATE POLICY "Users can create alerts for their projects"
    ON alerts FOR INSERT
    WITH CHECK (project_id IN (
        SELECT p.id FROM projects p
        JOIN organizations o ON o.id = p.organization_id
        WHERE o.owner_id = auth.uid()
    ));

CREATE POLICY "Users can update alerts of their projects"
    ON alerts FOR UPDATE
    USING (project_id IN (
        SELECT p.id FROM projects p
        JOIN organizations o ON o.id = p.organization_id
        WHERE o.owner_id = auth.uid()
    ));

CREATE POLICY "Users can delete alerts of their projects"
    ON alerts FOR DELETE
    USING (project_id IN (
        SELECT p.id FROM projects p
        JOIN organizations o ON o.id = p.organization_id
        WHERE o.owner_id = auth.uid()
    ));

-- alert_history: via alert -> project -> organization ownership
CREATE POLICY "Users can view alert history of their projects"
    ON alert_history FOR SELECT
    USING (alert_id IN (
        SELECT a.id FROM alerts a
        JOIN projects p ON p.id = a.project_id
        JOIN organizations o ON o.id = p.organization_id
        WHERE o.owner_id = auth.uid()
    ));

-- audit_logs: self-access only, read-only
CREATE POLICY "Users can view own audit logs"
    ON audit_logs FOR SELECT
    USING (auth.uid() = user_id);

-- ============================================================================
-- OPTIONAL: TimescaleDB hypertable conversion for usage_logs
-- Run this block manually if the `timescaledb` extension is enabled on the
-- project (Supabase paid add-on / self-hosted). Safe to skip for MVP scale.
-- ============================================================================
-- SELECT create_hypertable('usage_logs', 'timestamp', migrate_data => true);
-- SELECT add_compression_policy('usage_logs', INTERVAL '30 days');
-- SELECT add_retention_policy('usage_logs', INTERVAL '90 days');
