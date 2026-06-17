"""AES-256-GCM encrypted JSON persistence for Device records.

Data is stored in ``~/.wol_data/devices.json`` (encrypted).  The location
can be overridden with the ``WOL_DATA_DIR`` environment variable.
"""

import json
import os

from wol_app import crypto
from wol_app.models import Device

DATA_FILE = "devices.json"


def _data_dir() -> str:
    if "WOL_DATA_DIR" in os.environ:
        return os.environ["WOL_DATA_DIR"]
    home = os.path.expanduser("~")
    data_dir = os.path.join(home, ".wol_data")
    try:
        os.makedirs(data_dir, exist_ok=True)
        return data_dir
    except (OSError, PermissionError):
        app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(app_root, ".wol_data")


def _path() -> str:
    return os.path.join(_data_dir(), DATA_FILE)


def load_devices() -> list[Device]:
    """Load saved devices from encrypted disk.  Returns an empty list on any error."""
    p = _path()
    if not os.path.exists(p):
        return []
    try:
        with open(p, "rb") as f:
            ciphertext = f.read()
        plaintext = crypto.decrypt(ciphertext, _data_dir())
        return [Device.from_dict(d) for d in json.loads(plaintext)]
    except Exception:
        return []


def save_devices(devices: list[Device]) -> None:
    """Persist a list of devices to encrypted disk as AES-256-GCM."""
    data_dir = _data_dir()
    os.makedirs(data_dir, exist_ok=True)
    plaintext = json.dumps([d.to_dict() for d in devices], ensure_ascii=False).encode("utf-8")
    ciphertext = crypto.encrypt(plaintext, data_dir)
    with open(_path(), "wb") as f:
        f.write(ciphertext)
