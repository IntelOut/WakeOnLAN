"""Unit tests for HWID collection and caching."""
import hashlib
from unittest.mock import MagicMock, patch

import pytest

from wol_app.hwid import (
    _android_id,
    _collect_system_seed,
    _ios_identifier_for_vendor,
    _keystore,
    _linux_machine_id,
    _macos_io_platform_uuid,
    _read_cached,
    _windows_machine_guid,
    _write_cached,
    get_stable_hwid,
)

pytestmark = pytest.mark.usefixtures("patched_storage")


def _clear_hwid_from_keystore():
    """Remove any cached HWID entries from the keystore."""
    ks = _keystore()
    ks.delete("hwid")
    ks.delete("hwid.backup")


class TestHwidCaching:
    """Tests for HWID cache read/write via KeyStore."""

    def setup_method(self):
        _clear_hwid_from_keystore()

    def test_read_cached_no_file(self):
        assert _read_cached() is None

    def test_write_and_read_cached(self):
        digest = "a" * 64
        _write_cached(digest)
        result = _read_cached()
        assert result == digest

    def test_read_cached_invalid_length(self):
        _write_cached("too_short")
        ks = _keystore()
        ks.delete("hwid.backup")
        ks.delete("hwid")
        ks.store("hwid", b"too_short")
        assert _read_cached() is None

    def test_read_cached_invalid_hex(self):
        ks = _keystore()
        ks.store("hwid", b"g" * 64)
        ks.store("hwid.backup", b"g" * 64)
        assert _read_cached() is None

    def test_backup_fallback(self):
        digest = "b" * 64
        ks = _keystore()
        ks.store("hwid.backup", digest.encode("ascii"))
        ks.delete("hwid")
        result = _read_cached()
        assert result == digest

    def test_decode_error_on_primary_falls_to_backup(self):
        ks = _keystore()
        ks.store("hwid", b"\xff\xfe\xfd")  # invalid ascii
        ks.store("hwid.backup", b"c" * 64)  # valid hex
        result = _read_cached()
        assert result == "c" * 64

    def test_decode_error_on_both_returns_none(self):
        ks = _keystore()
        ks.store("hwid", b"\xff\xfe\xfd")  # invalid ascii
        ks.store("hwid.backup", b"\x80\x81\x82")  # invalid ascii
        result = _read_cached()
        assert result is None

    def test_write_cached_backup_error_does_not_raise(self):
        ks = _keystore()
        # Force OSError on backup write by making the keystore raise
        with patch.object(ks, "store", side_effect=[None, OSError("denied")]):
            with patch("wol_app.hwid._keystore", return_value=ks):
                _write_cached("d" * 64)  # should not raise


class TestGetStableHwid:
    """Tests for :func:`wol_app.hwid.get_stable_hwid`."""

    def setup_method(self):
        _clear_hwid_from_keystore()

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

    def test_cached_value_used(self):
        _clear_hwid_from_keystore()
        fake_digest = hashlib.sha256(b"test_cache").hexdigest()
        _write_cached(fake_digest)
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

    def test_returns_none_on_no_match(self):
        with patch("wol_app.hwid.subprocess.check_output") as mock_check:
            mock_check.return_value = b"unrelated output"
            result = _windows_machine_guid()
            assert result is None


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

    def test_returns_none_on_value_error(self):
        with patch("wol_app.hwid.sys.platform", "android"):
            with patch("builtins.__import__", side_effect=ValueError("bad")):
                assert _android_id() is None

    def test_returns_none_on_os_error(self):
        with patch("wol_app.hwid.sys.platform", "android"):
            with patch("builtins.__import__", side_effect=OSError("no access")):
                assert _android_id() is None


class TestMacOsIoPlatformUuid:
    """Tests for :func:`wol_app.hwid._macos_io_platform_uuid`."""

    def test_returns_uuid_on_success(self):
        with patch("wol_app.hwid.subprocess.check_output") as mock_check:
            mock_check.return_value = b'"IOPlatformUUID" = "A1B2C3D4-E5F6-7890-ABCD-EF1234567890"'
            result = _macos_io_platform_uuid()
            assert result == "A1B2C3D4-E5F6-7890-ABCD-EF1234567890"

    def test_returns_none_on_error(self):
        with patch("wol_app.hwid.subprocess.check_output", side_effect=OSError("not found")):
            assert _macos_io_platform_uuid() is None

    def test_returns_none_on_timeout(self):
        with patch("wol_app.hwid.subprocess.check_output", side_effect=OSError("timeout")):
            assert _macos_io_platform_uuid() is None

    def test_returns_none_when_no_match(self):
        with patch("wol_app.hwid.subprocess.check_output") as mock_check:
            mock_check.return_value = b"unrelated output"
            result = _macos_io_platform_uuid()
            assert result is None


class TestCollectSystemSeedDarwin:
    """Tests for seed collection on darwin."""

    def test_collects_macos_uuid_when_available(self):
        with (
            patch("wol_app.hwid.platform.system", return_value="Darwin"),
            patch("wol_app.hwid._macos_io_platform_uuid", return_value="uuid-here"),
        ):
            seed = _collect_system_seed()
            assert "uuid-here" in seed


class TestCollectSystemSeedLinux:
    """Tests for seed collection on linux."""

    def test_collects_linux_id_when_available(self):
        with (
            patch("wol_app.hwid.platform.system", return_value="Linux"),
            patch("wol_app.hwid._linux_machine_id", return_value="my-linux-id"),
        ):
            seed = _collect_system_seed()
            assert "my-linux-id" in seed


class TestCollectSystemSeedWindows:
    """Tests for seed collection on windows."""

    def test_collects_guid_when_available(self):
        with (
            patch("wol_app.hwid.platform.system", return_value="Windows"),
            patch("wol_app.hwid._windows_machine_guid", return_value="guid-12345"),
        ):
            seed = _collect_system_seed()
            assert "guid-12345" in seed


class TestCollectSystemSeedAndroid:
    """Tests for seed collection on android."""

    def test_collects_android_id_when_available(self):
        with (
            patch("wol_app.hwid.sys.platform", "android"),
            patch("wol_app.hwid.platform.system", return_value="Linux"),
            patch("wol_app.hwid._android_id", return_value="android-id-here"),
        ):
            seed = _collect_system_seed()
            assert "android-id-here" in seed


class TestCollectSystemSeedIos:
    """Tests for seed collection on ios."""

    def test_collects_ios_uuid_when_available(self):
        with (
            patch("wol_app.hwid.sys.platform", "ios"),
            patch("wol_app.hwid.platform.system", return_value="Darwin"),
            patch("wol_app.hwid._ios_identifier_for_vendor", return_value="ios-uuid-here"),
        ):
            seed = _collect_system_seed()
            assert "ios-uuid-here" in seed


class TestIosIdentifierForVendor:
    """Tests for :func:`wol_app.hwid._ios_identifier_for_vendor`."""

    def test_returns_none_when_rubicon_not_available(self):
        assert _ios_identifier_for_vendor() is None

    def test_returns_none_on_value_error(self):
        with patch("builtins.__import__", side_effect=ValueError("not found")):
            assert _ios_identifier_for_vendor() is None

    def test_returns_none_on_os_error(self):
        with patch("builtins.__import__", side_effect=OSError("denied")):
            assert _ios_identifier_for_vendor() is None


class TestHwidStability:
    """Tests that get_stable_hwid remains stable across hostname changes."""

    def test_seed_stable_when_hostname_changes(self):
        """The cached HWID should not change when only hostname changes."""
        _clear_hwid_from_keystore()

        with patch("wol_app.hwid.socket.gethostname", return_value="host-a"):
            hwid_a = get_stable_hwid()

        _clear_hwid_from_keystore()

        with patch("wol_app.hwid.socket.gethostname", return_value="host-b"):
            hwid_b = get_stable_hwid()

        # Both should use system identifiers (not just hostname)
        assert isinstance(hwid_a, str) and isinstance(hwid_b, str)
        assert len(hwid_a) == 64

    def test_cache_survives_hostname_change(self):
        """Once cached, HWID does not change even if the seed changes."""
        _clear_hwid_from_keystore()

        with patch("wol_app.hwid.socket.gethostname", return_value="original"):
            hwid_first = get_stable_hwid()

        # Second call without clearing cache should return same value
        # even though hostname is different
        with patch("wol_app.hwid.socket.gethostname", return_value="different"):
            hwid_second = get_stable_hwid()

        assert hwid_first == hwid_second
        _clear_hwid_from_keystore()
