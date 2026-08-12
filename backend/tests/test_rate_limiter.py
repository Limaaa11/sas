"""Per-key ingest rate limiting.

The old limiter keyed off `request.headers.get("Authorization", ...)`, but
/v1/ingest authenticates from `payload.api_key` in the body and never
checked the header matched it -- a caller could vary or omit the header on
every request, landing in a fresh bucket each time and never throttling.
The router-level test below reproduces exactly that: same body api_key,
different Authorization header on every call.
"""

import uuid

import pytest

from app.services.rate_limiter import check_ingest_rate_limit


@pytest.mark.asyncio
async def test_allows_up_to_the_limit():
    key = str(uuid.uuid4())
    assert await check_ingest_rate_limit(key, "3/minute") is True
    assert await check_ingest_rate_limit(key, "3/minute") is True
    assert await check_ingest_rate_limit(key, "3/minute") is True


@pytest.mark.asyncio
async def test_blocks_once_over_the_limit():
    key = str(uuid.uuid4())
    for _ in range(3):
        await check_ingest_rate_limit(key, "3/minute")

    assert await check_ingest_rate_limit(key, "3/minute") is False


@pytest.mark.asyncio
async def test_different_keys_have_independent_buckets():
    key_a, key_b = str(uuid.uuid4()), str(uuid.uuid4())
    for _ in range(3):
        await check_ingest_rate_limit(key_a, "3/minute")

    assert await check_ingest_rate_limit(key_a, "3/minute") is False
    assert await check_ingest_rate_limit(key_b, "3/minute") is True


@pytest.mark.asyncio
async def test_ingest_endpoint_throttles_despite_varying_authorization_header(client):
    """Reproduces the original exploit end-to-end: same api_key in the
    body, a different (and sometimes absent) Authorization header on every
    call. Must still throttle -- the header is no longer part of the key."""
    from app.config import get_settings
    from app.utils.security import sign_payload

    project = await client.post("/v1/projects", json={"name": "P"})
    project_id = project.json()["id"]
    key_response = await client.post(f"/v1/projects/{project_id}/keys")
    api_key = key_response.json()["key"]
    hmac_secret = key_response.json()["hmac_secret"]

    settings = get_settings()
    original_rate = settings.ingest_rate_limit
    settings.ingest_rate_limit = "2/hour"
    try:
        auth_header_variants = [
            "Bearer totally-different-value-1",
            None,
            f"Bearer {uuid.uuid4()}",
        ]
        statuses = []
        for auth_value in auth_header_variants:
            body = {
                "provider": "openai",
                "model": "gpt-4o",
                "input_tokens": 10,
                "output_tokens": 5,
            }
            headers = {"X-Signature": sign_payload(body, hmac_secret)}
            if auth_value is not None:
                headers["Authorization"] = auth_value

            response = await client.post("/v1/ingest", json={**body, "api_key": api_key}, headers=headers)
            statuses.append(response.status_code)

        assert statuses[0] == 202
        assert statuses[1] == 202
        assert statuses[2] == 429
    finally:
        settings.ingest_rate_limit = original_rate
