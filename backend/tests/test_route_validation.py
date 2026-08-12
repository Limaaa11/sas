"""A malformed UUID in a path param must 422, not fall through to asyncpg
and 500. FastAPI validates uuid.UUID-typed path params before the route
body runs, so these never even reach a query."""

import pytest


@pytest.mark.asyncio
async def test_malformed_project_id_on_usage_summary_is_422(client):
    response = await client.get("/v1/projects/not-a-uuid/usage")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_malformed_project_id_on_usage_logs_is_422(client):
    response = await client.get("/v1/projects/not-a-uuid/usage/logs")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_malformed_project_id_on_patch_is_422(client):
    response = await client.patch("/v1/projects/not-a-uuid", json={"name": "x"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_malformed_project_id_on_create_key_is_422(client):
    response = await client.post("/v1/projects/not-a-uuid/keys")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_malformed_key_id_on_revoke_is_422(client):
    create = await client.post("/v1/projects", json={"name": "P"})
    project_id = create.json()["id"]

    response = await client.delete(f"/v1/projects/{project_id}/keys/not-a-uuid")
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_malformed_project_id_on_create_alert_is_422(client):
    response = await client.post(
        "/v1/projects/not-a-uuid/alerts",
        json={"name": "A", "threshold_usd": 10, "channel": "discord", "config": {}},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_malformed_alert_id_on_update_is_422(client):
    create = await client.post("/v1/projects", json={"name": "P"})
    project_id = create.json()["id"]

    response = await client.patch(f"/v1/projects/{project_id}/alerts/not-a-uuid", json={"name": "x"})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_well_formed_but_nonexistent_uuid_still_404s(client):
    """A syntactically valid UUID that doesn't exist is a 404, not a 422 --
    confirms the fix didn't turn "not found" into "invalid" for real UUIDs."""
    response = await client.get("/v1/projects/00000000-0000-0000-0000-000000000000/usage")
    assert response.status_code == 404
