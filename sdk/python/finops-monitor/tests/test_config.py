import pytest

from finops.config import DEFAULT_API_URL, FinopsConfig
from finops.exceptions import FinopsConfigError


def test_resolve_with_explicit_api_key():
    config = FinopsConfig.resolve("pk_live_abc", None, 2.0, None, False)
    assert config.api_key == "pk_live_abc"
    assert config.api_url == DEFAULT_API_URL


def test_resolve_reads_env_var(monkeypatch):
    monkeypatch.setenv("FINOPS_API_KEY", "pk_live_from_env")
    config = FinopsConfig.resolve(None, None, 2.0, None, False)
    assert config.api_key == "pk_live_from_env"


def test_resolve_missing_key_raises(monkeypatch):
    monkeypatch.delenv("FINOPS_API_KEY", raising=False)
    with pytest.raises(FinopsConfigError):
        FinopsConfig.resolve(None, None, 2.0, None, False)


def test_resolve_disabled_skips_key_requirement(monkeypatch):
    monkeypatch.delenv("FINOPS_API_KEY", raising=False)
    config = FinopsConfig.resolve(None, None, 2.0, None, True)
    assert config.disabled is True


def test_resolve_custom_api_url(monkeypatch):
    monkeypatch.setenv("FINOPS_API_URL", "https://staging.finops.app")
    config = FinopsConfig.resolve("pk_live_abc", None, 2.0, None, False)
    assert config.api_url == "https://staging.finops.app"


def test_explicit_api_url_wins_over_env(monkeypatch):
    monkeypatch.setenv("FINOPS_API_URL", "https://staging.finops.app")
    config = FinopsConfig.resolve("pk_live_abc", "https://custom.example.com/", 2.0, None, False)
    assert config.api_url == "https://custom.example.com"  # trailing slash stripped
