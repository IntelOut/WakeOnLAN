"""Unit tests for Device model and AES-256-GCM encrypted storage."""

import os

import pytest

from wol_app.models import Device
from wol_app.paths import data_dir
from wol_app.security import record_failure
from wol_app.storage import clear_all_data, load_devices, save_devices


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
        assert load_devices() == []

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

    def test_clear_all_data_removes_keys_and_counters(self, patched_storage):
        save_devices([Device(name="PC", mac="AA:BB:CC:DD:EE:FF")])
        directory = data_dir()
        crash_path = os.path.join(directory, "crash.log")
        with open(crash_path, "w", encoding="utf-8") as f:
            f.write("test crash")

        clear_all_data()

        for name in (
            "devices.json",
            ".salt",
            ".salt.backup",
            ".hwid",
            ".hwid.backup",
            ".decrypt_counter",
            ".wol_send_counter",
            "crash.log",
        ):
            assert not os.path.exists(os.path.join(directory, name))
        assert load_devices() == []

    def test_save_after_clear_all_data(self, patched_storage):
        save_devices([Device(name="Old", mac="AA:BB:CC:DD:EE:FF")])
        clear_all_data()
        save_devices([Device(name="New", mac="11:22:33:44:55:66")])
        assert load_devices() == [Device(name="New", mac="11:22:33:44:55:66")]
