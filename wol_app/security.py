"""Rate-limiting for decryption attempts.

To prevent excessive PBKDF2 iterations when HWID has changed,
consecutive decryption failures are tracked with an in-memory
cache to avoid file I/O on every ``load_devices()`` call.
After a threshold the module temporarily locks out further
attempts.
"""

import os
import time

_MAX_CONSECUTIVE_FAILURES = 5
_LOCKOUT_SECONDS = 60
_COUNTER_FILE = ".decrypt_counter"

_cache: dict[str, tuple[int, float, bool]] = {}


def _counter_path(data_dir: str) -> str:
    return os.path.join(data_dir, _COUNTER_FILE)


def _read_counter(data_dir: str) -> tuple[int, float]:
    path = _counter_path(data_dir)
    if not os.path.exists(path):
        return 0, 0.0
    try:
        with open(path, encoding="utf-8") as f:
            parts = f.read().strip().split(",")
            return int(parts[0]), float(parts[1])
    except (OSError, ValueError, IndexError):
        return 0, 0.0


def _write_counter(data_dir: str, count: int, ts: float) -> None:
    os.makedirs(data_dir, exist_ok=True)
    with open(_counter_path(data_dir), "w", encoding="utf-8") as f:
        f.write(f"{count},{ts}")


def _ensure_cached(data_dir: str) -> None:
    if data_dir not in _cache:
        count, ts = _read_counter(data_dir)
        allowed = count < _MAX_CONSECUTIVE_FAILURES or (time.time() - ts) > _LOCKOUT_SECONDS
        _cache[data_dir] = (count, ts, allowed)


def check_decryption_allowed(data_dir: str) -> bool:
    """Return True if decryption may proceed; False if temporarily locked."""
    _ensure_cached(data_dir)
    count, ts, _ = _cache[data_dir]
    allowed = count < _MAX_CONSECUTIVE_FAILURES or (time.time() - ts) > _LOCKOUT_SECONDS
    _cache[data_dir] = (count, ts, allowed)
    return allowed


def record_failure(data_dir: str) -> None:
    """Increment the consecutive failure counter."""
    count, ts, _ = _cache.get(data_dir, (0, 0.0, True))
    count += 1
    ts = time.time()
    allowed = count < _MAX_CONSECUTIVE_FAILURES
    _cache[data_dir] = (count, ts, allowed)
    _write_counter(data_dir, count, ts)


def record_success(data_dir: str) -> None:
    """Reset the consecutive failure counter."""
    _cache[data_dir] = (0, 0.0, True)
    _write_counter(data_dir, 0, 0.0)
