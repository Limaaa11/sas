from unittest.mock import MagicMock

import pytest

from finops import FinopsClient


class _FakeUsage:
    def __init__(self, prompt_tokens, completion_tokens):
        self.prompt_tokens = prompt_tokens
        self.completion_tokens = completion_tokens


class _FakeResponse:
    def __init__(self, usage):
        self.usage = usage
        self.choices = [{"message": {"content": "Hello!"}}]


class _FakeOpenAIClient:
    def __init__(self, response=None, error=None):
        self._response = response
        self._error = error
        self.chat = self
        self.completions = self
        self.calls = []

    def create(self, model, messages, **kwargs):
        self.calls.append({"model": model, "messages": messages, **kwargs})
        if self._error:
            raise self._error
        return self._response


@pytest.fixture
def client(tmp_path):
    c = FinopsClient(api_key="pk_live_test", queue_db_path=str(tmp_path / "queue.db"))
    c._telemetry.send = MagicMock()
    yield c
    c.close()


def test_three_line_usage_returns_provider_response(client):
    fake_response = _FakeResponse(_FakeUsage(prompt_tokens=150, completion_tokens=45))
    client._provider_clients["openai"] = _FakeOpenAIClient(response=fake_response)

    response = client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": "hi"}])

    assert response is fake_response


def test_successful_call_sends_telemetry_event(client):
    fake_response = _FakeResponse(_FakeUsage(prompt_tokens=150, completion_tokens=45))
    client._provider_clients["openai"] = _FakeOpenAIClient(response=fake_response)

    client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": "hi"}])

    client._telemetry.send.assert_called_once()
    event = client._telemetry.send.call_args[0][0]
    assert event.provider == "openai"
    assert event.model == "gpt-4o"
    assert event.input_tokens == 150
    assert event.output_tokens == 45
    assert event.status == "success"


def test_provider_error_propagates_and_sends_error_event(client):
    client._provider_clients["openai"] = _FakeOpenAIClient(error=RuntimeError("rate limited"))

    with pytest.raises(RuntimeError, match="rate limited"):
        client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": "hi"}])

    client._telemetry.send.assert_called_once()
    event = client._telemetry.send.call_args[0][0]
    assert event.status == "error"
    assert event.error_code == "RuntimeError"


def test_explicit_provider_overrides_detection(client):
    fake_response = _FakeResponse(_FakeUsage(prompt_tokens=10, completion_tokens=5))
    client._provider_clients["openai"] = _FakeOpenAIClient(response=fake_response)

    # Model name doesn't match any known prefix, but explicit provider= still works.
    client.chat.completions.create(model="custom-finetune-v1", messages=[{"role": "user", "content": "hi"}], provider="openai")

    event = client._telemetry.send.call_args[0][0]
    assert event.provider == "openai"


def test_missing_api_key_raises_config_error(monkeypatch):
    monkeypatch.delenv("FINOPS_API_KEY", raising=False)
    from finops.exceptions import FinopsConfigError

    with pytest.raises(FinopsConfigError):
        FinopsClient()


def test_disabled_client_still_returns_llm_response(tmp_path):
    """Graceful degradation: if FinOps telemetry is disabled/down, the LLM call succeeds regardless."""
    client = FinopsClient(disabled=True, queue_db_path=str(tmp_path / "queue.db"))
    fake_response = _FakeResponse(_FakeUsage(prompt_tokens=10, completion_tokens=5))
    client._provider_clients["openai"] = _FakeOpenAIClient(response=fake_response)

    response = client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": "hi"}])

    assert response is fake_response
    client.close()


def test_context_manager_closes_client(tmp_path):
    with FinopsClient(api_key="pk_live_test", queue_db_path=str(tmp_path / "queue.db")) as client:
        assert client.pending_telemetry_count() == 0
