"""Crash log utilities for in-app error viewing."""

import os
import sys
import traceback
from datetime import datetime

CRASH_LOG = "crash.log"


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
    return os.path.join(_data_dir(), CRASH_LOG)


def setup_handler():
    """Install sys.excepthook that writes crashes to a file."""
    try:
        os.makedirs(os.path.dirname(_path()), exist_ok=True)

        def handler(exc_type, exc_value, exc_tb):
            try:
                with open(_path(), "a", encoding="utf-8") as f:
                    f.write(f"\n=== {datetime.now()} ===\n")
                    traceback.print_exception(exc_type, exc_value, exc_tb, file=f)
            except Exception:
                pass

        sys.excepthook = handler
    except Exception:
        pass


def read() -> str | None:
    """Return the crash log content if it exists, else None."""
    if not os.path.exists(_path()):
        return None
    with open(_path(), encoding="utf-8") as f:
        content = f.read().strip()
    return content if content else None


def clear():
    """Delete the crash log file if it exists."""
    try:
        if os.path.exists(_path()):
            os.remove(_path())
    except Exception:
        pass
