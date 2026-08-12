"""HMAC signature verification on /v1/ingest.

Signing with the bearer api_key itself would be security theater (that
value already travels in the request being "protected"), so keys carry a
separate signing secret (api_keys.key_secret_encrypted, Fernet-encrypted)
generated once at creation and returned only in the create-key response --
see generate_signing_secret()'s docstring.
"""

import uuid

import pytest

from app.models.database import ApiKey
from app.utils.security import generate_api_key, hash_api_key, sign_payload

INGEST_BODY = {
    "provider": "openai",
    "model": "gpt-4o",
    "input_tokens": 100,
    "output_tokens": 50,
}


async def _create_signed_key(client) -> tuple[str, str, str]:
    """Returns (project_id, api_key, hmac_secret) for a key created the
    normal way (signature required)."""
    project = await client.post("/v1/projects", json={"name": "P"})
    project_id = project.json()["id"]
    key = await client.post(f"/v1/projects/{project_id}/keys")
    body = key.json()
    return project_id, body["key"], body["hmac_secret"]


async def _create_legacy_key(db_session, project_id: str) -> str:
    """A key with no key_secret_encrypted, as if created before HMAC
    signing shipped -- bypasses the router (which always sets one now) by
    inserting the row directly."""
    full_key, key_prefix, key_hash = generate_api_key()
    db_session.add(
        ApiKey(
            project_id=uuid.UUID(project_id),
            name="Legacy Key",
            key_prefix=key_prefix,
            key_hash=key_hash,
            key_secret_encrypted=None,
        )
    )
    await db_session.commit()
    return full_key


@pytest.mark.asyncio
async def test_valid_signature_is_accepted(client):
    _, api_key, hmac_secret = await _create_signed_key(client)
    signature = sign_payload(INGEST_BODY, hmac_secret)

    response = await client.post(
        "/v1/ingest",
        json={**INGEST_BODY, "api_key": api_key},
        headers={"X-Signature": signature},
    )
    assert response.status_code == 202


@pytest.mark.asyncio
async def test_missing_signature_is_rejected_for_a_signed_key(client):
    _, api_key, _ = await _create_signed_key(client)

    response = await client.post("/v1/ingest", json={**INGEST_BODY, "api_key": api_key})
    assert response.status_code == 401
    assert "signature" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_wrong_secret_is_rejected(client):
    _, api_key, _ = await _create_signed_key(client)
    signature = sign_payload(INGEST_BODY, "not-the-real-secret")

    response = await client.post(
        "/v1/ingest",
        json={**INGEST_BODY, "api_key": api_key},
        headers={"X-Signature": signature},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_tampered_body_is_rejected(client):
    """Signature computed over the real body must not validate a body the
    server actually receives with a field changed after signing -- this is
    the entire point of signing: tamper-evidence."""
    _, api_key, hmac_secret = await _create_signed_key(client)
    signature = sign_payload(INGEST_BODY, hmac_secret)

    tampered_body = {**INGEST_BODY, "input_tokens": 999999}
    response = await client.post(
        "/v1/ingest",
        json={**tampered_body, "api_key": api_key},
        headers={"X-Signature": signature},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_legacy_key_without_secret_is_grandfathered_through_unsigned(client, db_session):
    project = await client.post("/v1/projects", json={"name": "P"})
    project_id = project.json()["id"]
    api_key = await _create_legacy_key(db_session, project_id)

    response = await client.post("/v1/ingest", json={**INGEST_BODY, "api_key": api_key})
    assert response.status_code == 202


@pytest.mark.asyncio
async def test_signing_secret_is_not_the_bearer_key(client):
    """The whole point of a separate secret: it must not just be the api_key
    (or its hash) again, or signing would add zero protection over bearer
    auth alone."""
    _, api_key, hmac_secret = await _create_signed_key(client)
    assert hmac_secret != api_key
    assert hmac_secret != hash_api_key(api_key)
