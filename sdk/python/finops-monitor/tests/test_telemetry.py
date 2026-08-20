import logging
import time
import urllib.error
from unittest.mock import MagicMock, patch

import pytest

from finops.config import FinopsConfig
from finops.telemetry import LocalQueue, TelemetryClient, TelemetryEvent, _sign_payload


def test_local_queue_push_pop_delete(tmp_path):
    queue = LocalQueue(str(tmp_path / "queue.db"))
    assert queue.size() == 0

    queue.push({"model": "gpt-4o"})
    queue.push({"model": "claude-3-5-sonnet"})
    assert queue.size() == 2

    batch = queue.pop_batch()
    assert len(batch) == 2
    ids = [row_id for row_id, _ in batch]
    queue.delete(ids)
    assert queue.size() == 0


def test_local_queue_persists_across_instances(tmp_path):
    db_path = str(tmp_path / "queue.db")
    queue1 = LocalQueue(db_path)
    queue1.push({"model": "gpt-4o"})

    queue2 = LocalQueue(db_path)
    assert queue2.size() == 1


@pytest.fixture
def config(tmp_path):
    return FinopsConfig.resolve("pk_live_test", "http://localhost:9999", 0.5, str(tmp_path / "queue.db"), False)


def test_send_success_does_not_queue(config, monkeypatch):
    client = TelemetryClient(config)
    monkeypatch.setattr(client, "_post", lambda payload: None)

    event = TelemetryEvent(provider="openai", model="gpt-4o", input_tokens=150, output_tokens=45, latency_ms=280)
    client.send(event)

    client._executor.shutdown(wait=True)
    assert client.pending_count() == 0
    client.close(wait=False)


def test_send_failure_queues_locally(config, monkeypatch):
    client = TelemetryClient(config)

    def failing_post(payload):
        raise ConnectionError("API down")

    monkeypatch.setattr(client, "_post", failing_post)

    event = TelemetryEvent(provider="openai", model="gpt-4o", input_tokens=150, output_tokens=45, latency_ms=280)
    client.send(event)

    client._executor.shutdown(wait=True)
    assert client.pending_count() == 1
    client.close(wait=False)


def test_flush_queue_retries_and_clears_on_success(config, monkeypatch):
    client = TelemetryClient(config)

    call_log = {"n": 0}

    def flaky_post(payload):
        call_log["n"] += 1
        if call_log["n"] == 1:
            raise ConnectionError("API down")

    monkeypatch.setattr(client, "_post", flaky_post)

    event = TelemetryEvent(provider="openai", model="gpt-4o", input_tokens=150, output_tokens=45, latency_ms=280)
    client.send(event)
    client._executor.shutdown(wait=True)
    assert client.pending_count() == 1

    # Second call to _post (during flush) succeeds
    client.flush_queue()
    assert client.pending_count() == 0
    client.close(wait=False)


def test_disabled_client_never_queues(tmp_path):
    config = FinopsConfig.resolve(None, None, 0.5, str(tmp_path / "queue.db"), True)
    client = TelemetryClient(config)
    event = TelemetryEvent(provider="openai", model="gpt-4o", input_tokens=150, output_tokens=45, latency_ms=280)
    client.send(event)  # should be a no-op, no exception
    assert client.pending_count() == 0
    client.close(wait=False)


# ---------------------------------------------------------------------------
# Request signing
# ---------------------------------------------------------------------------


def _captured_request_headers(client, payload) -> dict:
    """Runs the real _post (not monkeypatched away, unlike the fixtures
    above) against a mocked urlopen, and returns the headers it built."""
    fake_response = MagicMock()
    fake_response.status = 200
    fake_response.__enter__ = MagicMock(return_value=fake_response)
    fake_response.__exit__ = MagicMock(return_value=False)

    with patch("urllib.request.urlopen", return_value=fake_response) as mock_urlopen:
        client._post(payload)

    request = mock_urlopen.call_args.args[0]
    return dict(request.headers)


def test_post_signs_when_hmac_secret_configured(tmp_path):
    config = FinopsConfig.resolve(
        "pk_live_test", "http://localhost:9999", 0.5, str(tmp_path / "queue.db"), False, "sekrit"
    )
    client = TelemetryClient(config)
    payload = {"provider": "openai", "model": "gpt-4o", "input_tokens": 10, "output_tokens": 5, "api_key": "pk_live_test"}

    headers = _captured_request_headers(client, payload)

    assert "X-signature" in headers  # urllib title-cases header names
    signable = {k: v for k, v in payload.items() if k != "api_key"}
    assert headers["X-signature"] == _sign_payload(signable, "sekrit")
    client.close(wait=False)


def test_post_omits_signature_without_hmac_secret(tmp_path):
    """No secret configured (e.g. a key minted before signing existed) --
    must send unsigned rather than error, matching the backend's
    grandfathering of keys with no key_secret_encrypted."""
    config = FinopsConfig.resolve("pk_live_test", "http://localhost:9999", 0.5, str(tmp_path / "queue.db"), False)
    client = TelemetryClient(config)
    payload = {"provider": "openai", "model": "gpt-4o", "input_tokens": 10, "output_tokens": 5, "api_key": "pk_live_test"}

    headers = _captured_request_headers(client, payload)

    assert "X-signature" not in headers
    client.close(wait=False)


def test_signature_excludes_api_key_from_signed_content(tmp_path):
    """Signing over api_key (the bearer credential, sent in the same
    request) would add no protection -- confirms it's actually excluded,
    not just that *some* header gets sent."""
    config = FinopsConfig.resolve(
        "pk_live_test", "http://localhost:9999", 0.5, str(tmp_path / "queue.db"), False, "sekrit"
    )
    client = TelemetryClient(config)
    payload_a = {"provider": "openai", "model": "gpt-4o", "input_tokens": 10, "output_tokens": 5, "api_key": "key-a"}
    payload_b = {**payload_a, "api_key": "key-b"}

    sig_a = _captured_request_headers(client, payload_a)["X-signature"]
    sig_b = _captured_request_headers(client, payload_b)["X-signature"]

    assert sig_a == sig_b
    client.close(wait=False)


def test_sdk_signature_matches_backend_algorithm():
    """The SDK and the backend implement HMAC signing independently (the
    SDK is a separately-installed, zero-dependency package and can't import
    the backend). If the two ever compute different digests for the same
    input, every signed request fails verification -- this pins them
    together directly against backend/app/utils/security.py.
    """
    import sys
    from pathlib import Path

    backend_path = Path(__file__).resolve().parents[4] / "backend"
    sys.path.insert(0, str(backend_path))
    try:
        from app.utils.security import sign_payload as backend_sign_payload
    finally:
        sys.path.remove(str(backend_path))

    payload = {"provider": "openai", "model": "gpt-4o", "input_tokens": 10, "output_tokens": 5, "status": "success"}
    secret = "shared-test-secret"

    assert _sign_payload(payload, secret) == backend_sign_payload(payload, secret)


# ---------------------------------------------------------------------------
# Failure handling: permanent rejections vs. transient outages
# ---------------------------------------------------------------------------


def _http_error(code: int) -> urllib.error.HTTPError:
    return urllib.error.HTTPError("http://x/v1/ingest", code, "nope", {}, None)


def _raise(exc: Exception):
    def _post(payload):
        raise exc

    return _post


def test_permanent_rejection_is_dropped_not_queued(config, monkeypatch):
    """A 401 (bad key/signature) will never succeed on retry -- queuing it
    would mean retrying forever against a queue that can never drain."""
    client = TelemetryClient(config)
    monkeypatch.setattr(client, "_post", _raise(_http_error(401)))

    event = TelemetryEvent(provider="openai", model="gpt-4o", input_tokens=1, output_tokens=1, latency_ms=1)
    client.send(event)
    client._executor.shutdown(wait=True)

    assert client.pending_count() == 0
    client.close(wait=False)


def test_server_error_is_queued_for_retry(config, monkeypatch):
    """A 5xx is transient -- keep the event and retry it later."""
    client = TelemetryClient(config)
    monkeypatch.setattr(client, "_post", _raise(_http_error(503)))

    event = TelemetryEvent(provider="openai", model="gpt-4o", input_tokens=1, output_tokens=1, latency_ms=1)
    client.send(event)
    client._executor.shutdown(wait=True)

    assert client.pending_count() == 1
    client.close(wait=False)


def test_rate_limit_is_queued_for_retry(config, monkeypatch):
    """429 is a 4xx but explicitly retryable -- must not be dropped."""
    client = TelemetryClient(config)
    monkeypatch.setattr(client, "_post", _raise(_http_error(429)))

    event = TelemetryEvent(provider="openai", model="gpt-4o", input_tokens=1, output_tokens=1, latency_ms=1)
    client.send(event)
    client._executor.shutdown(wait=True)

    assert client.pending_count() == 1
    client.close(wait=False)


def test_first_failure_warns_so_it_is_not_silent(config, monkeypatch, caplog):
    """The original bug: failures logged at debug only, so a misconfigured
    SDK looked healthy while the dashboard stayed empty forever."""
    client = TelemetryClient(config)
    monkeypatch.setattr(client, "_post", _raise(ConnectionError("refused")))

    event = TelemetryEvent(provider="openai", model="gpt-4o", input_tokens=1, output_tokens=1, latency_ms=1)
    with caplog.at_level(logging.WARNING, logger="finops"):
        client.send(event)
        client._executor.shutdown(wait=True)

    assert any(record.levelno == logging.WARNING for record in caplog.records)
    client.close(wait=False)


def test_poison_event_does_not_block_the_queue_forever(config, monkeypatch):
    """pop_batch returns oldest-first, so a permanently-rejected event at
    the head would stop everything behind it from ever draining."""
    client = TelemetryClient(config)
    client._queue.push({"api_key": "k", "model": "poison"})
    client._queue.push({"api_key": "k", "model": "good"})
    assert client.pending_count() == 2

    def post(payload):
        if payload.get("model") == "poison":
            raise _http_error(401)

    monkeypatch.setattr(client, "_post", post)
    client.flush_queue()

    assert client.pending_count() == 0
    client.close(wait=False)
