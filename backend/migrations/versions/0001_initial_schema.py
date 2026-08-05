"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-08-05 00:00:00

Mirrors supabase/schema.sql. Kept as raw SQL (rather than SQLAlchemy op.*
calls) so this migration and the canonical schema file never drift apart —
schema.sql is the source of truth, this just replays it through Alembic.
"""
from pathlib import Path
from typing import Sequence, Union

from alembic import op

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

SCHEMA_SQL_PATH = Path(__file__).resolve().parents[3] / "supabase" / "schema.sql"

_DROP_ALL_SQL = """
DROP TABLE IF EXISTS audit_logs CASCADE;
DROP TABLE IF EXISTS alert_history CASCADE;
DROP TABLE IF EXISTS alerts CASCADE;
DROP TABLE IF EXISTS usage_logs CASCADE;
DROP TABLE IF EXISTS api_keys CASCADE;
DROP TABLE IF EXISTS projects CASCADE;
DROP TABLE IF EXISTS organizations CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP FUNCTION IF EXISTS set_updated_at() CASCADE;
"""


def upgrade() -> None:
    sql = SCHEMA_SQL_PATH.read_text()
    op.execute(sql)


def downgrade() -> None:
    op.execute(_DROP_ALL_SQL)
