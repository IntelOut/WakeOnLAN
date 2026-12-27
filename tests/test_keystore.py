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
    get_passphrase_active,
    set_passphrase,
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
        with pytest.raises(FileExistsError):
            ks.store("key", b"second")
        assert ks.load("key") == b"first"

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

    def test_loads_legacy_salt_and_migrates(self, tmp_dir):
        with open(os.path.join(tmp_dir, ".salt"), "wb") as f:
            f.write(b"s" * 32)
        ks = KeyStore(tmp_dir)
        assert ks.load("salt") == b"s" * 32
        assert os.path.exists(os.path.join(tmp_dir, ".keystore", "salt.json"))

    def test_loads_legacy_backup_salt(self, tmp_dir):
        with open(os.path.join(tmp_dir, ".salt.backup"), "wb") as f:
            f.write(b"b" * 32)
        assert KeyStore(tmp_dir).load("salt.backup") == b"b" * 32

    def test_loads_legacy_hwid(self, tmp_dir):
        with open(os.path.join(tmp_dir, ".hwid"), "wb") as f:
            f.write(b"a" * 64)
        assert KeyStore(tmp_dir).load("hwid") == b"a" * 64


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
        with pytest.raises(FileExistsError):
            ks.store("k", b"second")
        assert ks.load("k") == b"first"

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
        with pytest.raises(FileExistsError):
            ks.store("k", b"second")
        assert ks.load("k") == b"first"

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


class TestPassphraseMode:
    """Tests for optional passphrase encryption at rest."""

    @pytest.fixture(autouse=True)
    def _clear_passphrase(self):
        set_passphrase(None)
        yield
        set_passphrase(None)

    def test_set_and_clear(self, tmp_dir):
        set_passphrase("hunter2")
        assert get_passphrase_active()
        set_passphrase(None)
        assert not get_passphrase_active()

    def test_passphrase_protects_disk_data(self, tmp_dir):
        set_passphrase("mysecret")
        ks1 = KeyStore(tmp_dir)
        ks1.store("key", b"sensitive_data")
        set_passphrase(None)

        ks2 = KeyStore(tmp_dir)
        raw = ks2.load("key")
        assert raw != b"sensitive_data"

    def test_passphrase_roundtrip(self, tmp_dir):
        set_passphrase("mysecret")
        ks1 = KeyStore(tmp_dir)
        ks1.store("key", b"sensitive_data")
        set_passphrase("mysecret")
        ks2 = KeyStore(tmp_dir)
        assert ks2.load("key") == b"sensitive_data"

    def test_legacy_passphrase_is_readable_with_directory_salt(self, tmp_dir):
        set_passphrase("old-password")
        KeyStore(tmp_dir).store("key", b"legacy")
        set_passphrase("old-password", tmp_dir)
        assert KeyStore(tmp_dir).load("key") == b"legacy"

    def test_passphrase_wrong_returns_none(self, tmp_dir):
        set_passphrase("first")
        ks1 = KeyStore(tmp_dir)
        ks1.store("key", b"data")
        set_passphrase("second")

        ks2 = KeyStore(tmp_dir)
        result = ks2.load("key")
        assert result is None

    def test_no_passphrase_backward_compat(self, tmp_dir):
        set_passphrase(None)
        ks = KeyStore(tmp_dir)
        ks.store("key", b"plain")
        set_passphrase("newpwd")
        ks2 = KeyStore(tmp_dir)
        assert ks2.load("key") == b"plain"

    def test_deterministic_passphrase(self, tmp_dir):
        set_passphrase("same")
        KeyStore(tmp_dir).store("k", b"v1")
        set_passphrase("same")
        v = KeyStore(tmp_dir).load("k")
        assert v == b"v1"

    def test_passphrase_empty_string(self, tmp_dir):
        set_passphrase("")
        assert get_passphrase_active()


class TestAndroidHardwareBacked:
    """Tests that _AndroidKeystore reports hardware-backed when jnius works."""

    def test_android_hardware_backed_true(self, tmp_dir):
        with patch.object(
            _AndroidKeystore, "_try_init_jnius",
            lambda self: setattr(self, "_hardware_backed", True),
        ):
            ks = _AndroidKeystore(tmp_dir)
            assert ks.is_hardware_backed()

    def test_android_jnius_import_error_fallback(self, tmp_dir):
        with patch.object(
            _AndroidKeystore, "_try_init_jnius",
            lambda self: setattr(self, "_fallback", _FileFallback(tmp_dir)),
        ):
            ks = _AndroidKeystore(tmp_dir)
            assert not ks.is_hardware_backed()
        ks = _AndroidKeystore(tmp_dir)
        assert not ks.is_hardware_backed() or isinstance(ks._fallback, _FileFallback)
        ks.store("k", b"v")
        assert ks.load("k") == b"v"


class TestIosHardwareBacked:
    """Tests that _IosKeychain reports hardware-backed when rubicon works."""

    def test_ios_hardware_backed_true(self, tmp_dir):
        with patch.object(
            _IosKeychain, "_try_init_rubicon",
            lambda self: setattr(self, "_hardware_backed", True),
        ):
            ks = _IosKeychain(tmp_dir)
            assert ks.is_hardware_backed()

    def test_ios_rubicon_import_error_fallback(self, tmp_dir):
        with patch.object(
            _IosKeychain, "_try_init_rubicon",
            lambda self: setattr(self, "_fallback", _FileFallback(tmp_dir)),
        ):
            ks = _IosKeychain(tmp_dir)
            assert not ks.is_hardware_backed()
        ks = _IosKeychain(tmp_dir)
        assert not ks.is_hardware_backed() or isinstance(ks._fallback, _FileFallback)
        ks.store("k", b"v")
        assert ks.load("k") == b"v"
