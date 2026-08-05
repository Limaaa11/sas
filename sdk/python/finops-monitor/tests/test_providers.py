import pytest

from finops.exceptions import FinopsConfigError
from finops.providers import call_anthropic, call_google, call_openai, detect_provider


def test_detect_provider_openai():
    assert detect_provider("gpt-4o") == "openai"
    assert detect_provider("o1-preview") == "openai"


def test_detect_provider_anthropic():
    assert detect_provider("claude-3-5-sonnet-20241022") == "anthropic"


def test_detect_provider_google():
    assert detect_provider("gemini-1.5-pro") == "google"


def test_detect_provider_unknown_raises():
    with pytest.raises(FinopsConfigError):
        detect_provider("some-random-model")


class _FakeUsage:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


class _FakeResponse:
    def __init__(self, usage):
        self.usage = usage


class _FakeOpenAIClient:
    def __init__(self, response):
        self._response = response
        self.chat = self
        self.completions = self

    def create(self, model, messages, **kwargs):
        self.last_call = {"model": model, "messages": messages, **kwargs}
        return self._response


def test_call_openai_extracts_usage():
    response = _FakeResponse(_FakeUsage(prompt_tokens=150, completion_tokens=45))
    client = _FakeOpenAIClient(response)
    result, input_tokens, output_tokens = call_openai(client, "gpt-4o", [{"role": "user", "content": "hi"}])
    assert result is response
    assert input_tokens == 150
    assert output_tokens == 45


class _FakeAnthropicClient:
    def __init__(self, response):
        self._response = response
        self.messages = self

    def create(self, model, messages, **kwargs):
        self.last_call = {"model": model, "messages": messages, **kwargs}
        return self._response


def test_call_anthropic_extracts_usage_and_defaults_max_tokens():
    response = _FakeResponse(_FakeUsage(input_tokens=200, output_tokens=120))
    client = _FakeAnthropicClient(response)
    result, input_tokens, output_tokens = call_anthropic(client, "claude-3-5-sonnet", [{"role": "user", "content": "hi"}])
    assert input_tokens == 200
    assert output_tokens == 120
    assert client.last_call["max_tokens"] == 1024


class _FakeUsageMetadata:
    def __init__(self, prompt_token_count, candidates_token_count):
        self.prompt_token_count = prompt_token_count
        self.candidates_token_count = candidates_token_count


class _FakeGeminiResponse:
    def __init__(self, usage_metadata):
        self.usage_metadata = usage_metadata


class _FakeGenerativeModel:
    def __init__(self, response):
        self._response = response

    def generate_content(self, prompt, **kwargs):
        self.last_prompt = prompt
        return self._response


class _FakeGoogleClient:
    def __init__(self, response):
        self._model = _FakeGenerativeModel(response)

    def GenerativeModel(self, model_name):
        return self._model


def test_call_google_extracts_usage():
    response = _FakeGeminiResponse(_FakeUsageMetadata(prompt_token_count=100, candidates_token_count=50))
    client = _FakeGoogleClient(response)
    result, input_tokens, output_tokens = call_google(client, "gemini-1.5-pro", [{"role": "user", "content": "hi"}])
    assert input_tokens == 100
    assert output_tokens == 50
