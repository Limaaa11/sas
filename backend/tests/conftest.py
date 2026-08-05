import os

os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/finops_test")
os.environ.setdefault("SUPABASE_URL", "https://test.supabase.co")
os.environ.setdefault("SUPABASE_ANON_KEY", "test-anon-key")
os.environ.setdefault("SUPABASE_SERVICE_ROLE_KEY", "test-service-key")
os.environ.setdefault("SUPABASE_JWT_SECRET", "test-jwt-secret")
os.environ.setdefault("ENCRYPTION_KEY", "Uglv7o8pYNUGEZBSsgfm9l8mOj75GwbxBbyT2o4HTIc=")

import pytest
from faker import Faker

fake = Faker()


@pytest.fixture
def faker_instance() -> Faker:
    return fake
