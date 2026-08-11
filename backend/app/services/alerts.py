"""AlertDispatcher: sends budget alert notifications to Discord, Telegram,
Slack, generic webhooks, and email.

Failure in one channel never raises to the caller — dispatch_alert always
returns a bool so a bad Slack webhook doesn't prevent other alerts firing.
"""

import asyncio
from typing import Any

import httpx

from app.utils.logger import get_logger

logger = get_logger(__name__)

MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = 1.5


class AlertDispatcher:
    def __init__(self, http_client: httpx.AsyncClient | None = None):
        self._client = http_client
        self._owns_client = http_client is None

    async def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=10.0)
        return self._client

    async def aclose(self) -> None:
        if self._owns_client and self._client is not None:
            await self._client.aclose()

    async def _post_with_retry(self, url: str, json: dict[str, Any]) -> bool:
        client = await self._get_client()
        last_error: Exception | None = None

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = await client.post(url, json=json)
                response.raise_for_status()
                return True
            except (httpx.TimeoutException, httpx.TransportError, httpx.HTTPStatusError) as exc:
                last_error = exc
                is_last_attempt = attempt == MAX_RETRIES
                logger.warning(
                    "alert_delivery_retry",
                    url=url,
                    attempt=attempt,
                    error=str(exc),
                    final=is_last_attempt,
                )
                if not is_last_attempt:
                    await asyncio.sleep(RETRY_BACKOFF_SECONDS * attempt)

        logger.error("alert_delivery_failed", url=url, error=str(last_error))
        return False

    async def send_discord_alert(
        self, webhook_url: str, project_name: str, current_spend: float, budget: float
    ) -> bool:
        percentage = (current_spend / budget * 100) if budget else 0
        color = 0xE74C3C if percentage >= 100 else 0xF39C12  # red if over, orange if warning

        payload = {
            "embeds": [
                {
                    "title": "⚠️ Budget Alert",
                    "description": f"**{project_name}** has reached **${current_spend:.2f}** of its **${budget:.2f}** monthly budget.",
                    "color": color,
                    "fields": [
                        {"name": "Current Spend", "value": f"${current_spend:.2f}", "inline": True},
                        {"name": "Budget", "value": f"${budget:.2f}", "inline": True},
                        {"name": "Usage", "value": f"{percentage:.1f}%", "inline": True},
                    ],
                }
            ]
        }
        success = await self._post_with_retry(webhook_url, payload)
        logger.info("discord_alert_sent", project_name=project_name, success=success)
        return success

    async def send_telegram_alert(
        self, bot_token: str, chat_id: str, project_name: str, current_spend: float, budget: float
    ) -> bool:
        percentage = (current_spend / budget * 100) if budget else 0
        text = (
            f"⚠️ *Budget Alert*\n\n"
            f"Project: *{project_name}*\n"
            f"Spend: `${current_spend:.2f}` / `${budget:.2f}` ({percentage:.1f}%)\n\n"
            f"[View Dashboard](https://finops.app/dashboard)"
        )
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {"chat_id": chat_id, "text": text, "parse_mode": "Markdown"}

        success = await self._post_with_retry(url, payload)
        logger.info("telegram_alert_sent", project_name=project_name, success=success)
        return success

    async def send_slack_alert(self, webhook_url: str, project_name: str, current_spend: float, budget: float) -> bool:
        """Slack incoming webhooks only accept their own message schema --
        posting the generic webhook payload gets rejected with 400
        invalid_payload, so this needs its own formatting."""
        percentage = (current_spend / budget * 100) if budget else 0
        payload = {
            "text": f":warning: *Budget Alert* — {project_name}",
            "blocks": [
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": (
                            f":warning: *Budget Alert*\n"
                            f"*{project_name}* has reached *${current_spend:.2f}* of its "
                            f"*${budget:.2f}* monthly budget ({percentage:.1f}%)."
                        ),
                    },
                }
            ],
        }
        success = await self._post_with_retry(webhook_url, payload)
        logger.info("slack_alert_sent", project_name=project_name, success=success)
        return success

    async def send_webhook_alert(
        self, webhook_url: str, project_name: str, current_spend: float, budget: float
    ) -> bool:
        payload = {
            "event": "budget_alert",
            "project_name": project_name,
            "current_spend": current_spend,
            "budget": budget,
            "percentage": (current_spend / budget * 100) if budget else 0,
        }
        success = await self._post_with_retry(webhook_url, payload)
        logger.info("webhook_alert_sent", project_name=project_name, success=success)
        return success

    async def dispatch_alert(self, rule: dict[str, Any], project_data: dict[str, Any]) -> bool:
        """Routes to the correct channel implementation based on rule['channel'].

        rule: {"channel": "discord"|"telegram"|"slack"|"webhook"|"email", ...config}
        project_data: {"name": str, "current_spend": float, "budget": float}
        """
        channel = rule.get("channel")
        name = project_data["name"]
        spend = project_data["current_spend"]
        budget = project_data["budget"]

        try:
            if channel == "discord":
                return await self.send_discord_alert(rule["webhook_url"], name, spend, budget)
            if channel == "telegram":
                return await self.send_telegram_alert(rule["bot_token"], rule["chat_id"], name, spend, budget)
            if channel == "slack":
                return await self.send_slack_alert(rule["webhook_url"], name, spend, budget)
            if channel == "webhook":
                return await self.send_webhook_alert(rule["webhook_url"], name, spend, budget)

            # 'email' is accepted by the schema but has no delivery path yet --
            # log it loudly rather than silently reporting success.
            logger.warning("alert_unsupported_channel", channel=channel)
            return False
        except KeyError as exc:
            logger.error("alert_missing_config", channel=channel, missing_key=str(exc))
            return False
