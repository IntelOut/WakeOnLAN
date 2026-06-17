"""AES-256-GCM encrypted JSON persistence for Device records.

Data is stored in ``~/.wol_data/devices.json`` (encrypted).  The location
can be overridden with the ``WOL_DATA_DIR`` environment variable.

On first load after upgrading from v0.2.x, data encrypted with the old
HWID seed is transparently migrated to the new stable HWID key.
"""

import json
import logging
import os

from cryptography.exceptions import InvalidTag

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


def _path() -> str:
    return os.path.join(_data_dir(), DATA_FILE)


def _migrate_if_needed(ciphertext: bytes, json_plaintext: str) -> None:
    """Re-encrypt with the current key to complete the v0.2 → v0.3 migration."""
    try:
        data = json.loads(json_plaintext)
        devices = [Device.from_dict(d) for d in data]
        save_devices(devices)
        logger.info("Migrated %d device(s) from legacy key to stable HWID key", len(devices))
    except (json.JSONDecodeError, OSError, PermissionError) as exc:
        logger.warning("Data migration failed: %s", exc)


def load_devices() -> list[Device]:
    """Load saved devices from encrypted disk.  Returns an empty list on any error.

    Transparently migrates data encrypted with the legacy v0.2.x key
    to the current stable HWID key on first successful load.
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
    except InvalidTag:
        legacy = crypto.decrypt_legacy(ciphertext, _data_dir())
        if legacy is not None:
            plaintext_str = legacy.decode("utf-8")
            devices = [Device.from_dict(d) for d in json.loads(plaintext_str)]
            record_success(_data_dir())
            _migrate_if_needed(ciphertext, plaintext_str)
            return devices
        logger.error(
            "Cannot decrypt devices.json — both current and legacy keys failed. "
            "This means the encryption key has changed irrecoverably "
            "(e.g. MAC address changed since v0.2.x encryption). "
            "Re-add your devices."
        )
        record_failure(_data_dir())
        return []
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
