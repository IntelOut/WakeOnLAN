"""Unit tests for :mod:`wol_app.keystore` — platform-secure storage abstraction."""
import os
import tempfile
from unittest.mock import patch

import pytest

from wol_app.keystore import (
    KeyStore,
    _AndroidKeystore,
    _Backend,
    _FileFallback,
    _IosKeychain,
)

# ── FileFallback tests ─────────────────────────────────────────────────────

@pytest.fixture
def tmp_dir():
    d = tempfile.mkdtemp(prefix="wol_keystore_")
    yield d


class TestFileFallback:
    """Tests for the desktop file-based fallback backend."""

    def test_store_and_load(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        ks.store("test_key", b"secret_material")
        assert ks.load("test_key") == b"secret_material"

    def test_load_missing(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        assert ks.load("nonexistent") is None

    def test_delete(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        ks.store("test_key", b"data")
        ks.delete("test_key")
        assert ks.load("test_key") is None

    def test_delete_nonexistent(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        ks.delete("nonexistent")  # should not raise

    def test_overwrite(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        ks.store("key", b"first")
        ks.store("key", b"second")
        assert ks.load("key") == b"second"

    def test_multiple_keys(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        ks.store("a", b"value_a")
        ks.store("b", b"value_b")
        assert ks.load("a") == b"value_a"
        assert ks.load("b") == b"value_b"

    def test_empty_material(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        ks.store("empty", b"")
        assert ks.load("empty") == b""

    def test_binary_material(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        data = bytes(range(256))
        ks.store("binary", data)
        assert ks.load("binary") == data

    def test_large_material(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        data = os.urandom(1024 * 10)
        ks.store("large", data)
        assert ks.load("large") == data

    def test_is_not_hardware_backed(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        assert ks.is_hardware_backed is False

    def test_backup_entry_created(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        ks.store("salt", b"salt_value")
        assert ks.load("salt.backup") is None  # fallback doesn't auto-backup

    def test_corrupted_file_returns_none(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        ks.store("bad", b"original")
        ks.delete("bad")
        path = os.path.join(tmp_dir, ".keystore", "bad.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("not json")
        assert ks.load("bad") is None

    def test_keystore_dir_created_automatically(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        ks.store("key", b"v")
        assert os.path.exists(os.path.join(tmp_dir, ".keystore"))

    def test_delete_removes_file(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        ks.store("key", b"v")
        path = os.path.join(tmp_dir, ".keystore", "key.json")
        assert os.path.exists(path)
        ks.delete("key")
        assert not os.path.exists(path)

    def test_is_hardware_backed_method(self, tmp_dir):
        ks = KeyStore(tmp_dir)
        assert not ks.is_hardware_backed


class TestAndroidKeystoreBackend:
    """Tests for _AndroidKeystore backend (via direct instantiation)."""

    def test_store_and_load(self, tmp_dir):
        ks = _AndroidKeystore(tmp_dir)
        ks.store("key", b"data")
        assert ks.load("key") == b"data"

    def test_load_missing(self, tmp_dir):
        ks = _AndroidKeystore(tmp_dir)
        assert ks.load("nonexistent") is None

    def test_delete(self, tmp_dir):
        ks = _AndroidKeystore(tmp_dir)
        ks.store("k", b"v")
        ks.delete("k")
        assert ks.load("k") is None

    def test_is_not_hardware_backed(self, tmp_dir):
        ks = _AndroidKeystore(tmp_dir)
        assert ks.is_hardware_backed() is False

    def test_overwrite(self, tmp_dir):
        ks = _AndroidKeystore(tmp_dir)
        ks.store("k", b"first")
        ks.store("k", b"second")
        assert ks.load("k") == b"second"

    def test_persists_across_instances(self, tmp_dir):
        _AndroidKeystore(tmp_dir).store("k", b"durable")
        assert _AndroidKeystore(tmp_dir).load("k") == b"durable"


class TestIosKeychainBackend:
    """Tests for _IosKeychain backend (via direct instantiation)."""

    def test_store_and_load(self, tmp_dir):
        ks = _IosKeychain(tmp_dir)
        ks.store("key", b"data")
        assert ks.load("key") == b"data"

    def test_load_missing(self, tmp_dir):
        ks = _IosKeychain(tmp_dir)
        assert ks.load("nonexistent") is None

    def test_delete(self, tmp_dir):
        ks = _IosKeychain(tmp_dir)
        ks.store("k", b"v")
        ks.delete("k")
        assert ks.load("k") is None

    def test_is_not_hardware_backed(self, tmp_dir):
        ks = _IosKeychain(tmp_dir)
        assert ks.is_hardware_backed() is False

    def test_overwrite(self, tmp_dir):
        ks = _IosKeychain(tmp_dir)
        ks.store("k", b"first")
        ks.store("k", b"second")
        assert ks.load("k") == b"second"

    def test_persists_across_instances(self, tmp_dir):
        _IosKeychain(tmp_dir).store("k", b"durable")
        assert _IosKeychain(tmp_dir).load("k") == b"durable"


class TestBackendAbstract:
    """Tests for the abstract _Backend interface."""

    def test_store_raises_not_implemented(self):
        b = _Backend()
        with pytest.raises(NotImplementedError):
            b.store("k", b"v")

    def test_load_raises_not_implemented(self):
        b = _Backend()
        with pytest.raises(NotImplementedError):
            b.load("k")

    def test_delete_raises_not_implemented(self):
        b = _Backend()
        with pytest.raises(NotImplementedError):
            b.delete("k")

    def test_is_hardware_backed_returns_false(self):
        b = _Backend()
        assert b.is_hardware_backed() is False


class TestKeyStorePlatformSelection:
    """Tests that KeyStore selects the right backend based on sys.platform."""

    def test_android_platform(self):
        with patch("wol_app.keystore.sys.platform", "android"):
            ks = KeyStore("/tmp")
            assert isinstance(ks._impl, _AndroidKeystore)

    def test_ios_platform(self):
        with patch("wol_app.keystore.sys.platform", "ios"):
            ks = KeyStore("/tmp")
            assert isinstance(ks._impl, _IosKeychain)

    def test_desktop_platform(self):
        with patch("wol_app.keystore.sys.platform", "darwin"):
            ks = KeyStore("/tmp")
            assert isinstance(ks._impl, _FileFallback)

    def test_windows_platform(self):
        with patch("wol_app.keystore.sys.platform", "win32"):
            ks = KeyStore("/tmp")
            assert isinstance(ks._impl, _FileFallback)
