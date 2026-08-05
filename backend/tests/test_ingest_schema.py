import pytest
from pydantic import ValidationError

from app.schemas.usage import UsageLogIngestRequest


def test_valid_payload_parses():
    req = UsageLogIngestRequest(
        api_key="pk_live_abcdefgh",
        provider="openai",
        model="gpt-4o",
        input_tokens=150,
        output_tokens=45,
        latency_ms=280,
    )
    assert req.provider == "openai"
    assert req.status == "success"
    assert req.timestamp is not None


def test_provider_case_insensitive():
    req = UsageLogIngestRequest(
        api_key="pk_live_abcdefgh",
        provider="OpenAI",
        model="gpt-4o",
        input_tokens=1,
        output_tokens=1,
    )
    assert req.provider == "openai"


def test_invalid_provider_rejected():
    with pytest.raises(ValidationError):
        UsageLogIngestRequest(
            api_key="pk_live_abcdefgh",
            provider="fake-provider",
            model="gpt-4o",
            input_tokens=1,
            output_tokens=1,
        )


def test_negative_tokens_rejected():
    with pytest.raises(ValidationError):
        UsageLogIngestRequest(
            api_key="pk_live_abcdefgh",
            provider="openai",
            model="gpt-4o",
            input_tokens=-5,
            output_tokens=1,
        )


def test_short_api_key_rejected():
    with pytest.raises(ValidationError):
        UsageLogIngestRequest(
            api_key="short",
            provider="openai",
            model="gpt-4o",
            input_tokens=1,
            output_tokens=1,
        )


def test_invalid_status_rejected():
    with pytest.raises(ValidationError):
        UsageLogIngestRequest(
            api_key="pk_live_abcdefgh",
            provider="openai",
            model="gpt-4o",
            input_tokens=1,
            output_tokens=1,
            status="pending",
        )
