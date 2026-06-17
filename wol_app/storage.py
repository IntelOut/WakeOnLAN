"""AES-256-GCM encrypted JSON persistence for Device records.

Data is stored in ``~/.wol_data/devices.json`` (encrypted).  The location
can be overridden with the ``WOL_DATA_DIR`` environment variable.
"""

import json
import os

from wol_app import crypto
from wol_app.models import Device
from wol_app.paths import data_dir as _data_dir
from wol_app.security import (
    check_decryption_allowed,
    record_failure,
    record_success,
)

DATA_FILE = "devices.json"


def _path() -> str:
    return os.path.join(_data_dir(), DATA_FILE)


def load_devices() -> list[Device]:
    """Load saved devices from encrypted disk.  Returns an empty list on any error."""
    p = _path()
    if not os.path.exists(p):
        return []

    if not check_decryption_allowed(_data_dir()):
        return []

    try:
        with open(p, "rb") as f:
            ciphertext = f.read()
        plaintext = crypto.decrypt(ciphertext, _data_dir())
        record_success(_data_dir())
        return [Device.from_dict(d) for d in json.loads(plaintext)]
    except Exception:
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
    with open(_path(), "wb") as f:
        f.write(ciphertext)
