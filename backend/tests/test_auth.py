import pytest


@pytest.mark.asyncio
async def test_get_me_returns_authenticated_user(client):
    response = await client.get("/v1/me")
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == "test-user@example.com"
    assert body["email_verified"] is True


@pytest.mark.asyncio
async def test_export_my_data_includes_projects_and_usage_count(client):
    await client.post("/v1/projects", json={"name": "Exported Project", "monthly_budget_usd": 42})

    response = await client.get("/v1/privacy/export-my-data")
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["email"] == "test-user@example.com"
    assert any(p["name"] == "Exported Project" for p in body["projects"])
    assert body["usage_logs_count"] == 0
    assert "exported_at" in body


@pytest.mark.asyncio
async def test_export_my_data_does_not_leak_other_users_projects(client):
    from app.main import app
    from app.utils.security import get_current_user_id
    from tests.conftest import OTHER_USER_ID, TEST_USER_ID

    await client.post("/v1/projects", json={"name": "Mine"})

    app.dependency_overrides[get_current_user_id] = lambda: OTHER_USER_ID
    try:
        response = await client.get("/v1/privacy/export-my-data")
        assert response.status_code == 200
        assert response.json()["projects"] == []
    finally:
        app.dependency_overrides[get_current_user_id] = lambda: TEST_USER_ID


@pytest.mark.asyncio
async def test_delete_account_anonymizes_user(client):
    response = await client.delete("/v1/privacy/delete-account")
    assert response.status_code == 200
    assert response.json()["status"].startswith("Account deleted")

    me = await client.get("/v1/me")
    assert me.status_code == 200
    assert me.json()["email"] != "test-user@example.com"
    assert me.json()["email"].startswith("deleted_")


@pytest.mark.asyncio
async def test_delete_account_twice_is_idempotent(client):
    first = await client.delete("/v1/privacy/delete-account")
    assert first.status_code == 200

    second = await client.delete("/v1/privacy/delete-account")
    # user row still exists (now anonymized), so the second call re-runs the
    # same anonymization rather than erroring
    assert second.status_code == 200
