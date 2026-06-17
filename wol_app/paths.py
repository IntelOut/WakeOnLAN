"""Shared data directory resolution for WOL app."""

import os


def data_dir() -> str:
    """Resolve the data directory, creating it if needed.

    Can be overridden with the ``WOL_DATA_DIR`` environment variable.
    Falls back to ``<project_root>/.wol_data`` if the home directory
    is not writable.
    """
    if "WOL_DATA_DIR" in os.environ:
        return os.environ["WOL_DATA_DIR"]
    home = os.path.expanduser("~")
    d = os.path.join(home, ".wol_data")
    try:
        os.makedirs(d, exist_ok=True)
        return d
    except (OSError, PermissionError):
        app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        return os.path.join(app_root, ".wol_data")
