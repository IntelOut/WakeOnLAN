"""Test fixtures for the WOL app."""

import os
import tempfile

import pytest

from wol_app.paths import clear_cache as clear_paths_cache


@pytest.fixture
def patched_storage():
    """Point storage to a temporary directory and clean up afterwards."""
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
