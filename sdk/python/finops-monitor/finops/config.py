from __future__ import annotations

import os
from dataclasses import dataclass

from finops.exceptions import FinopsConfigError

DEFAULT_API_URL = "https://api.finops.app"
ENV_API_KEY = "FINOPS_API_KEY"
ENV_API_URL = "FINOPS_API_URL"


@dataclass(frozen=True)
class FinopsConfig:
    api_key: str
    api_url: str
    timeout_seconds: float = 2.0
    queue_db_path: str | None = None
    disabled: bool = False

    @classmethod
    def resolve(
        cls,
        api_key: str | None,
        api_url: str | None,
        timeout_seconds: float,
        queue_db_path: str | None,
        disabled: bool,
    ) -> "FinopsConfig":
        resolved_key = api_key or os.environ.get(ENV_API_KEY)
        if not resolved_key and not disabled:
            raise FinopsConfigError(
                f"Missing FinOps API key. Pass api_key=... or set the {ENV_API_KEY} env var."
            )
        resolved_url = api_url or os.environ.get(ENV_API_URL) or DEFAULT_API_URL
        return cls(
            api_key=resolved_key or "",
            api_url=resolved_url.rstrip("/"),
            timeout_seconds=timeout_seconds,
            queue_db_path=queue_db_path,
            disabled=disabled,
        )
