"""Router-level alert tests -- config (webhook URLs, bot tokens) must never
land in Postgres as plaintext. No router tests existed for alert CRUD
before this; test_alerts.py only covered AlertDispatcher directly."""

from unittest.mock import AsyncMock, patch

import pytest
from sqlalchemy import select

from app.models.database import Alert


@pytest.mark.asyncio
async def test_create_alert_stores_encrypted_config(client, db_session):
    project = await client.post("/v1/projects", json={"name": "P"})
    project_id = project.json()["id"]

    webhook_url = "https://discord.com/api/webhooks/123456/super-secret-token"
    response = await client.post(
        f"/v1/projects/{project_id}/alerts",
        json={"name": "Budget", "threshold_usd": 100, "channel": "discord", "config": {"webhook_url": webhook_url}},
    )
    assert response.status_code == 201
    alert_id = response.json()["id"]

    # Read the raw row directly -- bypasses AlertOut (which doesn't expose
    # config anyway) to check what's actually sitting in the database.
    result = await db_session.execute(select(Alert).where(Alert.id == alert_id))
    db_alert = result.scalar_one()

    assert set(db_alert.config.keys()) == {"_enc"}
    assert webhook_url not in str(db_alert.config)


@pytest.mark.asyncio
async def test_update_alert_config_stays_encrypted(client, db_session):
    project = await client.post("/v1/projects", json={"name": "P"})
    project_id = project.json()["id"]
    create = await client.post(
        f"/v1/projects/{project_id}/alerts",
        json={"name": "Budget", "threshold_usd": 100, "channel": "discord", "config": {"webhook_url": "https://a"}},
    )
    alert_id = create.json()["id"]

    new_webhook = "https://discord.com/api/webhooks/999/rotated-secret"
    response = await client.patch(
        f"/v1/projects/{project_id}/alerts/{alert_id}",
        json={"config": {"webhook_url": new_webhook}},
    )
    assert response.status_code == 200

    result = await db_session.execute(select(Alert).where(Alert.id == alert_id))
    db_alert = result.scalar_one()
    assert set(db_alert.config.keys()) == {"_enc"}
    assert new_webhook not in str(db_alert.config)


@pytest.mark.asyncio
async def test_test_alert_decrypts_config_before_dispatch(client):
    """The /test endpoint has to read the same encrypted config back and
    successfully hand a real webhook_url to the dispatcher -- proves
    encrypt/decrypt round-trips through the actual create -> test path,
    not just the unit-level helpers."""
    project = await client.post("/v1/projects", json={"name": "P"})
    project_id = project.json()["id"]

    webhook_url = "https://discord.com/api/webhooks/123456/super-secret-token"
    create = await client.post(
        f"/v1/projects/{project_id}/alerts",
        json={"name": "Budget", "threshold_usd": 100, "channel": "discord", "config": {"webhook_url": webhook_url}},
    )
    alert_id = create.json()["id"]

    with patch("app.services.alerts.AlertDispatcher.send_discord_alert", new=AsyncMock(return_value=True)) as mocked:
        response = await client.post(f"/v1/projects/{project_id}/alerts/{alert_id}/test")

    assert response.status_code == 200
    assert response.json()["status"] == "sent"
    mocked.assert_awaited_once()
    # First positional arg to send_discord_alert is the webhook_url -- must
    # be the real decrypted value, not the {"_enc": ...} wrapper.
    assert mocked.await_args.args[0] == webhook_url
