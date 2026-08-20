from __future__ import annotations

import os
from dataclasses import dataclass

from finops.exceptions import FinopsConfigError

DEFAULT_API_URL = "https://llm-guard-api.fly.dev"
ENV_API_KEY = "FINOPS_API_KEY"
ENV_API_URL = "FINOPS_API_URL"
ENV_HMAC_SECRET = "FINOPS_HMAC_SECRET"


@dataclass(frozen=True)
class FinopsConfig:
    api_key: str
    api_url: str
    timeout_seconds: float = 2.0
    queue_db_path: str | None = None
    disabled: bool = False
    # Returned once alongside the api_key when the key is created (dashboard
    # Settings -> API Keys). Optional for keys minted before request signing
    # existed -- without it, events send unsigned and the backend
    # grandfathers them through. New keys should always set this.
    hmac_secret: str | None = None

    @classmethod
    def resolve(
        cls,
        api_key: str | None,
        api_url: str | None,
        timeout_seconds: float,
        queue_db_path: str | None,
        disabled: bool,
        hmac_secret: str | None = None,
    ) -> "FinopsConfig":
        resolved_key = api_key or os.environ.get(ENV_API_KEY)
        if not resolved_key and not disabled:
            raise FinopsConfigError(
                f"Missing FinOps API key. Pass api_key=... or set the {ENV_API_KEY} env var."
            )
        resolved_url = api_url or os.environ.get(ENV_API_URL) or DEFAULT_API_URL
        resolved_hmac_secret = hmac_secret or os.environ.get(ENV_HMAC_SECRET)
        return cls(
            api_key=resolved_key or "",
            api_url=resolved_url.rstrip("/"),
            timeout_seconds=timeout_seconds,
            queue_db_path=queue_db_path,
            disabled=disabled,
            hmac_secret=resolved_hmac_secret,
        )
