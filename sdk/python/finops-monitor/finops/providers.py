from __future__ import annotations

from typing import Any, Protocol

from finops.exceptions import FinopsConfigError

MODEL_PREFIX_TO_PROVIDER: dict[str, str] = {
    "gpt-": "openai",
    "o1-": "openai",
    "claude-": "anthropic",
    "gemini-": "google",
    "deepseek-": "deepseek",
}


def detect_provider(model: str) -> str:
    for prefix, provider in MODEL_PREFIX_TO_PROVIDER.items():
        if model.startswith(prefix):
            return provider
    raise FinopsConfigError(
        f"Could not infer provider from model '{model}'. "
        f"Pass provider=... explicitly or use a recognized model prefix ({list(MODEL_PREFIX_TO_PROVIDER)})."
    )


class UsageResult(Protocol):
    input_tokens: int
    output_tokens: int


def _lazy_import(module_name: str, package_hint: str):
    try:
        import importlib

        return importlib.import_module(module_name)
    except ImportError as exc:
        raise FinopsConfigError(
            f"The '{package_hint}' package is required to call this provider. Install it with: pip install {package_hint}"
        ) from exc


def build_provider_client(provider: str) -> Any:
    """Lazily constructs the underlying provider SDK client, reading its
    native API key from that provider's own env var (e.g. OPENAI_API_KEY).
    Only imported when actually needed — finops-monitor has zero required deps.
    """
    if provider == "openai":
        openai = _lazy_import("openai", "openai")
        return openai.OpenAI()
    if provider == "anthropic":
        anthropic = _lazy_import("anthropic", "anthropic")
        return anthropic.Anthropic()
    if provider == "google":
        genai = _lazy_import("google.generativeai", "google-generativeai")
        return genai
    raise FinopsConfigError(f"No built-in wrapper for provider '{provider}'")


def call_openai(client: Any, model: str, messages: list[dict], **kwargs: Any) -> tuple[Any, int, int]:
    response = client.chat.completions.create(model=model, messages=messages, **kwargs)
    usage = response.usage
    return response, usage.prompt_tokens, usage.completion_tokens


def call_anthropic(client: Any, model: str, messages: list[dict], **kwargs: Any) -> tuple[Any, int, int]:
    kwargs.setdefault("max_tokens", 1024)
    response = client.messages.create(model=model, messages=messages, **kwargs)
    usage = response.usage
    return response, usage.input_tokens, usage.output_tokens


def call_google(client: Any, model: str, messages: list[dict], **kwargs: Any) -> tuple[Any, int, int]:
    # Gemini's SDK takes a single prompt rather than an OpenAI-style message
    # list; concatenating user/assistant turns is a pragmatic MVP mapping.
    prompt = "\n".join(f"{m.get('role', 'user')}: {m['content']}" for m in messages)
    generative_model = client.GenerativeModel(model)
    response = generative_model.generate_content(prompt, **kwargs)
    usage = getattr(response, "usage_metadata", None)
    input_tokens = getattr(usage, "prompt_token_count", 0) if usage else 0
    output_tokens = getattr(usage, "candidates_token_count", 0) if usage else 0
    return response, input_tokens, output_tokens


PROVIDER_CALLERS = {
    "openai": call_openai,
    "anthropic": call_anthropic,
    "google": call_google,
}
