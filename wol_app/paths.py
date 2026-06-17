"""Shared data directory resolution for WOL app."""

import logging
import os

logger = logging.getLogger(__name__)

_data_dir_cache: str | None = None


def data_dir() -> str:
    """Resolve the data directory, creating it if needed.

    Can be overridden with the ``WOL_DATA_DIR`` environment variable.
    Falls back to ``<project_root>/.wol_data`` if the home directory
    is not writable.

    The result is cached so that repeated calls return instantly.
    """
    global _data_dir_cache
    if _data_dir_cache is not None:
        return _data_dir_cache

    if "WOL_DATA_DIR" in os.environ:
        d = os.environ["WOL_DATA_DIR"]
        try:
            os.makedirs(d, exist_ok=True)
        except (OSError, PermissionError) as exc:
            logger.warning("Failed to create data dir %s: %s", d, exc)
        _data_dir_cache = d
        return d

    home = os.path.expanduser("~")
    d = os.path.join(home, ".wol_data")
    try:
        os.makedirs(d, exist_ok=True)
        _data_dir_cache = d
        return d
    except (OSError, PermissionError) as exc:
        logger.warning("Cannot use %s, falling back to project root: %s", d, exc)
        app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        d = os.path.join(app_root, ".wol_data")
        _data_dir_cache = d
        return d


def clear_cache() -> None:
    """Clear the cached data directory path.

    Used by tests to ensure fresh resolution after changing
    environment variables.
    """
    global _data_dir_cache
    _data_dir_cache = None
