"""Tests for consent management."""
import os

import pytest

from wol_app.consent import check_accepted, revoke_and_clean_data, write_accepted


class TestConsent:
    """Tests for :mod:`wol_app.consent`."""

    def test_not_accepted_by_default(self, patched_storage):
        assert check_accepted() is False

    def test_write_accepted(self, patched_storage):
        write_accepted()
        assert check_accepted() is True

    def test_write_failure_does_not_accept(self, patched_storage, monkeypatch):
        from wol_app import consent

        def fail(*args, **kwargs):
            raise PermissionError("read only")

        monkeypatch.setattr("builtins.open", fail)
        with pytest.raises(PermissionError):
            consent.write_accepted()
        assert check_accepted() is False

    def test_revoke_clears_consent(self, patched_storage):
        write_accepted()
        assert check_accepted() is True
        revoke_and_clean_data()
        assert check_accepted() is False

    def test_revoke_clears_device_data(self, patched_storage):
        from wol_app.models import Device
        from wol_app.storage import load_devices, save_devices
        save_devices([Device(name="Test", mac="AA:BB:CC:DD:EE:FF")])
        assert len(load_devices()) == 1
        revoke_and_clean_data()
        assert len(load_devices()) == 0

    def test_double_revoke_is_safe(self, patched_storage):
        revoke_and_clean_data()
        revoke_and_clean_data()  # should not raise

    def test_revoke_clears_crash_log(self, patched_storage):
        path = os.path.join(os.environ["WOL_DATA_DIR"], "crash.log")
        with open(path, "w", encoding="utf-8") as f:
            f.write("test crash")
        from wol_app.crash import read
        assert read() is not None
        revoke_and_clean_data()
        assert read() is None

    def test_revoke_clears_keystore(self, patched_storage):
        from wol_app.hwid import _keystore
        ks = _keystore()
        ks.store("hwid", b"test")
        revoke_and_clean_data()
        assert ks.load("hwid") is None

    def test_revoke_clears_salt(self, patched_storage):
        from wol_app.hwid import _keystore
        ks = _keystore()
        ks.store("salt", b"test_salt")
        ks.store("salt.backup", b"test_salt")
        revoke_and_clean_data()
        assert ks.load("salt") is None
        assert ks.load("salt.backup") is None

    def test_revoke_removes_legacy_and_counter_files(self, patched_storage):
        directory = os.environ["WOL_DATA_DIR"]
        names = (".decrypt_counter", ".wol_send_counter", ".salt", ".hwid", ".salt.backup")
        for name in names:
            with open(os.path.join(directory, name), "w", encoding="utf-8") as f:
                f.write("test")
        revoke_and_clean_data()
        assert all(not os.path.exists(os.path.join(directory, name)) for name in names)

    def test_revoke_reports_partial_failure(self, patched_storage, monkeypatch):
        from wol_app import security

        def fail(_directory):
            raise PermissionError("denied")

        monkeypatch.setattr(security, "clear_counter", fail)
        with pytest.raises(OSError, match="Could not remove all"):
            revoke_and_clean_data()
