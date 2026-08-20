# finops-monitor

**Know what you're spending on LLMs. In 3 lines of code.**

`finops-monitor` is the Python SDK for [LLM-Guard](https://sas-steel.vercel.app) — a lightweight
cost tracker for OpenAI, Anthropic, and Google Gemini API calls. It wraps your
existing provider client, measures cost/latency/tokens on every call, and
ships that telemetry to your FinOps dashboard in the background.

## Install

```bash
pip install finops-monitor

# Plus whichever provider SDK(s) you actually use:
pip install openai            # for GPT models
pip install anthropic         # for Claude models
pip install google-generativeai  # for Gemini models
```

## Quick Start

Create a project at [the dashboard](https://sas-steel.vercel.app), then grab an
API key from **Settings → API Keys** (shown once, along with an optional
signing secret):

```python
from finops import FinopsClient

client = FinopsClient(api_key="pk_live_xxx")
response = client.chat.completions.create(
    model="gpt-4o",
    messages=[{"role": "user", "content": "Hello!"}],
)
# Cost, tokens, and latency are logged to your dashboard automatically.
```

That's it. `FinopsClient` builds an OpenAI/Anthropic/Google client for you
under the hood (reading `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` /
`GOOGLE_API_KEY` from the environment, same as those SDKs normally do) and
picks the right one based on the `model` name.

## Configuration

```python
# Explicit config
client = FinopsClient(
    api_key="pk_live_xxx",        # or set FINOPS_API_KEY env var
    hmac_secret="...",            # or set FINOPS_HMAC_SECRET env var
    api_url="https://llm-guard-api.fly.dev",  # or set FINOPS_API_URL env var
    timeout_seconds=2.0,          # ingest HTTP timeout
)
```

| Env var | Purpose |
|---|---|
| `FINOPS_API_KEY` | Your LLM-Guard project API key |
| `FINOPS_HMAC_SECRET` | Signs each request so a tampered payload is rejected. Issued alongside the API key; optional, but keys issued with one **must** send it |
| `FINOPS_API_URL` | Override the ingest endpoint (default `https://llm-guard-api.fly.dev`) |

## Troubleshooting

**Dashboard stays empty?** Telemetry never raises into your app, so a
misconfiguration can't crash anything — but it does log. Turn on logging to
see why events aren't landing:

```python
import logging
logging.basicConfig(level=logging.WARNING)  # the SDK logs under the "finops" logger
```

A `401` means the `api_key` is wrong, or the key was issued with a signing
secret and `hmac_secret` is missing/mismatched. Anything else (network
errors, `5xx`) is treated as transient: the event is queued locally and
retried automatically.

## Supported Providers

Provider is auto-detected from the model name prefix:

| Prefix | Provider |
|---|---|
| `gpt-`, `o1-` | OpenAI |
| `claude-` | Anthropic |
| `gemini-` | Google |

Override detection explicitly if needed:

```python
client.chat.completions.create(model="my-custom-deployment", provider="openai", messages=[...])
```

## Bring Your Own Client

Already have a configured OpenAI client (custom `base_url`, Azure, proxies)?
Pass it in directly instead of letting `FinopsClient` build one:

```python
from openai import OpenAI

my_client = OpenAI(base_url="https://my-proxy.internal/v1")
client = FinopsClient(api_key="pk_live_xxx", provider_clients={"openai": my_client})
```

## Reliability

- **Non-blocking**: telemetry is sent on a background thread. Your LLM call's
  latency is never affected by the FinOps API's latency.
- **Never breaks your app**: if the FinOps API is unreachable, the LLM call
  still succeeds — the SDK just queues the usage event locally (SQLite, at
  `~/.finops/queue.db`) and retries it every 30 seconds in the background.
- **Zero required dependencies**: the core SDK only uses the Python standard
  library. `openai` / `anthropic` / `google-generativeai` are optional —
  install whichever ones you actually call.

```python
client.pending_telemetry_count()  # events waiting to be delivered
client.flush()                    # force an immediate retry
```

## Disabling Telemetry (e.g. in tests)

```python
client = FinopsClient(disabled=True)
```

## See Also

- [ARCHITECTURE.md](./ARCHITECTURE.md) — how the send/queue/retry pipeline works
- [LLM-Guard Dashboard](https://sas-steel.vercel.app) — view your usage
