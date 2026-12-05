"""Unit tests for crash log read/write/clear — including setup_handler edge cases."""
import os
import sys
from unittest.mock import MagicMock, patch

from wol_app.crash import clear, read, setup_handler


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

    def test_setup_handler_installs_hook(self, patched_storage):
        setup_handler()
        assert sys.excepthook is not None

    def test_excepthook_writes_log(self, patched_storage):
        setup_handler()
        # Trigger excepthook via a fake exception
        try:
            raise ValueError("test crash")
        except ValueError:
            sys.excepthook(*sys.exc_info())
        path = os.path.join(os.environ["WOL_DATA_DIR"], "crash.log")
        assert os.path.exists(path)
        content = read()
        assert content is not None
        assert "ValueError" in content
        assert "test crash" in content

    def test_read_returns_none_on_permission_error(self, patched_storage):
        with patch("builtins.open", side_effect=PermissionError("denied")):
            result = read()
            assert result is None

    def test_clear_handles_permission_error(self, patched_storage):
        path = os.path.join(os.environ["WOL_DATA_DIR"], "crash.log")
        with open(path, "w", encoding="utf-8") as f:
            f.write("test")
        with patch("os.remove", side_effect=PermissionError("denied")):
            clear()  # should not raise

    def test_setup_handler_handles_makedirs_error(self, patched_storage):
        with patch("os.makedirs", side_effect=PermissionError("denied")):
            setup_handler()  # should not raise

    def test_crash_log_content_format(self, patched_storage):
        setup_handler()
        try:
            raise RuntimeError("boom")
        except RuntimeError:
            sys.excepthook(*sys.exc_info())
        path = os.path.join(os.environ["WOL_DATA_DIR"], "crash.log")
        with open(path, encoding="utf-8") as f:
            content = f.read()
        assert "===" in content
        assert "RuntimeError" in content

    def test_handler_catches_write_error(self, patched_storage):
        setup_handler()
        with patch("builtins.open", side_effect=OSError("disk full")):
            try:
                raise ValueError("no write")
            except ValueError:
                sys.excepthook(*sys.exc_info())

    def test_handler_catches_permission_error(self, patched_storage):
        setup_handler()
        with patch("builtins.open", side_effect=PermissionError("denied")):
            try:
                raise ValueError("no perm")
            except ValueError:
                sys.excepthook(*sys.exc_info())

    def test_read_with_permission_error_returns_none(self, patched_storage):
        path = os.path.join(os.environ["WOL_DATA_DIR"], "crash.log")
        with open(path, "w", encoding="utf-8") as f:
            f.write("some content")
        with patch("builtins.open", side_effect=PermissionError("denied")):
            result = read()
            assert result is None