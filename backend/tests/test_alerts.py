from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from app.services.alerts import AlertDispatcher


def _make_dispatcher_with_mock_client(responses: list) -> AlertDispatcher:
    """responses: list of exceptions or None (None = success)."""
    mock_client = MagicMock()
    call_count = {"n": 0}

    async def fake_post(url, json):
        result = responses[min(call_count["n"], len(responses) - 1)]
        call_count["n"] += 1
        if isinstance(result, Exception):
            raise result
        response = httpx.Response(200, request=httpx.Request("POST", url))
        return response

    mock_client.post = AsyncMock(side_effect=fake_post)
    dispatcher = AlertDispatcher(http_client=mock_client)
    return dispatcher


@pytest.mark.asyncio
async def test_discord_alert_success():
    dispatcher = _make_dispatcher_with_mock_client([None])
    result = await dispatcher.send_discord_alert("https://discord.com/api/webhooks/fake", "My App", 450.0, 500.0)
    assert result is True


@pytest.mark.asyncio
async def test_telegram_alert_success():
    dispatcher = _make_dispatcher_with_mock_client([None])
    result = await dispatcher.send_telegram_alert("bot-token", "chat-id", "My App", 450.0, 500.0)
    assert result is True


@pytest.mark.asyncio
async def test_dispatch_alert_routes_to_discord():
    dispatcher = _make_dispatcher_with_mock_client([None])
    rule = {"channel": "discord", "webhook_url": "https://discord.com/api/webhooks/fake"}
    project_data = {"name": "My App", "current_spend": 450.0, "budget": 500.0}
    result = await dispatcher.dispatch_alert(rule, project_data)
    assert result is True


@pytest.mark.asyncio
async def test_dispatch_alert_unsupported_channel_returns_false():
    dispatcher = _make_dispatcher_with_mock_client([None])
    rule = {"channel": "carrier_pigeon"}
    project_data = {"name": "My App", "current_spend": 450.0, "budget": 500.0}
    result = await dispatcher.dispatch_alert(rule, project_data)
    assert result is False


@pytest.mark.asyncio
async def test_dispatch_alert_missing_config_returns_false():
    dispatcher = _make_dispatcher_with_mock_client([None])
    rule = {"channel": "discord"}  # missing webhook_url
    project_data = {"name": "My App", "current_spend": 450.0, "budget": 500.0}
    result = await dispatcher.dispatch_alert(rule, project_data)
    assert result is False


@pytest.mark.asyncio
async def test_discord_failure_does_not_raise():
    dispatcher = _make_dispatcher_with_mock_client([httpx.TransportError("connection refused")] * 3)
    result = await dispatcher.send_discord_alert("https://discord.com/api/webhooks/fake", "My App", 450.0, 500.0)
    assert result is False


@pytest.mark.asyncio
async def test_retry_succeeds_on_second_attempt():
    dispatcher = _make_dispatcher_with_mock_client([httpx.TransportError("flaky"), None])
    result = await dispatcher.send_discord_alert("https://discord.com/api/webhooks/fake", "My App", 450.0, 500.0)
    assert result is True


@pytest.mark.asyncio
async def test_slack_alert_uses_slack_message_schema():
    """Slack rejects the generic webhook body with 400 invalid_payload --
    it needs `text`/`blocks`, not {"event": ..., "project_name": ...}."""
    dispatcher = _make_dispatcher_with_mock_client([None])
    result = await dispatcher.send_slack_alert("https://hooks.slack.com/services/fake", "My App", 450.0, 500.0)

    assert result is True
    sent_payload = dispatcher._client.post.await_args.kwargs["json"]
    assert "text" in sent_payload
    assert "blocks" in sent_payload
    assert "event" not in sent_payload


@pytest.mark.asyncio
async def test_dispatch_alert_routes_slack_to_slack_formatter():
    dispatcher = _make_dispatcher_with_mock_client([None])
    result = await dispatcher.dispatch_alert(
        {"channel": "slack", "webhook_url": "https://hooks.slack.com/services/fake"},
        {"name": "My App", "current_spend": 450.0, "budget": 500.0},
    )

    assert result is True
    assert "text" in dispatcher._client.post.await_args.kwargs["json"]


@pytest.mark.asyncio
async def test_email_channel_reports_failure_rather_than_silent_success():
    """No email delivery path exists yet; it must not report success."""
    dispatcher = _make_dispatcher_with_mock_client([None])
    result = await dispatcher.dispatch_alert(
        {"channel": "email", "to": "user@example.com"},
        {"name": "My App", "current_spend": 450.0, "budget": 500.0},
    )
    assert result is False
