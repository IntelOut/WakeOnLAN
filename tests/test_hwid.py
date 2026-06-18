"""Unit tests for HWID collection and caching."""

import hashlib
import os
from unittest.mock import MagicMock, patch

from wol_app.hwid import (
    _android_id,
    _collect_system_seed,
    _linux_machine_id,
    _read_cached,
    _windows_machine_guid,
    _write_cached,
    get_stable_hwid,
)


class TestHwidCaching:
    """Tests for HWID cache read/write."""

    def test_read_cached_no_file(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        assert _read_cached(data_dir) is None

    def test_write_and_read_cached(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        digest = "a" * 64
        _write_cached(data_dir, digest)
        result = _read_cached(data_dir)
        assert result == digest

    def test_read_cached_invalid_length(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        _write_cached(data_dir, "too_short")
        os.remove(os.path.join(data_dir, ".hwid.backup"))
        assert _read_cached(data_dir) is None

    def test_read_cached_invalid_hex(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        _write_cached(data_dir, "g" * 64)
        os.remove(os.path.join(data_dir, ".hwid.backup"))
        assert _read_cached(data_dir) is None

    def test_backup_fallback(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        digest = "b" * 64
        os.makedirs(data_dir, exist_ok=True)
        backup_path = os.path.join(data_dir, ".hwid.backup")
        with open(backup_path, "w", encoding="utf-8") as f:
            f.write(digest)
        primary_path = os.path.join(data_dir, ".hwid")
        if os.path.exists(primary_path):
            os.remove(primary_path)
        result = _read_cached(data_dir)
        assert result == digest
        assert os.path.exists(primary_path)


class TestGetStableHwid:
    """Tests for :func:`wol_app.hwid.get_stable_hwid`."""

    def test_returns_string(self):
        hwid = get_stable_hwid()
        assert isinstance(hwid, str)
        assert len(hwid) == 64

    def test_deterministic_within_process(self):
        hwid1 = get_stable_hwid()
        hwid2 = get_stable_hwid()
        assert hwid1 == hwid2

    def test_returns_hex_string(self):
        hwid = get_stable_hwid()
        assert all(c in "0123456789abcdef" for c in hwid)

    def test_cached_value_used(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        fake_digest = hashlib.sha256(b"test_cache").hexdigest()
        _write_cached(data_dir, fake_digest)
        hwid = get_stable_hwid()
        assert hwid == fake_digest


class TestCollectSystemSeed:
    """Tests for :func:`wol_app.hwid._collect_system_seed`."""

    def test_returns_string(self):
        seed = _collect_system_seed()
        assert isinstance(seed, str)
        assert len(seed) > 0

    def test_contains_platform(self):
        import sys
        seed = _collect_system_seed()
        assert sys.platform in seed

    def test_deterministic_within_process(self):
        seed1 = _collect_system_seed()
        seed2 = _collect_system_seed()
        assert seed1 == seed2


class TestWindowsMachineGuid:
    """Tests for :func:`wol_app.hwid._windows_machine_guid`."""

    def test_returns_guid_on_success(self):
        with patch("wol_app.hwid.subprocess.check_output") as mock_check:
            mock_check.return_value = (
                b"\r\nHKEY_LOCAL_MACHINE\\SOFTWARE\\Microsoft\\Cryptography\r\n"
                b"    MachineGuid    REG_SZ    A1B2C3D4-E5F6-7890-ABCD-EF1234567890\r\n"
            )
            result = _windows_machine_guid()
            assert result == "A1B2C3D4-E5F6-7890-ABCD-EF1234567890"

    def test_returns_none_on_registry_error(self):
        with patch("wol_app.hwid.subprocess.check_output", side_effect=OSError("not found")):
            assert _windows_machine_guid() is None

    def test_returns_none_on_timeout(self):
        with patch("wol_app.hwid.subprocess.check_output", side_effect=OSError("timeout")):
            assert _windows_machine_guid() is None


class TestLinuxMachineId:
    """Tests for :func:`wol_app.hwid._linux_machine_id`."""

    def test_returns_id_on_success(self):
        with patch("builtins.open", MagicMock()) as mock_open:
            mock_file = MagicMock()
            mock_file.__enter__.return_value.read.return_value = "abc123def456\n"
            mock_open.return_value = mock_file
            result = _linux_machine_id()
            assert result == "abc123def456"

    def test_returns_none_on_missing_file(self):
        with patch("builtins.open", side_effect=OSError("no such file")):
            assert _linux_machine_id() is None

    def test_returns_none_on_empty_file(self):
        with patch("builtins.open", MagicMock()) as mock_open:
            mock_file = MagicMock()
            mock_file.__enter__.return_value.read.return_value = ""
            mock_open.return_value = mock_file
            assert _linux_machine_id() is None


class TestAndroidId:
    """Tests for :func:`wol_app.hwid._android_id`."""

    def test_returns_none_when_android_not_available(self):
        assert _android_id() is None
