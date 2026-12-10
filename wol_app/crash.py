"""Crash log utilities for in-app error viewing."""

import logging
import os
import sys
import traceback
from datetime import datetime

from wol_app.paths import data_dir as _data_dir

logger = logging.getLogger(__name__)

CRASH_LOG = "crash.log"


def _path() -> str:
    """Return the absolute path to the crash log file."""
    return os.path.join(_data_dir(), CRASH_LOG)


def setup_handler():
    """Install ``sys.excepthook`` that writes crashes to a file.

    The previously installed hook (unless it is already ours) is preserved
    and invoked afterwards, so default error reporting is not lost.
    """
    previous = sys.excepthook

    def handler(exc_type, exc_value, exc_tb):
        """Append the exception to the crash log, then call the previous hook."""
        try:
            with open(_path(), "a", encoding="utf-8") as f:
                f.write(f"\n=== {datetime.now()} ===\n")
                traceback.print_exception(exc_type, exc_value, exc_tb, file=f)
        except (OSError, PermissionError) as exc:
            logger.error("Failed to write crash log: %s", exc)
        if not getattr(previous, "_wol_crash_hook", False):
            previous(exc_type, exc_value, exc_tb)

    handler._wol_crash_hook = True  # type: ignore[attr-defined]
    try:
        os.makedirs(os.path.dirname(_path()), exist_ok=True)
    except (OSError, PermissionError) as exc:
        logger.error("Failed to set up crash handler: %s", exc)
    sys.excepthook = handler


def read() -> str | None:
    """Return the crash log content if it exists, else None."""
    if not os.path.exists(_path()):
        return None
    try:
        with open(_path(), encoding="utf-8") as f:
            content = f.read().strip()
        return content if content else None
    except (OSError, PermissionError) as exc:
        logger.error("Failed to read crash log: %s", exc)
        return None


def clear():
    """Delete the crash log file if it exists."""
    try:
        if os.path.exists(_path()):
            os.remove(_path())
    except (OSError, PermissionError) as exc:
        logger.error("Failed to clear crash log: %s", exc)
