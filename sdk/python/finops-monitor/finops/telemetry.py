from __future__ import annotations

import hashlib
import hmac as hmac_lib
import json
import logging
import os
import sqlite3
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from finops.config import FinopsConfig

logger = logging.getLogger("finops")

DEFAULT_QUEUE_DB_PATH = str(Path.home() / ".finops" / "queue.db")
RETRY_INTERVAL_SECONDS = 30
MAX_QUEUE_BATCH = 50


def _sign_payload(payload: dict, secret: str) -> str:
    """Must match backend/app/utils/security.py::sign_payload byte for
    byte: same key set (minus api_key), same json.dumps(sort_keys=True,
    default=str), same HMAC-SHA256. Any drift between the two breaks every
    signed request."""
    message = json.dumps(payload, sort_keys=True, default=str)
    return hmac_lib.new(secret.encode(), message.encode(), hashlib.sha256).hexdigest()


@dataclass
class TelemetryEvent:
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    status: str = "success"
    error_code: str | None = None
    request_id: str | None = None
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_payload(self, api_key: str) -> dict:
        payload = asdict(self)
        payload["api_key"] = api_key
        return payload


class LocalQueue:
    """SQLite-backed durable queue. Survives process restarts so events
    aren't lost if the FinOps API is unreachable when the app exits.
    """

    def __init__(self, db_path: str):
        self._db_path = db_path
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self._lock = threading.Lock()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self._db_path, timeout=5)

    def _init_db(self) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS pending_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )

    def push(self, payload: dict) -> None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "INSERT INTO pending_events (payload, created_at) VALUES (?, ?)",
                (json.dumps(payload), datetime.now(timezone.utc).isoformat()),
            )

    def pop_batch(self, limit: int = MAX_QUEUE_BATCH) -> list[tuple[int, dict]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT id, payload FROM pending_events ORDER BY id ASC LIMIT ?", (limit,)
            ).fetchall()
        return [(row[0], json.loads(row[1])) for row in rows]

    def delete(self, ids: list[int]) -> None:
        if not ids:
            return
        with self._lock, self._connect() as conn:
            conn.executemany("DELETE FROM pending_events WHERE id = ?", [(i,) for i in ids])

    def size(self) -> int:
        with self._lock, self._connect() as conn:
            (count,) = conn.execute("SELECT COUNT(*) FROM pending_events").fetchone()
        return count


class TelemetryClient:
    """Sends usage events to the FinOps ingest API without blocking the
    caller. On failure, events are persisted to a local SQLite queue and
    retried in the background — never raised back to the application.
    """

    def __init__(self, config: FinopsConfig):
        self._config = config
        self._queue = LocalQueue(config.queue_db_path or DEFAULT_QUEUE_DB_PATH) if not config.disabled else None
        self._executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="finops-telemetry")
        self._stop_event = threading.Event()
        self._retry_thread: threading.Thread | None = None
        self._warned = False
        self._warn_lock = threading.Lock()

        if not config.disabled:
            self._retry_thread = threading.Thread(target=self._retry_loop, daemon=True)
            self._retry_thread.start()

    def send(self, event: TelemetryEvent) -> None:
        """Fire-and-forget. Returns immediately; the actual HTTP call happens
        on a background thread."""
        if self._config.disabled:
            return
        self._executor.submit(self._send_or_queue, event.to_payload(self._config.api_key))

    def _warn_once(self, message: str) -> None:
        """Telemetry failures must never crash the caller, but they also
        shouldn't be invisible: logging only at debug meant a misconfigured
        SDK looked like it was working while the dashboard stayed empty
        forever. First failure warns; the rest stay at debug so a long
        outage doesn't flood the app's logs.
        """
        with self._warn_lock:
            first = not self._warned
            self._warned = True
        logger.warning(message) if first else logger.debug(message)

    def _send_or_queue(self, payload: dict) -> None:
        try:
            self._post(payload)
        except urllib.error.HTTPError as exc:
            # A 4xx (other than 429) is a permanent rejection -- wrong
            # api_key, bad signature, malformed payload. Queuing it would
            # retry forever and never succeed, so drop it and say why.
            if 400 <= exc.code < 500 and exc.code != 429:
                self._warn_once(
                    f"finops: ingest rejected with HTTP {exc.code}; dropping event. "
                    f"Check that api_key is correct and, if the key was issued with a "
                    f"signing secret, that hmac_secret matches."
                )
                return
            self._queue_for_retry(payload, exc)
        except Exception as exc:  # noqa: BLE001 - telemetry must never crash the app
            self._queue_for_retry(payload, exc)

    def _queue_for_retry(self, payload: dict, exc: Exception) -> None:
        self._warn_once(
            f"finops: could not reach {self._config.api_url} ({exc}). "
            f"Events are queued locally and retried in the background."
        )
        if self._queue is None:
            return
        try:
            self._queue.push(payload)
        except Exception:  # noqa: BLE001
            logger.debug("finops: local queue write failed, dropping event")

    def _post(self, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._config.api_key}",
        }
        if self._config.hmac_secret:
            # Excludes api_key: it's already the bearer credential above, so
            # signing over a dict that also contains it would prove nothing
            # -- anyone who has it can recompute a matching signature too.
            # Must match app/routers/ingest.py's `raw_body` minus `api_key`.
            signable = {k: v for k, v in payload.items() if k != "api_key"}
            headers["X-Signature"] = _sign_payload(signable, self._config.hmac_secret)

        req = urllib.request.Request(
            url=f"{self._config.api_url}/v1/ingest",
            data=body,
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self._config.timeout_seconds) as resp:
            if resp.status >= 400:
                raise urllib.error.HTTPError(req.full_url, resp.status, "ingest failed", resp.headers, None)

    def _retry_loop(self) -> None:
        while not self._stop_event.wait(RETRY_INTERVAL_SECONDS):
            self.flush_queue()

    def flush_queue(self) -> None:
        if self._queue is None:
            return
        batch = self._queue.pop_batch()
        if not batch:
            return

        settled_ids = []
        for row_id, payload in batch:
            try:
                self._post(payload)
                settled_ids.append(row_id)
            except urllib.error.HTTPError as exc:
                if 400 <= exc.code < 500 and exc.code != 429:
                    # Permanently rejected. Deleting it (rather than
                    # breaking) matters: pop_batch always returns the oldest
                    # rows first, so leaving one un-deletable event at the
                    # head would block every later event behind it forever.
                    logger.debug("finops: dropping permanently rejected event (HTTP %s)", exc.code)
                    settled_ids.append(row_id)
                    continue
                break
            except Exception:  # noqa: BLE001
                # Stop at first failure — API is likely still down, avoid hammering it.
                break
        self._queue.delete(settled_ids)

    def pending_count(self) -> int:
        return self._queue.size() if self._queue else 0

    def close(self, wait: bool = True) -> None:
        self._stop_event.set()
        if self._retry_thread is not None:
            self._retry_thread.join(timeout=1)
        self._executor.shutdown(wait=wait)
