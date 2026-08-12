import uuid
from unittest.mock import AsyncMock, patch

import httpx
import pytest

from app.utils.security import (
    decrypt_config,
    decrypt_value,
    encrypt_config,
    encrypt_value,
    generate_api_key,
    get_current_user_id,
    hash_api_key,
    sign_payload,
    verify_signature,
)


def test_generate_api_key_format():
    full_key, prefix, key_hash = generate_api_key()
    assert full_key.startswith("pk_live_")
    assert prefix == full_key[:18]
    assert key_hash == hash_api_key(full_key)


def test_generate_api_key_uniqueness():
    key1, _, _ = generate_api_key()
    key2, _, _ = generate_api_key()
    assert key1 != key2


def test_hash_api_key_deterministic():
    assert hash_api_key("pk_live_abc") == hash_api_key("pk_live_abc")
    assert hash_api_key("pk_live_abc") != hash_api_key("pk_live_xyz")


def test_hmac_signature_roundtrip():
    payload = {"model": "gpt-4o", "tokens_input": 150}
    secret = "test-secret"
    signature = sign_payload(payload, secret)
    assert verify_signature(payload, signature, secret) is True


def test_hmac_signature_rejects_tampering():
    payload = {"model": "gpt-4o", "tokens_input": 150}
    secret = "test-secret"
    signature = sign_payload(payload, secret)

    tampered = {"model": "gpt-4o", "tokens_input": 999999}
    assert verify_signature(tampered, signature, secret) is False


def test_hmac_signature_wrong_secret_fails():
    payload = {"model": "gpt-4o"}
    signature = sign_payload(payload, "secret-a")
    assert verify_signature(payload, signature, "secret-b") is False


def test_encrypt_decrypt_roundtrip():
    from app.config import get_settings

    settings = get_settings()
    plaintext = "https://hooks.slack.com/services/fake/webhook"
    encrypted = encrypt_value(plaintext, settings)
    assert encrypted != plaintext.encode()
    assert decrypt_value(encrypted, settings) == plaintext


def test_encrypt_config_roundtrip():
    from app.config import get_settings

    settings = get_settings()
    config = {"webhook_url": "https://discord.com/api/webhooks/123/super-secret-abc"}

    encrypted = encrypt_config(config, settings)

    assert set(encrypted.keys()) == {"_enc"}
    assert "discord.com" not in encrypted["_enc"]
    assert "super-secret-abc" not in encrypted["_enc"]
    assert decrypt_config(encrypted, settings) == config


def test_decrypt_config_passes_through_legacy_plaintext():
    """Rows written before encrypt_config existed have no _enc wrapper --
    decrypt_config must return them as-is rather than erroring."""
    from app.config import get_settings

    settings = get_settings()
    legacy_plaintext = {"webhook_url": "https://discord.com/api/webhooks/123/abc"}
    assert decrypt_config(legacy_plaintext, settings) == legacy_plaintext


# ---------------------------------------------------------------------------
# get_current_user_id: deleted-account rejection
#
# The `client` fixture (conftest.py) overrides get_current_user_id entirely,
# so router tests never exercise its body -- these call it directly, mocking
# only the outbound Supabase /auth/v1/user request.
# ---------------------------------------------------------------------------


def _fake_supabase_user_response(user_id: str) -> httpx.Response:
    return httpx.Response(200, json={"id": user_id}, request=httpx.Request("GET", "https://example.supabase.co"))


@pytest.mark.asyncio
async def test_get_current_user_id_rejects_deleted_account(db_session):
    from datetime import UTC, datetime

    from fastapi import HTTPException
    from fastapi.security import HTTPAuthorizationCredentials
    from sqlalchemy import update

    from app.config import get_settings
    from app.models.database import User
    from tests.conftest import TEST_USER_ID

    await db_session.execute(
        update(User).where(User.id == uuid.UUID(TEST_USER_ID)).values(deleted_at=datetime.now(UTC))
    )
    await db_session.commit()

    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="fake-jwt")
    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=_fake_supabase_user_response(TEST_USER_ID))):
        with pytest.raises(HTTPException) as exc_info:
            await get_current_user_id(credentials=credentials, settings=get_settings(), db=db_session)

    assert exc_info.value.status_code == 401
    assert "deleted" in exc_info.value.detail.lower()


@pytest.mark.asyncio
async def test_get_current_user_id_allows_active_account(db_session):
    from fastapi.security import HTTPAuthorizationCredentials

    from app.config import get_settings
    from tests.conftest import TEST_USER_ID

    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials="fake-jwt")
    with patch("httpx.AsyncClient.get", new=AsyncMock(return_value=_fake_supabase_user_response(TEST_USER_ID))):
        user_id = await get_current_user_id(credentials=credentials, settings=get_settings(), db=db_session)

    assert user_id == TEST_USER_ID
