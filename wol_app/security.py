"""Rate-limiting for decryption attempts with pluggable persistent storage.

To prevent excessive PBKDF2 iterations when HWID has changed,
consecutive decryption failures are tracked with an in-memory
cache to avoid file I/O on every ``load_devices()`` call.
After a threshold the module temporarily locks out further
attempts.

By default the counter is persisted to a file in the data directory.
The UI layer may override the storage backend with Flet's
``client_storage`` via :func:`set_storage_backend` — when set, the
file backend is **not** used, avoiding dual-write races.
"""

import logging
import os
import threading
import time

logger = logging.getLogger(__name__)

_MAX_CONSECUTIVE_FAILURES = 5
_LOCKOUT_SECONDS = 60
_COUNTER_FILE = ".decrypt_counter"

_cache: dict[str, tuple[int, float, bool]] = {}
_cache_lock = threading.Lock()
_storage_backend = None


def _counter_path(data_dir: str) -> str:
    """Return the path to the persisted failure-counter file."""
    return os.path.join(data_dir, _COUNTER_FILE)


def _read_from_file(data_dir: str) -> tuple[int, float]:
    """Read the failure count and timestamp from disk."""
    path = _counter_path(data_dir)
    if not os.path.exists(path):
        return 0, 0.0
    try:
        with open(path, encoding="utf-8") as f:
            parts = f.read().strip().split(",")
            return int(parts[0]), float(parts[1])
    except (OSError, ValueError, IndexError) as exc:
        logger.warning("Failed to read counter file: %s", exc)
        return 0, 0.0


def _write_to_file(data_dir: str, count: int, ts: float) -> None:
    """Atomically persist the failure count and timestamp."""
    import tempfile
    try:
        os.makedirs(data_dir, exist_ok=True)
        path = _counter_path(data_dir)
        fd, tmp_path = tempfile.mkstemp(dir=data_dir, prefix=".decrypt_counter_tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(f"{count},{ts}")
            os.replace(tmp_path, path)
        except Exception:
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise
    except OSError as exc:
        logger.error("Failed to write counter file: %s", exc)


def _read_counter(data_dir: str) -> tuple[int, float]:
    """Read the counter from the single active backend."""
    if _storage_backend is not None:
        try:
            raw = _storage_backend.get("wol_decrypt_counter")
            if isinstance(raw, str):
                parts = raw.split(",")
                return int(parts[0]), float(parts[1])
        except (ValueError, IndexError, AttributeError) as exc:
            logger.warning("Failed to read from storage backend: %s", exc)
    return _read_from_file(data_dir)


def _write_counter(data_dir: str, count: int, ts: float) -> None:
    """Write the counter to the single active backend (not both)."""
    value = f"{count},{ts}"
    if _storage_backend is not None:
        try:
            _storage_backend.set("wol_decrypt_counter", value)
        except (AttributeError, TypeError) as exc:
            logger.warning("Failed to write to storage backend: %s", exc)
    else:
        _write_to_file(data_dir, count, ts)


def set_storage_backend(backend) -> None:
    """Override the persistent storage backend.

    The UI layer can pass ``page.client_storage`` (an object with
    ``.get(key)`` and ``.set(key, value)`` methods) so that the counter
    survives app reinstall / cache-clearing.

    Pass ``None`` to restore file-based persistence.
    When a backend is set, file writes are skipped entirely to
    avoid dual-write race conditions.
    """
    global _storage_backend
    _storage_backend = backend


def clear_counter(data_dir: str) -> None:
    """Remove persisted and cached decryption attempts for this directory."""
    with _cache_lock:
        if _storage_backend is not None:
            _storage_backend.remove("wol_decrypt_counter")
        try:
            os.remove(_counter_path(data_dir))
        except FileNotFoundError:
            pass
        _cache.pop(data_dir, None)


def _ensure_cached(data_dir: str) -> None:
    """Populate the in-memory cache for *data_dir* if missing."""
    with _cache_lock:
        if data_dir not in _cache:
            count, ts = _read_counter(data_dir)
            allowed = count < _MAX_CONSECUTIVE_FAILURES or (time.time() - ts) > _LOCKOUT_SECONDS
            _cache[data_dir] = (count, ts, allowed)


def check_decryption_allowed(data_dir: str) -> bool:
    """Return True if decryption may proceed; False if temporarily locked."""
    _ensure_cached(data_dir)
    with _cache_lock:
        count, ts, _ = _cache[data_dir]
        allowed = count < _MAX_CONSECUTIVE_FAILURES or (time.time() - ts) > _LOCKOUT_SECONDS
        _cache[data_dir] = (count, ts, allowed)
    return allowed


def record_failure(data_dir: str) -> None:
    """Increment the consecutive failure counter."""
    with _cache_lock:
        count, ts, _ = _cache.get(data_dir, (0, 0.0, True))
        count += 1
        ts = time.time()
        allowed = count < _MAX_CONSECUTIVE_FAILURES
        _cache[data_dir] = (count, ts, allowed)
        _write_counter(data_dir, count, ts)


def record_success(data_dir: str) -> None:
    """Reset the consecutive failure counter."""
    with _cache_lock:
        _cache[data_dir] = (0, 0.0, True)
        _write_counter(data_dir, 0, 0.0)
