"""Unit tests for WOL packet rate-limiting."""
import os
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from wol_app import ratelimit


class TestCheckSendAllowed:
    """Tests for :func:`wol_app.ratelimit.check_send_allowed`."""

    def test_atomic_packet_reservations(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: ratelimit.reserve_packets(data_dir, 3), range(20)))
        assert sum(allowed for allowed, _ in results) == 3
        assert ratelimit.check_send_allowed(data_dir, 3)[0] is False
        assert ratelimit.check_send_allowed(data_dir, 1) == (True, 1)

    def test_reservation_expires_at_window_boundary(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        with patch("wol_app.ratelimit.time.time", return_value=100):
            assert ratelimit.reserve_packets(data_dir, 10) == (True, 0)
        with patch("wol_app.ratelimit.time.time", return_value=159.1):
            assert ratelimit.reserve_packets(data_dir, 3) == (False, 1)
        with patch("wol_app.ratelimit.time.time", return_value=160):
            assert ratelimit.reserve_packets(data_dir, 3) == (True, 7)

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

    def test_read_from_file_corrupted(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        path = os.path.join(data_dir, ".wol_send_counter")
        with open(path, "w", encoding="utf-8") as f:
            f.write("not_a_float")
        result = ratelimit._read_from_file(data_dir)
        assert result == []

    def test_read_from_file_os_error(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        with patch("builtins.open", side_effect=OSError("no access")):
            result = ratelimit._read_from_file(data_dir)
            assert result == []

    def test_write_to_file_handles_os_error(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        with patch("builtins.open", side_effect=OSError("no space")):
            ratelimit._write_to_file(data_dir, [1.0, 2.0])

    def test_write_to_file_directory_error(self, patched_storage):
        with patch("os.makedirs", side_effect=OSError("denied")):
            ratelimit._write_to_file("/nonexistent/path", [1.0])

    def test_storage_backend_set_on_record_send(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        class _FakeBackend:
            data = {}
            def get(self, key):
                return self.data.get(key)
            def set(self, key, value):
                self.data[key] = value
        ratelimit.set_storage_backend(_FakeBackend())
        try:
            ratelimit.record_send(data_dir)
            assert "wol_send_history" in ratelimit._storage_backend.data
        finally:
            ratelimit.set_storage_backend(None)

    def test_storage_backend_set_error_on_record_send(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        class _BadBackend:
            def set(self, key, value):
                raise TypeError("cannot persist")
            def get(self, key):
                return None
        ratelimit.set_storage_backend(_BadBackend())
        try:
            ratelimit.record_send(data_dir)
        finally:
            ratelimit.set_storage_backend(None)
