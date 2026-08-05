from __future__ import annotations


class FinopsError(Exception):
    """Base exception for finops-monitor. Never raised from the hot path of
    an LLM call — telemetry failures degrade gracefully instead."""


class FinopsConfigError(FinopsError):
    """Raised at client construction time for missing/invalid configuration."""
