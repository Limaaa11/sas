# Architecture

## Call Flow

```
client.chat.completions.create(model="gpt-4o", messages=[...])
            │
            ▼
   detect_provider(model)  ──────►  "openai"
            │
            ▼
   build_provider_client("openai")   (lazy: imports `openai`, reads OPENAI_API_KEY)
            │
            ▼
   caller = call_openai(client, model, messages)
            │
            ├──► provider_client.chat.completions.create(...)   [BLOCKING — this is the real LLM call]
            │
            ▼
   response, input_tokens, output_tokens
            │
            ├──► return response to caller IMMEDIATELY
            │
            └──► telemetry.send(event)   [fire-and-forget, background thread]
                        │
                        ▼
                 ThreadPoolExecutor.submit(_send_or_queue)
                        │
              ┌─────────┴─────────┐
              ▼                   ▼
          POST succeeds      POST fails (timeout/down)
              │                   │
              ▼                   ▼
            done          push to LocalQueue (SQLite)
                                  │
                                  ▼
                    background retry thread (every 30s)
                    flush_queue() drains the SQLite queue
```

## Design Decisions

### Why wrap the provider client instead of proxying HTTP?

Two approaches exist for LLM cost tracking: (1) a network proxy the app
points its `base_url` at, or (2) a client-side wrapper. We chose the
wrapper because it requires zero infrastructure changes (no proxy to
deploy/monitor) and degrades to "exactly like not using FinOps at all" if
our service is ever down — there's no proxy in the request's critical path.

### Why is telemetry always fire-and-forget?

The core promise of this SDK is: **using it must never make your app slower
or less reliable than not using it.** The LLM call itself is synchronous and
blocking (that's unavoidable — the caller is waiting on a response), but
everything after we have that response — measuring cost, sending it to
FinOps — happens on a background thread and is never allowed to raise back
into the caller's code path.

### Why SQLite for the local queue instead of an in-memory list?

An in-memory queue is lost if the process crashes or restarts, which is
exactly the scenario ("FinOps API down, need to retry later") this queue
exists for. SQLite is stdlib (`sqlite3`), requires no server, and gives us
durable writes without adding a dependency.

### Why does a failed LLM call still get its own telemetry event?

`usage_logs.status = 'error'` lets the dashboard surface error rates per
model/provider, not just cost. A 500 from OpenAI is still useful FinOps
signal (e.g. "we're burning latency budget on retries against a flaky
provider").

### Why does `call_google` join messages into a single string?

The Gemini SDK's `generate_content()` doesn't share OpenAI's
`[{role, content}]` message-list shape. For MVP we concatenate turns into a
single prompt (`"user: ...\nassistant: ..."`). This is a known simplification
— multi-turn Gemini chats with the native `ChatSession` API are out of scope
for v0.1 and tracked for a follow-up.

## Threading Model

- `TelemetryClient` owns a `ThreadPoolExecutor(max_workers=2)` for outbound
  `send()` calls, and one dedicated daemon thread for the 30-second retry
  loop (`flush_queue()`).
- All three threads are daemon/background — they never block process exit.
  Call `client.close()` for a clean shutdown (drains the executor, joins the
  retry thread) in long-running services or tests.
- `LocalQueue` guards every SQLite operation with a `threading.Lock` since
  multiple executor workers could theoretically write concurrently.

## Extending to a New Provider

1. Add the prefix → provider mapping in `providers.MODEL_PREFIX_TO_PROVIDER`.
2. Add a `build_provider_client()` branch that lazily imports the SDK.
3. Add a `call_<provider>(client, model, messages, **kwargs) -> (response, input_tokens, output_tokens)` function.
4. Register it in `providers.PROVIDER_CALLERS`.

No changes to `FinopsClient` itself are needed — the dispatch is table-driven.
