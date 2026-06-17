"""Unit tests for :mod:`wol_app.crash` — crash log utilities."""

import os
import tempfile

import pytest

from wol_app.crash import CRASH_LOG, clear, read, setup_handler
from wol_app.paths import data_dir


class TestCrash:
    """Tests for crash log read/clear."""

    @pytest.fixture(autouse=True)
    def setup_crash_dir(self):
        """Point crash to a temp directory via WOL_DATA_DIR."""
        old = os.environ.get("WOL_DATA_DIR")
        tmp = tempfile.mkdtemp(prefix="wol_crash_")
        os.environ["WOL_DATA_DIR"] = tmp
        cr = os.path.join(tmp, CRASH_LOG)
        if os.path.exists(cr):
            os.remove(cr)
        yield
        if old:
            os.environ["WOL_DATA_DIR"] = old
        else:
            os.environ.pop("WOL_DATA_DIR", None)

    def test_read_returns_none_when_no_crash(self):
        assert read() is None

    def test_read_returns_content(self):
        path = os.path.join(data_dir(), CRASH_LOG)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("test error")
        content = read()
        assert content == "test error"

    def test_read_empty_file_returns_none(self):
        path = os.path.join(data_dir(), CRASH_LOG)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("   ")
        assert read() is None

    def test_clear_removes_file(self):
        path = os.path.join(data_dir(), CRASH_LOG)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("error")
        clear()
        assert not os.path.exists(path)

    def test_clear_no_file_does_not_raise(self):
        clear()

    def test_setup_handler_does_not_raise(self):
        setup_handler()
