"""Rate-limiting for WOL packet sending.

Limits reserved WOL packet attempts within a rolling time window
to prevent accidental flooding of the local network.

By default the send history is persisted to a file in the data directory.
The UI layer may override the storage backend via :func:`set_storage_backend`
— when set, the file backend is **not** used, avoiding dual-write races.
"""

import json
import logging
import math
import os
import threading
import time
from collections import deque

logger = logging.getLogger(__name__)

_MAX_SENDS = 10
_WINDOW_SECONDS = 60
_COUNTER_FILE = ".wol_send_counter"

_send_history: dict[str, deque[float]] = {}
_send_history_lock = threading.Lock()
_storage_backend = None


def _counter_path(data_dir: str) -> str:
    """Return the path to the persisted send-history file."""
    return os.path.join(data_dir, _COUNTER_FILE)


def _read_from_file(data_dir: str) -> list[float]:
    """Read and parse the send-history timestamps from disk."""
    path = _counter_path(data_dir)
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            raw = f.read().strip()
            if raw:
                return json.loads(raw)
            return []
    except (OSError, ValueError, IndexError) as exc:
        logger.warning("Failed to read WOL rate-limit file: %s", exc)
        return []


def _write_to_file(data_dir: str, timestamps: list[float]) -> None:
    """Persist *timestamps* to the send-history file."""
    try:
        os.makedirs(data_dir, exist_ok=True)
        with open(_counter_path(data_dir), "w", encoding="utf-8") as f:
            f.write(json.dumps(timestamps))
    except OSError as exc:
        logger.error("Failed to write WOL rate-limit file: %s", exc)


def set_storage_backend(backend) -> None:
    """Override the persistent storage backend for WOL send history.

    The UI layer can pass ``page.client_storage`` (an object with
    ``.get(key)`` and ``.set(key, value)`` methods) so that the send
    history survives app reinstall / cache-clearing.

    Pass ``None`` to restore file-based persistence.
    When a backend is set, file writes are skipped entirely.
    """
    global _storage_backend
    _storage_backend = backend


def clear_history(data_dir: str) -> None:
    """Remove persisted and cached WOL send history."""
    with _send_history_lock:
        if _storage_backend is not None:
            _storage_backend.remove("wol_send_history")
        try:
            os.remove(_counter_path(data_dir))
        except FileNotFoundError:
            pass
        _send_history.pop(data_dir, None)


def _read_history(data_dir: str) -> list[float]:
    """Read send history from the single active backend."""
    if _storage_backend is not None:
        try:
            raw = _storage_backend.get("wol_send_history")
            if isinstance(raw, str):
                if raw:
                    return json.loads(raw)
                return []
        except (ValueError, json.JSONDecodeError, AttributeError) as exc:
            logger.warning("Failed to read from storage backend: %s", exc)
    return _read_from_file(data_dir)


def _write_history(data_dir: str, timestamps: list[float]) -> None:
    """Write send history to the single active backend (not both)."""
    serialized = json.dumps(timestamps)
    if _storage_backend is not None:
        try:
            _storage_backend.set("wol_send_history", serialized)
        except (AttributeError, TypeError) as exc:
            logger.warning("Failed to write to storage backend: %s", exc)
    else:
        _write_to_file(data_dir, timestamps)


def check_send_allowed(data_dir: str, count: int = 1) -> tuple[bool, int]:
    """Check if a WOL send is allowed.

    Returns ``(allowed, remaining_or_wait)`` where:
      - if allowed: remaining is the number of sends left in the window
      - if not allowed: remaining is the wait time in seconds
    """
    if not 1 <= count <= _MAX_SENDS:
        raise ValueError("Invalid packet count")
    with _send_history_lock:
        now = time.time()
        timestamps = _send_history.get(data_dir)
        if timestamps is None:
            timestamps_data = _read_history(data_dir)
            timestamps = deque(sorted(timestamps_data), maxlen=_MAX_SENDS)
            _send_history[data_dir] = timestamps

        cutoff = now - _WINDOW_SECONDS
        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()

        remaining = _MAX_SENDS - len(timestamps)
        if remaining < count:
            available_at = timestamps[count - remaining - 1]
            wait = math.ceil(_WINDOW_SECONDS - (now - available_at))
            return False, max(wait, 1)
        return True, remaining


def record_send(data_dir: str) -> None:
    """Record a WOL send attempt."""
    now = time.time()
    with _send_history_lock:
        timestamps = _send_history.get(data_dir)
        if timestamps is None:
            timestamps_data = _read_history(data_dir)
            timestamps = deque(timestamps_data, maxlen=_MAX_SENDS)
            _send_history[data_dir] = timestamps
        timestamps.append(now)

        serialized = list(timestamps)
        _write_history(data_dir, serialized)


def reserve_packets(data_dir: str, count: int) -> tuple[bool, int]:
    """Atomically reserve packet attempts in this process before network I/O.

    Reservations are not refunded on failure: some datagrams may already
    have been sent. On rejection the second value is the retry delay in seconds.
    """
    if not 1 <= count <= _MAX_SENDS:
        raise ValueError("Invalid packet count")
    with _send_history_lock:
        now = time.time()
        timestamps = _send_history.get(data_dir)
        if timestamps is None:
            timestamps = deque(sorted(_read_history(data_dir)), maxlen=_MAX_SENDS)
            _send_history[data_dir] = timestamps
        while timestamps and timestamps[0] <= now - _WINDOW_SECONDS:
            timestamps.popleft()
        needed = len(timestamps) + count - _MAX_SENDS
        if needed > 0:
            wait = math.ceil(timestamps[needed - 1] + _WINDOW_SECONDS - now)
            return False, max(1, wait)
        timestamps.extend([now] * count)
        _write_history(data_dir, list(timestamps))
        return True, _MAX_SENDS - len(timestamps)
