"""Unit tests for WOL packet rate-limiting."""
import os

from wol_app import ratelimit


class TestCheckSendAllowed:
    """Tests for :func:`wol_app.ratelimit.check_send_allowed`."""

    def test_allowed_on_empty(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        allowed, remaining = ratelimit.check_send_allowed(data_dir)
        assert allowed is True
        assert remaining == 10

    def test_allowed_after_sending(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(3):
            ratelimit.record_send(data_dir)
        allowed, remaining = ratelimit.check_send_allowed(data_dir)
        assert allowed is True
        assert remaining == 7

    def test_blocked_at_limit(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(10):
            ratelimit.record_send(data_dir)
        allowed, wait = ratelimit.check_send_allowed(data_dir)
        assert allowed is False
        assert wait >= 1

    def test_recovers_after_window(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(10):
            ratelimit.record_send(data_dir)
        ratelimit._send_history[data_dir].clear()
        allowed, remaining = ratelimit.check_send_allowed(data_dir)
        assert allowed is True
        assert remaining == 10

    def test_persists_to_file(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        ratelimit.record_send(data_dir)
        path = os.path.join(data_dir, ".wol_send_counter")
        assert os.path.exists(path)
        with open(path, encoding="utf-8") as f:
            assert len(f.read().strip().split(",")) == 1

    def test_loads_from_file(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(5):
            ratelimit.record_send(data_dir)
        ratelimit._send_history.pop(data_dir, None)
        allowed, remaining = ratelimit.check_send_allowed(data_dir)
        assert allowed is True
        assert remaining == 5

    def test_set_storage_backend(self) -> None:
        backend: dict[str, object] = {}
        ratelimit.set_storage_backend(backend)
        try:
            assert ratelimit._storage_backend is backend
        finally:
            ratelimit.set_storage_backend(None)
