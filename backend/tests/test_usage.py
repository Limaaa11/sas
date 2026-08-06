import pytest

from app.models.database import UsageLog


@pytest.mark.asyncio
async def test_usage_summary_empty_project(client):
    create = await client.post("/v1/projects", json={"name": "Empty"})
    project_id = create.json()["id"]

    response = await client.get(f"/v1/projects/{project_id}/usage")
    assert response.status_code == 200
    body = response.json()
    assert body["total_cost_usd"] == 0.0
    assert body["total_tokens"] == 0
    assert body["daily_costs"] == []
    assert body["by_model"] == []


@pytest.mark.asyncio
async def test_usage_summary_aggregates_logs(client, db_session):
    create = await client.post("/v1/projects", json={"name": "With Usage"})
    project_id = create.json()["id"]

    db_session.add_all(
        [
            UsageLog(
                project_id=project_id,
                provider="openai",
                model="gpt-4o",
                tokens_input=100,
                tokens_output=50,
                cost_usd=0.01,
                status="success",
            ),
            UsageLog(
                project_id=project_id,
                provider="anthropic",
                model="claude-3-5-sonnet",
                tokens_input=200,
                tokens_output=100,
                cost_usd=0.02,
                status="success",
            ),
        ]
    )
    await db_session.commit()

    response = await client.get(f"/v1/projects/{project_id}/usage")
    assert response.status_code == 200
    body = response.json()
    assert round(body["total_cost_usd"], 2) == 0.03
    assert body["total_tokens"] == 450
    assert {m["model"] for m in body["by_model"]} == {"gpt-4o", "claude-3-5-sonnet"}
    assert {p["provider"] for p in body["by_provider"]} == {"openai", "anthropic"}


@pytest.mark.asyncio
async def test_usage_summary_for_project_not_owned_returns_404(client):
    response = await client.get("/v1/projects/00000000-0000-0000-0000-000000000099/usage")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_usage_logs_pagination_and_filters(client, db_session):
    create = await client.post("/v1/projects", json={"name": "Logs"})
    project_id = create.json()["id"]

    db_session.add_all(
        [
            UsageLog(
                project_id=project_id,
                provider="openai",
                model="gpt-4o",
                tokens_input=10,
                tokens_output=10,
                cost_usd=0.001,
                status="success",
            ),
            UsageLog(
                project_id=project_id,
                provider="openai",
                model="gpt-4o-mini",
                tokens_input=10,
                tokens_output=10,
                cost_usd=0.0001,
                status="error",
                error_code="rate_limit",
            ),
        ]
    )
    await db_session.commit()

    all_logs = await client.get(f"/v1/projects/{project_id}/usage/logs")
    assert all_logs.status_code == 200
    assert all_logs.json()["total"] == 2
    assert all_logs.json()["page"] == 1
    assert all_logs.json()["per_page"] == 100

    only_errors = await client.get(f"/v1/projects/{project_id}/usage/logs", params={"status": "error"})
    assert only_errors.json()["total"] == 1
    assert only_errors.json()["logs"][0]["status"] == "error"

    only_model = await client.get(f"/v1/projects/{project_id}/usage/logs", params={"model": "gpt-4o"})
    assert only_model.json()["total"] == 1
    assert only_model.json()["logs"][0]["model"] == "gpt-4o"


@pytest.mark.asyncio
async def test_usage_logs_for_project_not_owned_returns_404(client):
    response = await client.get("/v1/projects/00000000-0000-0000-0000-000000000099/usage/logs")
    assert response.status_code == 404
