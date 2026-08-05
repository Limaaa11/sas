-- ============================================================================
-- Seed script — fictitious data for local/staging testing
-- NOTE: `users` rows normally come from auth.users via Supabase Auth trigger.
-- This script fakes that link for local testing only; do not run in prod.
-- ============================================================================

BEGIN;

-- Fake auth.users rows (local/testing only — Supabase manages this in prod)
INSERT INTO auth.users (id, email) VALUES
    ('11111111-1111-1111-1111-111111111111', 'alice@example.com'),
    ('22222222-2222-2222-2222-222222222222', 'bob@example.com')
ON CONFLICT (id) DO NOTHING;

INSERT INTO users (id, email, github_id, email_verified) VALUES
    ('11111111-1111-1111-1111-111111111111', 'alice@example.com', 'alice-gh', true),
    ('22222222-2222-2222-2222-222222222222', 'bob@example.com', 'bob-gh', true);

INSERT INTO organizations (id, owner_id, name) VALUES
    ('a1111111-0000-0000-0000-000000000001', '11111111-1111-1111-1111-111111111111', 'Alice Inc'),
    ('a2222222-0000-0000-0000-000000000002', '22222222-2222-2222-2222-222222222222', 'Bob LLC');

INSERT INTO projects (id, organization_id, name, monthly_budget_usd) VALUES
    ('b1111111-0000-0000-0000-000000000001', 'a1111111-0000-0000-0000-000000000001', 'My AI App', 500.00),
    ('b2222222-0000-0000-0000-000000000002', 'a2222222-0000-0000-0000-000000000002', 'Chatbot MVP', 200.00);

INSERT INTO api_keys (id, project_id, name, key_prefix, key_hash, is_active) VALUES
    ('c1111111-0000-0000-0000-000000000001', 'b1111111-0000-0000-0000-000000000001',
     'Production Key', 'pk_live_a1b2c3d4', encode(sha256('pk_live_a1b2c3d4_fake_secret'::bytea), 'hex'), true),
    ('c2222222-0000-0000-0000-000000000002', 'b2222222-0000-0000-0000-000000000002',
     'Production Key', 'pk_live_e5f6g7h8', encode(sha256('pk_live_e5f6g7h8_fake_secret'::bytea), 'hex'), true);

-- 20 fictitious usage_logs spread across the last 7 days
INSERT INTO usage_logs (project_id, api_key_id, provider, model, tokens_input, tokens_output, cost_usd, latency_ms, status, "timestamp")
SELECT
    'b1111111-0000-0000-0000-000000000001',
    'c1111111-0000-0000-0000-000000000001',
    (ARRAY['openai', 'anthropic', 'google'])[1 + floor(random() * 3)::int],
    (ARRAY['gpt-4o', 'claude-3-5-sonnet', 'gemini-1.5-pro'])[1 + floor(random() * 3)::int],
    (50 + floor(random() * 500))::int,
    (20 + floor(random() * 200))::int,
    round((0.001 + random() * 0.05)::numeric, 8),
    (100 + floor(random() * 400))::int,
    CASE WHEN random() < 0.95 THEN 'success' ELSE 'error' END,
    now() - (floor(random() * 7) || ' days')::interval - (floor(random() * 24) || ' hours')::interval
FROM generate_series(1, 20);

INSERT INTO alerts (project_id, name, type, threshold_usd, channel, config) VALUES
    ('b1111111-0000-0000-0000-000000000001', '80% Budget Warning', 'budget_limit', 400.00, 'email', '{}'::jsonb),
    ('b1111111-0000-0000-0000-000000000001', 'Discord Alert', 'budget_limit', 500.00, 'discord',
     '{"webhook_url": "https://discord.com/api/webhooks/fake"}'::jsonb);

COMMIT;
