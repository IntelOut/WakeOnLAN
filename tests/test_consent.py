"""Tests for consent management."""
import os

from wol_app.consent import check_accepted, revoke_and_clean_data, write_accepted


class TestConsent:
    """Tests for :mod:`wol_app.consent`."""

    def test_not_accepted_by_default(self, patched_storage):
        assert check_accepted() is False

    def test_write_accepted(self, patched_storage):
        write_accepted()
        assert check_accepted() is True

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
