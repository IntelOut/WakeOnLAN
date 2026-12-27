"""Unit tests for Device model and AES-256-GCM encrypted storage."""
import os
from unittest.mock import patch

import pytest

from wol_app.models import Device
from wol_app.security import record_failure
from wol_app.storage import DeviceLoadError, clear_data, load_devices, save_devices


class TestDevice:
    """Tests for :class:`wol_app.models.Device` dataclass."""

    def test_defaults(self):
        d = Device(name="Test", mac="AA:BB:CC:DD:EE:FF")
        assert d.name == "Test"
        assert d.mac == "AA:BB:CC:DD:EE:FF"
        assert d.ip == "255.255.255.255"
        assert d.port == 9

    def test_custom(self):
        d = Device(name="PC", mac="11:22:33:44:55:66", ip="10.0.0.1", port=7)
        assert d.port == 7

    def test_to_dict(self):
        d = Device(name="PC", mac="AA:BB:CC:DD:EE:FF")
        assert d.to_dict() == {"name": "PC", "mac": "AA:BB:CC:DD:EE:FF", "port": 9}

    def test_from_dict(self):
        d = Device.from_dict({"name": "PC", "mac": "AA:BB:CC:DD:EE:FF", "ip": "10.0.0.1", "port": 7})
        assert d.name == "PC"
        assert d.mac == "AA:BB:CC:DD:EE:FF"
        assert d.ip == "10.0.0.1"
        assert d.port == 7

    def test_from_dict_partial(self):
        d = Device.from_dict({"name": "X", "mac": "AA:BB:CC:DD:EE:FF"})
        assert d.ip == "255.255.255.255"
        assert d.port == 9

    def test_from_dict_empty(self):
        d = Device.from_dict({})
        assert d.name == ""
        assert d.mac == ""

    def test_roundtrip(self):
        orig = Device(name="PC", mac="AA:BB:CC:DD:EE:FF", port=7)
        assert Device.from_dict(orig.to_dict()) == orig

    def test_inequality(self):
        assert Device(name="A", mac="AA:AA:AA:AA:AA:AA") != Device(name="B", mac="BB:BB:BB:BB:BB:BB")


class TestStorage:
    """Tests for encrypted :func:`wol_app.storage.load_devices` / ``save_devices``."""

    def test_save_load(self, patched_storage):
        devs = [Device(name="PC", mac="AA:BB:CC:DD:EE:FF")]
        save_devices(devs)
        assert load_devices() == devs

    def test_empty(self, patched_storage):
        assert load_devices() == []

    def test_overwrite(self, patched_storage):
        save_devices([Device(name="A", mac="AA:AA:AA:AA:AA:AA")])
        save_devices([Device(name="B", mac="BB:BB:BB:BB:BB:BB")])
        assert load_devices() == [Device(name="B", mac="BB:BB:BB:BB:BB:BB")]

    def test_unicode(self, patched_storage):
        save_devices([Device(name="Компьютер", mac="AA:BB:CC:DD:EE:FF")])
        assert load_devices()[0].name == "Компьютер"

    def test_large(self, patched_storage):
        devs = [Device(name=f"D{i}", mac=f"AA:BB:CC:DD:EE:{i:02X}") for i in range(50)]
        save_devices(devs)
        assert load_devices() == devs

    def test_corrupted(self, patched_storage):
        path = os.path.join(os.environ["WOL_DATA_DIR"], "devices.json")
        with open(path, "wb") as f:
            f.write(b"\x00" * 100)
        with pytest.raises(DeviceLoadError):
            load_devices()
        with pytest.raises(DeviceLoadError):
            save_devices([Device(name="New", mac="AA:BB:CC:DD:EE:FF")])
        with open(path, "rb") as f:
            assert f.read() == b"\x00" * 100

    def test_save_raises_on_lockout(self, patched_storage):
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(5):
            record_failure(data_dir)
        with pytest.raises(PermissionError, match="locked out"):
            save_devices([Device(name="X", mac="AA:BB:CC:DD:EE:FF")])

    def test_existing_data_preserved_during_lockout(self, patched_storage):
        save_devices([Device(name="Safe", mac="AA:BB:CC:DD:EE:FF")])
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(5):
            record_failure(data_dir)
        with pytest.raises(PermissionError):
            save_devices([Device(name="Lost", mac="11:22:33:44:55:66")])
        path = os.path.join(os.environ["WOL_DATA_DIR"], "devices.json")
        assert os.path.exists(path)
        with open(path, "rb") as f:
            assert len(f.read()) > 0

    def test_clear_data_removes_file(self, patched_storage):
        save_devices([Device(name="Del", mac="AA:BB:CC:DD:EE:FF")])
        path = os.path.join(os.environ["WOL_DATA_DIR"], "devices.json")
        assert os.path.exists(path)
        clear_data()
        assert not os.path.exists(path)

    def test_clear_data_no_file(self, patched_storage):
        clear_data()  # should not raise

    def test_clear_data_raises_permission_error(self, patched_storage):
        save_devices([Device(name="Del", mac="AA:BB:CC:DD:EE:FF")])
        path = os.path.join(os.environ["WOL_DATA_DIR"], "devices.json")
        assert os.path.exists(path)
        with patch("wol_app.storage.os.remove", side_effect=OSError("permission denied")):
            with pytest.raises(PermissionError, match="Failed to clear"):
                clear_data()

    def test_load_devices_handles_json_decode_error(self, patched_storage):
        path = os.path.join(os.environ["WOL_DATA_DIR"], "devices.json")
        from wol_app import crypto
        with open(path, "wb") as f:
            f.write(crypto.encrypt(b"not valid json after decrypt", os.environ["WOL_DATA_DIR"]))
        with pytest.raises(DeviceLoadError):
            load_devices()

    def test_load_devices_handles_value_error(self, patched_storage):
        path = os.path.join(os.environ["WOL_DATA_DIR"], "devices.json")
        with open(path, "wb") as f:
            f.write(b"tooshort")  # < 13 bytes
        with pytest.raises(DeviceLoadError):
            load_devices()

    def test_load_devices_raises_on_lockout(self, patched_storage):
        from wol_app.storage import DecryptionLockedError
        save_devices([Device(name="A", mac="AA:BB:CC:DD:EE:FF")])
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(5):
            record_failure(data_dir)
        with pytest.raises(DecryptionLockedError):
            load_devices(raise_on_lockout=True)

    def test_load_devices_raises_on_lockout_by_default(self, patched_storage):
        save_devices([Device(name="A", mac="AA:BB:CC:DD:EE:FF")])
        data_dir = os.environ["WOL_DATA_DIR"]
        for _ in range(5):
            record_failure(data_dir)
        with pytest.raises(DeviceLoadError):
            load_devices()

    def test_save_devices_raises_on_write_error(self, patched_storage):
        devs = [Device(name="PC", mac="AA:BB:CC:DD:EE:FF")]
        # Ensure salt exists first
        from wol_app import crypto
        crypto._load_or_generate_salt(os.environ["WOL_DATA_DIR"])
        with patch("wol_app.storage.os.replace", side_effect=OSError("disk full")):
            with pytest.raises(PermissionError, match="Failed to write"):
                save_devices(devs)
