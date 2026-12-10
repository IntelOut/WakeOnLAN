"""Unit tests for :mod:`wol_app.crypto` — AES-256-GCM encrypt/decrypt and key derivation."""

import os
import shutil
import tempfile

import pytest

from wol_app import crypto

pytestmark = pytest.mark.usefixtures("patched_storage")


@pytest.fixture
def data_dir():
    tmp = tempfile.mkdtemp(prefix="wol_crypto_")
    yield tmp


class TestSalt:
    """Tests for salt file management."""

    def test_generates_on_first_call(self, data_dir):
        salt = crypto._load_or_generate_salt(data_dir)
        assert len(salt) == 32

    def test_persists_salt(self, data_dir):
        salt1 = crypto._load_or_generate_salt(data_dir)
        salt2 = crypto._load_or_generate_salt(data_dir)
        assert salt1 == salt2

    def test_salt_stored_in_keystore(self, data_dir):
        crypto._load_or_generate_salt(data_dir)
        ks = crypto._keystore(data_dir)
        assert ks.load("salt") is not None


class TestKeyDerivation:
    """Tests for :func:`wol_app.crypto.derive_key`."""

    def test_key_length(self, data_dir):
        key = crypto.derive_key(data_dir)
        assert len(key) == 32

    def test_deterministic(self, data_dir):
        key1 = crypto.derive_key(data_dir)
        key2 = crypto.derive_key(data_dir)
        assert key1 == key2

    def test_deterministic_within_ttl(self, data_dir):
        key1 = crypto.derive_key(data_dir)
        key2 = crypto.derive_key(data_dir)
        assert key1 == key2

    def test_different_dirs_produce_different_keys(self, data_dir):
        key1 = crypto.derive_key(data_dir)
        other = tempfile.mkdtemp(prefix="wol_crypto2_")
        try:
            key2 = crypto.derive_key(other)
            assert key1 != key2
        finally:
            shutil.rmtree(other, ignore_errors=True)

    def test_key_changes_when_salt_removed(self, data_dir):
        key1 = crypto.derive_key(data_dir)
        crypto.clear_key_cache()
        ks = crypto._keystore(data_dir)
        ks.delete("salt")
        ks.delete("salt.backup")
        key2 = crypto.derive_key(data_dir)
        assert key1 != key2


class TestEncryptDecrypt:
    """Tests for :func:`wol_app.crypto.encrypt` and ``decrypt``."""

    def test_roundtrip(self, data_dir):
        plain = b"hello world"
        ct = crypto.encrypt(plain, data_dir)
        assert crypto.decrypt(ct, data_dir) == plain

    def test_empty(self, data_dir):
        ct = crypto.encrypt(b"", data_dir)
        assert crypto.decrypt(ct, data_dir) == b""

    def test_unicode(self, data_dir):
        plain = "Компьютер №1 🔥".encode()
        ct = crypto.encrypt(plain, data_dir)
        assert crypto.decrypt(ct, data_dir) == plain

    def test_binary(self, data_dir):
        plain = bytes(range(256))
        ct = crypto.encrypt(plain, data_dir)
        assert crypto.decrypt(ct, data_dir) == plain

    def test_large(self, data_dir):
        plain = os.urandom(1024 * 1024)
        ct = crypto.encrypt(plain, data_dir)
        assert crypto.decrypt(ct, data_dir) == plain

    def test_different_nonce_each_time(self, data_dir):
        plain = b"test"
        ct1 = crypto.encrypt(plain, data_dir)
        crypto.clear_key_cache()
        ks = crypto._keystore(data_dir)
        ks.delete("salt")
        ks.delete("salt.backup")
        ct2 = crypto.encrypt(plain, data_dir)
        assert ct1 != ct2

    def test_wrong_key_fails(self, data_dir):
        plain = b"secret"
        ct = crypto.encrypt(plain, data_dir)
        wrong = tempfile.mkdtemp(prefix="wol_crypto_wrong_")
        try:
            crypto._load_or_generate_salt(wrong)
            with pytest.raises(Exception):
                crypto.decrypt(ct, wrong)
        finally:
            shutil.rmtree(wrong, ignore_errors=True)

    def test_tampered_ciphertext_fails(self, data_dir):
        ct = bytearray(crypto.encrypt(b"data", data_dir))
        ct[15] ^= 0xFF
        with pytest.raises(Exception):
            crypto.decrypt(bytes(ct), data_dir)

    def test_too_short_ciphertext_raises(self, data_dir):
        with pytest.raises(ValueError, match="Ciphertext too short"):
            crypto.decrypt(b"", data_dir)

    def test_short_nonce_ciphertext_raises(self, data_dir):
        with pytest.raises(ValueError, match="Ciphertext too short"):
            crypto.decrypt(b"too_short", data_dir)


class TestHwidModule:
    """Import sanity for :mod:`wol_app.hwid`."""

    def test_importable(self):
        from wol_app import hwid
        assert callable(hwid.get_stable_hwid)

    def test_returns_string(self):
        from wol_app.hwid import get_stable_hwid
        hwid_value = get_stable_hwid()
        assert isinstance(hwid_value, str)
        assert len(hwid_value) > 0
