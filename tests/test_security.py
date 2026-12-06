"""Unit tests for :mod:`wol_app.security` — decryption rate-limiting."""
import os
import time
from unittest.mock import patch

from wol_app import security


class TestDecryptionRateLimit:
    """Tests for decryption rate-limiting."""

    def test_allowed_by_default(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        assert security.check_decryption_allowed(data_dir) is True

    def test_allowed_after_few_failures(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(3):
            security.record_failure(data_dir)
        assert security.check_decryption_allowed(data_dir) is True

    def test_blocked_after_five_failures(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(5):
            security.record_failure(data_dir)
        assert security.check_decryption_allowed(data_dir) is False

    def test_recovers_after_lockout(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(5):
            security.record_failure(data_dir)
        assert security.check_decryption_allowed(data_dir) is False
        security._cache[data_dir] = (5, time.time() - 120, False)
        assert security.check_decryption_allowed(data_dir) is True

    def test_success_resets_counter(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(4):
            security.record_failure(data_dir)
        assert security.check_decryption_allowed(data_dir) is True
        security.record_success(data_dir)
        assert security._cache[data_dir][0] == 0
        assert security.check_decryption_allowed(data_dir) is True

    def test_persists_to_file(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        security.record_failure(data_dir)
        path = os.path.join(data_dir, ".decrypt_counter")
        assert os.path.exists(path)
        with open(path, encoding="utf-8") as f:
            count, ts = f.read().strip().split(",")
            assert int(count) == 1
            assert float(ts) > 0

    def test_loads_from_file(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(3):
            security.record_failure(data_dir)
        security._cache.pop(data_dir, None)
        allowed = security.check_decryption_allowed(data_dir)
        assert allowed is True

    def test_blocked_after_five_failures_from_file(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(5):
            security.record_failure(data_dir)
        security._cache.pop(data_dir, None)
        assert security.check_decryption_allowed(data_dir) is False

    def test_counter_file_updated_on_failure(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for i in range(5):
            security.record_failure(data_dir)
            path = os.path.join(data_dir, ".decrypt_counter")
            with open(path, encoding="utf-8") as f:
                count, _ = f.read().strip().split(",")
                assert int(count) == i + 1

    def test_counter_file_cleared_on_success(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(3):
            security.record_failure(data_dir)
        security.record_success(data_dir)
        path = os.path.join(data_dir, ".decrypt_counter")
        with open(path, encoding="utf-8") as f:
            count, ts = f.read().strip().split(",")
            assert int(count) == 0
            assert float(ts) == 0.0

    def test_set_storage_backend(self):
        backend = {}
        security.set_storage_backend(backend)
        try:
            assert security._storage_backend is backend
        finally:
            security.set_storage_backend(None)

    def test_client_storage_backend_persists_counter(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        class _FakeBackend:
            data = {}
            def get(self, key):
                return self.data.get(key)
            def set(self, key, value):
                self.data[key] = value
        fake = _FakeBackend()
        security.set_storage_backend(fake)
        try:
            for _ in range(5):
                security.record_failure(data_dir)
            assert fake.get("wol_decrypt_counter") is not None
            assert fake.get("wol_decrypt_counter").startswith("5,")
        finally:
            security.set_storage_backend(None)

    def test_lockout_expires_and_success_resets(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(5):
            security.record_failure(data_dir)
        assert security.check_decryption_allowed(data_dir) is False
        security._cache[data_dir] = (5, time.time() - 120, False)
        assert security.check_decryption_allowed(data_dir) is True

    def test_read_counter_with_storage_backend(self, patched_storage):
        """Hit the _read_counter storage backend branch."""
        data_dir = os.environ["WOL_DATA_DIR"]
        class _Backend:
            def get(self, key):
                return "3,1000.0"
            def set(self, key, value):
                pass
        security.set_storage_backend(_Backend())
        try:
            security._cache.pop(data_dir, None)
            allowed = security.check_decryption_allowed(data_dir)
            assert allowed is True  # 3 < 5
        finally:
            security.set_storage_backend(None)

    def test_read_counter_backend_returns_invalid_value(self, patched_storage):
        """Hit the fallback path when storage backend returns garbage."""
        data_dir = os.environ["WOL_DATA_DIR"]
        class _BadBackend:
            def get(self, key):
                return "not_a_valid_counter"
            def set(self, key, value):
                pass
        security.set_storage_backend(_BadBackend())
        try:
            security._cache.pop(data_dir, None)
            # Falls back to file read (which is 0, 0.0)
            assert security.check_decryption_allowed(data_dir) is True
        finally:
            security.set_storage_backend(None)

    def test_write_counter_storage_backend_error(self, patched_storage):
        """Hit the write counter error path."""
        data_dir = os.environ["WOL_DATA_DIR"]
        class _BadBackend:
            def set(self, key, value):
                raise TypeError("no persist")
            def get(self, key):
                return None
        security.set_storage_backend(_BadBackend())
        try:
            security.record_failure(data_dir)  # should not raise
            assert security.check_decryption_allowed(data_dir) is True
        finally:
            security.set_storage_backend(None)

    def test_read_counter_file_corrupted(self, patched_storage):
        """Hit the file read error path."""
        data_dir = os.environ["WOL_DATA_DIR"]
        path = os.path.join(data_dir, ".decrypt_counter")
        with open(path, "w", encoding="utf-8") as f:
            f.write("not_a_number")
        count, ts = security._read_from_file(data_dir)
        assert count == 0
        assert ts == 0.0

    def test_read_counter_file_corrupted_empty(self, patched_storage):
        """Hit the file read error path with empty content."""
        data_dir = os.environ["WOL_DATA_DIR"]
        path = os.path.join(data_dir, ".decrypt_counter")
        with open(path, "w", encoding="utf-8") as f:
            f.write("")
        count, ts = security._read_from_file(data_dir)
        assert count == 0
        assert ts == 0.0

    def test_write_to_file_directory_error(self, patched_storage):
        """Ensure _write_to_file handles directory creation failure."""
        with patch("os.makedirs", side_effect=OSError("denied")):
            security._write_to_file("/nonexistent/path", 1, time.time())  # should not raise

    def test_read_counter_storage_backend_returns_none(self, patched_storage):
        """When storage backend returns None, falls through to file read."""
        data_dir = os.environ["WOL_DATA_DIR"]
        class _NoneBackend:
            def get(self, key):
                return None
            def set(self, key, value):
                pass
        security.set_storage_backend(_NoneBackend())
        try:
            security._cache.pop(data_dir, None)
            allowed = security.check_decryption_allowed(data_dir)
            assert allowed is True  # file is 0,0
        finally:
            security.set_storage_backend(None)


class TestConcurrentRateLimit:
    """Tests that record_failure is thread-safe under concurrent access."""

    def test_concurrent_failures_no_lost_increments(self, patched_storage):
        import concurrent.futures
        data_dir = os.environ["WOL_DATA_DIR"]
        security._cache[data_dir] = (0, 0.0, True)

        def record():
            security.record_failure(data_dir)
            return security._cache.get(data_dir, (0, 0.0, False))[0]

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            results = list(ex.map(lambda _: record(), range(8)))

        final_count = results[-1]
        assert final_count >= 8, f"Expected >= 8, got {final_count}"
        cached_count, _, _ = security._cache[data_dir]
        assert cached_count == final_count
