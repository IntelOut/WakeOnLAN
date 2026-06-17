"""Unit tests for Device model and AES-256-GCM encrypted storage."""

import json
import os

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from wol_app import crypto
from wol_app.models import Device
from wol_app.security import record_failure
from wol_app.storage import load_devices, save_devices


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
        assert d.to_dict() == {"name": "PC", "mac": "AA:BB:CC:DD:EE:FF", "ip": "255.255.255.255", "port": 9}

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
        orig = Device(name="PC", mac="AA:BB:CC:DD:EE:FF", ip="10.0.0.1", port=7)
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

    def test_legacy_key_migration(self, patched_storage):
        """Data encrypted with the old v0.2.x key is transparently migrated."""
        data_dir = os.environ["WOL_DATA_DIR"]
        legacy_key = crypto._derive_legacy_key(data_dir)
        aesgcm = AESGCM(legacy_key)
        plaintext = json.dumps([{"name": "OldPC", "mac": "AA:BB:CC:DD:EE:FF",
                                 "ip": "255.255.255.255", "port": 9}]).encode("utf-8")
        nonce = os.urandom(12)
        ciphertext = nonce + aesgcm.encrypt(nonce, plaintext, None)
        path = os.path.join(data_dir, "devices.json")
        with open(path, "wb") as f:
            f.write(ciphertext)
        crypto.clear_key_cache()

        devices = load_devices()
        assert len(devices) == 1
        assert devices[0].name == "OldPC"
        assert devices[0].mac == "AA:BB:CC:DD:EE:FF"

        crypto.clear_key_cache()
        reloaded = load_devices()
        assert len(reloaded) == 1
        assert reloaded[0].name == "OldPC"
