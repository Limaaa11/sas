import pytest

from tests.conftest import OTHER_USER_ID, TEST_USER_ID


@pytest.mark.asyncio
async def test_create_project(client):
    response = await client.post("/v1/projects", json={"name": "My AI App", "monthly_budget_usd": 500})
    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "My AI App"
    assert body["monthly_budget_usd"] == 500.0
    assert body["currency"] == "USD"


@pytest.mark.asyncio
async def test_create_project_defaults_budget_to_zero(client):
    response = await client.post("/v1/projects", json={"name": "No Budget Set"})
    assert response.status_code == 201
    assert response.json()["monthly_budget_usd"] == 0.0


@pytest.mark.asyncio
async def test_create_project_rejects_negative_budget(client):
    response = await client.post("/v1/projects", json={"name": "Bad", "monthly_budget_usd": -10})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_projects_returns_only_own_projects(client):
    await client.post("/v1/projects", json={"name": "Project A"})
    await client.post("/v1/projects", json={"name": "Project B"})

    response = await client.get("/v1/projects")
    assert response.status_code == 200
    names = {p["name"] for p in response.json()}
    assert names == {"Project A", "Project B"}


@pytest.mark.asyncio
async def test_update_project_budget(client):
    create = await client.post("/v1/projects", json={"name": "Budget Test", "monthly_budget_usd": 100})
    project_id = create.json()["id"]

    response = await client.patch(f"/v1/projects/{project_id}", json={"monthly_budget_usd": 250})
    assert response.status_code == 200
    assert response.json()["monthly_budget_usd"] == 250.0
    # unrelated field untouched
    assert response.json()["name"] == "Budget Test"


@pytest.mark.asyncio
async def test_update_nonexistent_project_returns_404(client):
    response = await client.patch("/v1/projects/00000000-0000-0000-0000-000000000099", json={"name": "Ghost"})
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_and_list_api_keys(client):
    create = await client.post("/v1/projects", json={"name": "Key Test"})
    project_id = create.json()["id"]

    key_response = await client.post(f"/v1/projects/{project_id}/keys")
    assert key_response.status_code == 201
    key_body = key_response.json()
    assert key_body["key"].startswith("pk_live_")
    assert key_body["key_prefix"] == key_body["key"][:18]

    list_response = await client.get(f"/v1/projects/{project_id}/keys")
    assert list_response.status_code == 200
    keys = list_response.json()
    assert len(keys) == 1
    # the full secret must never be returned by the list endpoint
    assert "key" not in keys[0]
    assert keys[0]["key_prefix"] == key_body["key_prefix"]


@pytest.mark.asyncio
async def test_revoke_api_key(client):
    create = await client.post("/v1/projects", json={"name": "Revoke Test"})
    project_id = create.json()["id"]
    key = (await client.post(f"/v1/projects/{project_id}/keys")).json()

    revoke = await client.delete(f"/v1/projects/{project_id}/keys/{key['id']}")
    assert revoke.status_code == 204

    remaining = await client.get(f"/v1/projects/{project_id}/keys")
    assert remaining.json() == []


@pytest.mark.asyncio
async def test_revoke_nonexistent_key_returns_404(client):
    create = await client.post("/v1/projects", json={"name": "Revoke Missing"})
    project_id = create.json()["id"]

    response = await client.delete(f"/v1/projects/{project_id}/keys/00000000-0000-0000-0000-000000000099")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_project_isolation_between_users(client):
    """RLS is defense-in-depth on the Supabase side; this backend enforces
    ownership itself via owner_id filters, so that's what's under test here.
    """
    from app.main import app
    from app.utils.security import get_current_user_id

    await client.post("/v1/projects", json={"name": "User A Project"})

    app.dependency_overrides[get_current_user_id] = lambda: OTHER_USER_ID
    try:
        other_response = await client.get("/v1/projects")
        assert other_response.json() == []
    finally:
        app.dependency_overrides[get_current_user_id] = lambda: TEST_USER_ID
