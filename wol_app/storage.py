"""Plain-JSON persistence for Device records.

Data is stored in ``~/.wol_data/devices.json``.  The location can be
overridden with the ``WOL_DATA_DIR`` environment variable.
"""

import json
import os

from wol_app.models import Device

DATA_FILE = "devices.json"


def _data_dir() -> str:
    return os.environ.get("WOL_DATA_DIR", os.path.join(os.path.expanduser("~"), ".wol_data"))


def _path() -> str:
    return os.path.join(_data_dir(), DATA_FILE)


def load_devices() -> list[Device]:
    """Load saved devices from disk.  Returns an empty list on any error."""
    p = _path()
    if not os.path.exists(p):
        return []
    try:
        with open(p, encoding="utf-8") as f:
            return [Device.from_dict(d) for d in json.load(f)]
    except Exception:
        return []


def save_devices(devices: list[Device]) -> None:
    """Persist a list of devices to disk as JSON."""
    p = _path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump([d.to_dict() for d in devices], f, ensure_ascii=False)
