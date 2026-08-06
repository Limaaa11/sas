import os

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/finops_test")
os.environ.setdefault("SUPABASE_URL", "https://test.supabase.co")
os.environ.setdefault("SUPABASE_ANON_KEY", "test-anon-key")
os.environ.setdefault("SUPABASE_SERVICE_ROLE_KEY", "test-service-key")
os.environ.setdefault("SUPABASE_JWT_SECRET", "test-jwt-secret")
os.environ.setdefault("ENCRYPTION_KEY", "Uglv7o8pYNUGEZBSsgfm9l8mOj75GwbxBbyT2o4HTIc=")

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio
from faker import Faker
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

fake = Faker()


@pytest.fixture
def faker_instance() -> Faker:
    return fake


# ---------------------------------------------------------------------------
# DB-backed integration fixtures (used by test_projects.py, test_usage.py,
# test_auth.py). Requires a real Postgres reachable at DATABASE_URL — the
# postgresql-specific column types (UUID, JSONB, INET) in app.models.database
# don't compile against SQLite, so a Postgres service is used in CI
# (see .github/workflows/deploy-backend.yml) and is expected locally too.
#
# The engine is recreated per-test (not session-scoped) so it always binds to
# the event loop pytest-asyncio creates for that test — sharing one asyncpg
# engine/pool across tests with different event loops raises
# "attached to a different loop" errors.
# ---------------------------------------------------------------------------

TEST_USER_ID = "00000000-0000-0000-0000-000000000001"
OTHER_USER_ID = "00000000-0000-0000-0000-000000000002"


@pytest_asyncio.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    from app.config import get_settings
    from app.models.database import Base, User

    settings = get_settings()
    engine = create_async_engine(settings.database_url)

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(table.delete())

    session_factory = async_sessionmaker(engine, expire_on_commit=False)
    async with session_factory() as session:
        session.add_all(
            [
                User(id=TEST_USER_ID, email="test-user@example.com", email_verified=True),
                User(id=OTHER_USER_ID, email="other-user@example.com", email_verified=True),
            ]
        )
        await session.commit()
        yield session

    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client wired to the app with get_db/get_current_user_id
    overridden: get_db yields the isolated test session, and auth is
    short-circuited to TEST_USER_ID (no real JWT needed in these tests).
    """
    from app.dependencies import get_db
    from app.main import app
    from app.utils.security import get_current_user_id

    async def _override_get_db() -> AsyncGenerator[AsyncSession, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    app.dependency_overrides[get_current_user_id] = lambda: TEST_USER_ID

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
