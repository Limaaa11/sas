from __future__ import annotations

import logging
import time
from typing import Any

from finops.config import FinopsConfig
from finops.exceptions import FinopsConfigError
from finops.providers import PROVIDER_CALLERS, build_provider_client, detect_provider
from finops.telemetry import TelemetryClient, TelemetryEvent

logger = logging.getLogger("finops")


class _Completions:
    def __init__(self, outer: "FinopsClient"):
        self._outer = outer

    def create(
        self,
        model: str,
        messages: list[dict[str, Any]],
        *,
        provider: str | None = None,
        request_id: str | None = None,
        **kwargs: Any,
    ) -> Any:
        return self._outer._create(model, messages, provider, request_id, **kwargs)


class _Chat:
    def __init__(self, outer: "FinopsClient"):
        self.completions = _Completions(outer)


class FinopsClient:
    """Drop-in cost tracker for LLM API calls.

    Usage::

        from finops import FinopsClient

        client = FinopsClient(api_key="pk_live_xxx")
        response = client.chat.completions.create(model="gpt-4o", messages=[...])

    The underlying provider client (OpenAI/Anthropic/Google) is built lazily
    on first use, reading its native API key from that provider's own env
    var (e.g. ``OPENAI_API_KEY``) — nothing extra to configure. Telemetry is
    sent on a background thread and never blocks or fails the LLM call: if
    the FinOps API is down, events queue locally and the response is
    returned exactly as if this client weren't wrapping the call at all.
    """

    def __init__(
        self,
        api_key: str | None = None,
        *,
        api_url: str | None = None,
        timeout_seconds: float = 2.0,
        queue_db_path: str | None = None,
        disabled: bool = False,
        hmac_secret: str | None = None,
        provider_clients: dict[str, Any] | None = None,
    ):
        self._config = FinopsConfig.resolve(
            api_key, api_url, timeout_seconds, queue_db_path, disabled, hmac_secret
        )
        self._telemetry = TelemetryClient(self._config)
        self._provider_clients: dict[str, Any] = dict(provider_clients or {})
        self.chat = _Chat(self)

    def _get_provider_client(self, provider: str) -> Any:
        if provider not in self._provider_clients:
            self._provider_clients[provider] = build_provider_client(provider)
        return self._provider_clients[provider]

    def _create(
        self,
        model: str,
        messages: list[dict[str, Any]],
        provider: str | None,
        request_id: str | None,
        **kwargs: Any,
    ) -> Any:
        resolved_provider = provider or detect_provider(model)
        caller = PROVIDER_CALLERS.get(resolved_provider)
        if caller is None:
            raise FinopsConfigError(f"No wrapper available for provider '{resolved_provider}'")

        provider_client = self._get_provider_client(resolved_provider)
        start = time.monotonic()

        try:
            response, input_tokens, output_tokens = caller(provider_client, model, messages, **kwargs)
        except Exception as exc:
            latency_ms = int((time.monotonic() - start) * 1000)
            self._telemetry.send(
                TelemetryEvent(
                    provider=resolved_provider,
                    model=model,
                    input_tokens=0,
                    output_tokens=0,
                    latency_ms=latency_ms,
                    status="error",
                    error_code=type(exc).__name__,
                    request_id=request_id,
                )
            )
            raise

        latency_ms = int((time.monotonic() - start) * 1000)
        self._telemetry.send(
            TelemetryEvent(
                provider=resolved_provider,
                model=model,
                input_tokens=input_tokens,
                output_tokens=output_tokens,
                latency_ms=latency_ms,
                status="success",
                request_id=request_id,
            )
        )
        return response

    def pending_telemetry_count(self) -> int:
        """Number of usage events queued locally, waiting to reach the FinOps API."""
        return self._telemetry.pending_count()

    def flush(self) -> None:
        """Force an immediate retry of any locally-queued events. Mostly useful in tests/scripts."""
        self._telemetry.flush_queue()

    def close(self) -> None:
        self._telemetry.close()

    def __enter__(self) -> "FinopsClient":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()
