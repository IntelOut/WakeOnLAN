"""Unit tests for :mod:`wol_app.security` — decryption rate-limiting."""

import os
import time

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
