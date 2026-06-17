"""Test fixtures for the WOL app."""

import os
import tempfile

import pytest


@pytest.fixture
def patched_storage():
    """Point storage to a temporary directory and clean up afterwards."""
    old = os.environ.get("WOL_DATA_DIR")
    tmp = tempfile.mkdtemp(prefix="wol_test_")
    os.environ["WOL_DATA_DIR"] = tmp
    yield
    if old:
        os.environ["WOL_DATA_DIR"] = old
    else:
        os.environ.pop("WOL_DATA_DIR", None)
