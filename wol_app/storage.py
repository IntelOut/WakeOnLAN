"""AES-256-GCM encrypted JSON persistence for Device records.

Data is stored in ``~/.wol_data/devices.json`` (encrypted).  The location
can be overridden with the ``WOL_DATA_DIR`` environment variable.

The ``ip`` field in persisted data is ignored on load (kept for
backward compatibility with v0.2-v0.3).  All packets are sent to
the global broadcast ``255.255.255.255``.

.. note::
    When the decryption rate-limiter is active, :func:`load_devices`
    returns an empty list silently — callers should check
    :func:`~wol_app.security.check_decryption_allowed` beforehand.
"""

import json
import logging
import os

from wol_app import crypto
from wol_app.models import Device
from wol_app.paths import data_dir as _data_dir
from wol_app.security import (
    check_decryption_allowed,
    record_failure,
    record_success,
)

logger = logging.getLogger(__name__)

DATA_FILE = "devices.json"

_DATA_FILES = (
    DATA_FILE,
    ".salt",
    ".salt.backup",
    ".hwid",
    ".hwid.backup",
    ".decrypt_counter",
    ".wol_send_counter",
    "crash.log",
)


def _path() -> str:
    return os.path.join(_data_dir(), DATA_FILE)


def clear_all_data() -> None:
    """Delete devices, encryption key material, crash log and counters.

    After this call the user starts with a fresh salt and HWID, so previously
    saved devices cannot be recovered.  Raises ``PermissionError`` if any file
    could not be removed.
    """
    from wol_app import ratelimit, security

    security.reset_state()
    ratelimit.reset_state()
    crypto.clear_key_cache()

    data_dir = _data_dir()
    errors: list[str] = []
    for name in _DATA_FILES:
        path = os.path.join(data_dir, name)
        try:
            os.remove(path)
        except FileNotFoundError:
            continue
        except OSError as exc:
            errors.append(f"{name}: {exc}")
    if errors:
        raise PermissionError("Failed to clear all app data: " + "; ".join(errors))
    logger.info("Cleared all app data in %s", data_dir)


def clear_data() -> None:
    """Delete the encrypted device file.

    Useful for recovery when decryption fails due to a key mismatch
    (e.g. HWID or salt change).  The data directory and salt files
    are left intact.
    """
    p = _path()
    try:
        if os.path.exists(p):
            os.remove(p)
            logger.info("Cleared device data at %s", p)
    except OSError as exc:
        logger.error("Failed to clear device data: %s", exc)
        raise PermissionError(f"Failed to clear device data: {exc}") from exc


def load_devices() -> list[Device]:
    """Load saved devices from encrypted disk.  Returns an empty list on any error.

    .. note::
        When the decryption rate-limiter is locked out, the function
        logs a warning and returns an empty list.  Callers should
        check :func:`~wol_app.security.check_decryption_allowed`
        before calling to distinguish "no data" from "locked out".
    """
    p = _path()
    if not os.path.exists(p):
        return []

    if not check_decryption_allowed(_data_dir()):
        logger.warning("Decryption locked out — returning empty list")
        return []

    try:
        with open(p, "rb") as f:
            ciphertext = f.read()
        plaintext = crypto.decrypt(ciphertext, _data_dir())
        record_success(_data_dir())
        return [Device.from_dict(d) for d in json.loads(plaintext)]
    except (json.JSONDecodeError, OSError, PermissionError, ValueError) as exc:
        logger.error("Failed to load devices: %s: %s", type(exc).__name__, exc)
        record_failure(_data_dir())
        return []
    except Exception as exc:
        logger.exception("Unexpected error loading devices: %s: %s", type(exc).__name__, exc)
        record_failure(_data_dir())
        return []


def save_devices(devices: list[Device]) -> None:
    """Persist a list of devices to encrypted disk as AES-256-GCM.

    Raises ``PermissionError`` if the decryption rate-limiter is locked out,
    preventing accidental data loss when ``load_devices()`` returns empty.
    """
    data_dir = _data_dir()
    if not check_decryption_allowed(data_dir):
        raise PermissionError("Decryption is temporarily locked out")
    os.makedirs(data_dir, exist_ok=True)
    plaintext = json.dumps([d.to_dict() for d in devices], ensure_ascii=False).encode("utf-8")
    ciphertext = crypto.encrypt(plaintext, data_dir)
    try:
        with open(_path(), "wb") as f:
            f.write(ciphertext)
    except OSError as exc:
        raise PermissionError(f"Failed to write device file: {exc}") from exc
