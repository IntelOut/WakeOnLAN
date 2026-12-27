"""Test fixtures for the WOL app."""

import os
import tempfile

import pytest

from wol_app.paths import clear_cache as clear_paths_cache


@pytest.fixture(scope="session", autouse=True)
def _isolate_data_dir():
    """Keep the whole test session away from the real user data directory.

    ``get_stable_hwid()`` always uses the globally configured data dir, even
    when crypto helpers are called with a temporary ``data_dir``.  Without
    this guard, running the tests rewrites ``~/.wol_data/.keystore`` and can
    make the user's encrypted data undecryptable.
    """
    old = os.environ.get("WOL_DATA_DIR")
    tmp = tempfile.mkdtemp(prefix="wol_test_session_")
    os.environ["WOL_DATA_DIR"] = tmp
    clear_paths_cache()
    yield
    clear_paths_cache()
    if old is None:
        os.environ.pop("WOL_DATA_DIR", None)
    else:
        os.environ["WOL_DATA_DIR"] = old


@pytest.fixture
def patched_storage():
    """Point storage to a temporary directory and clean up afterwards."""
    from wol_app import ratelimit, security

    ratelimit.set_storage_backend(None)
    security.set_storage_backend(None)
    old = os.environ.get("WOL_DATA_DIR")
    tmp = tempfile.mkdtemp(prefix="wol_test_")
    os.environ["WOL_DATA_DIR"] = tmp
    clear_paths_cache()
    yield
    if old:
        os.environ["WOL_DATA_DIR"] = old
    else:
        os.environ.pop("WOL_DATA_DIR", None)
    clear_paths_cache()
    ratelimit.set_storage_backend(None)
    security.set_storage_backend(None)
