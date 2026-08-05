import time

import pytest

from finops.config import FinopsConfig
from finops.telemetry import LocalQueue, TelemetryClient, TelemetryEvent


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
