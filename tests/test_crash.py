"""Unit tests for crash log read/write/clear."""

import os

from wol_app.crash import clear, read


class TestCrashLog:
    """Tests for :mod:`wol_app.crash`."""

    def test_read_no_file(self, patched_storage):
        assert read() is None

    def test_read_empty_file(self, patched_storage):
        path = os.path.join(os.environ["WOL_DATA_DIR"], "crash.log")
        with open(path, "w", encoding="utf-8") as f:
            f.write("")
        assert read() is None

    def test_read_with_content(self, patched_storage):
        path = os.path.join(os.environ["WOL_DATA_DIR"], "crash.log")
        with open(path, "w", encoding="utf-8") as f:
            f.write("Test crash\nline2")
        content = read()
        assert content is not None
        assert "Test crash" in content

    def test_clear_removes_file(self, patched_storage):
        path = os.path.join(os.environ["WOL_DATA_DIR"], "crash.log")
        with open(path, "w", encoding="utf-8") as f:
            f.write("test")
        clear()
        assert not os.path.exists(path)

    def test_clear_no_file(self, patched_storage):
        clear()

    def test_read_after_clear(self, patched_storage):
        path = os.path.join(os.environ["WOL_DATA_DIR"], "crash.log")
        with open(path, "w", encoding="utf-8") as f:
            f.write("test")
        clear()
        assert read() is None
