"""Rate-limiting for WOL packet sending.

Limits the number of WOL packets sent within a rolling time window
to prevent accidental flooding of the local network.
"""

import logging
import os
import time
from collections import deque
from collections.abc import MutableMapping

from wol_app.storage_keys import SEND_HISTORY_KEY

logger = logging.getLogger(__name__)

_MAX_SENDS = 10
_WINDOW_SECONDS = 60
_COUNTER_FILE = ".wol_send_counter"

_send_history: dict[str, deque[float]] = {}
_storage_backend: MutableMapping[str, object] | None = None


def _counter_path(data_dir: str) -> str:
    return os.path.join(data_dir, _COUNTER_FILE)


def _read_from_file(data_dir: str) -> list[float]:
    path = _counter_path(data_dir)
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            raw = f.read().strip()
            return [float(t) for t in raw.split(",") if t]
    except (OSError, ValueError) as exc:
        logger.warning("Failed to read WOL rate-limit file: %s", exc)
        return []


def _write_to_file(data_dir: str, timestamps: list[float]) -> None:
    try:
        os.makedirs(data_dir, exist_ok=True)
        with open(_counter_path(data_dir), "w", encoding="utf-8") as f:
            f.write(",".join(str(t) for t in timestamps))
    except OSError as exc:
        logger.error("Failed to write WOL rate-limit file: %s", exc)


def set_storage_backend(backend: MutableMapping[str, object] | None) -> None:
    """Override the persistent storage backend for WOL send history.

    The UI layer can pass a dict-like ``SharedPreferences`` adapter so that
    the send history survives app reinstall / cache-clearing.

    Pass ``None`` to restore file-based persistence.
    """
    global _storage_backend
    _storage_backend = backend


def reset_state() -> None:
    """Clear the in-memory send history and the persisted send history."""
    _send_history.clear()
    if _storage_backend is not None:
        try:
            _storage_backend.pop(SEND_HISTORY_KEY, None)
        except (KeyError, TypeError) as exc:
            logger.warning("Failed to reset storage backend send history: %s", exc)


def check_send_allowed(data_dir: str) -> tuple[bool, int]:
    """Check if a WOL send is allowed.

    Returns ``(allowed, remaining_or_wait)`` where:
      - if allowed: remaining is the number of sends left in the window
      - if not allowed: remaining is the wait time in seconds
    """
    now = time.time()
    timestamps = _send_history.get(data_dir)
    if timestamps is None:
        timestamps_data = _read_from_file(data_dir)
        timestamps = deque(timestamps_data, maxlen=_MAX_SENDS)
        _send_history[data_dir] = timestamps

    cutoff = now - _WINDOW_SECONDS
    while timestamps and timestamps[0] < cutoff:
        timestamps.popleft()

    remaining = _MAX_SENDS - len(timestamps)
    if remaining <= 0:
        oldest = timestamps[0] if timestamps else now
        wait = int(_WINDOW_SECONDS - (now - oldest))
        return False, max(wait, 1)
    return True, remaining


def record_send(data_dir: str) -> None:
    """Record a WOL send attempt."""
    now = time.time()
    timestamps = _send_history.get(data_dir)
    if timestamps is None:
        timestamps_data = _read_from_file(data_dir)
        timestamps = deque(timestamps_data, maxlen=_MAX_SENDS)
        _send_history[data_dir] = timestamps
    timestamps.append(now)

    serialized = list(timestamps)
    _write_to_file(data_dir, serialized)
    if _storage_backend is not None:
        try:
            _storage_backend[SEND_HISTORY_KEY] = ",".join(str(t) for t in serialized)
        except (KeyError, TypeError) as exc:
            logger.warning("Failed to write to storage backend: %s", exc)
