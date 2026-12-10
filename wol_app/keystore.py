"""Platform-aware storage for cryptographic key material.

Provides an abstract ``KeyStore`` with platform-specific backends:

- **Android**: real Android KeyStore via ``pyjnius`` (AES/GCM/NoPadding).
- **iOS**: real iOS Keychain via ``rubicon-objc`` (Security framework).
- **Desktop**: app-private storage under ``<data_dir>/.keystore/``.
- **Passphrase mode**: optional user-provided passphrase that encrypts the
  salt/HWID with AES-GCM derived from PBKDF2-HMAC-SHA256 of the passphrase,
  even on desktop.

When the platform-specific module cannot be imported, the implementation
falls back silently to the filesystem backend with a downgrade warning.
:meth:`is_hardware_backed` returns ``True`` only when the real hardware-backed
platform backend is actually active.
"""

import base64
import json
import logging
import os
import secrets
import sys
from typing import Any

from cryptography.exceptions import InvalidTag

logger = logging.getLogger(__name__)

_KEYSTORE_DIR = ".keystore"

_LEGACY_FILES = {
    "salt": ".salt",
    "salt.backup": ".salt.backup",
    "hwid": ".hwid",
    "hwid.backup": ".hwid.backup",
}

# ── Optional passphrase mode ──────────────────────────────────────────────

_PASSPHRASE_KEY_CTX: bytes | None = None
"""When set, salt/HWID are encrypted with AES-GCM from PBKDF2(passphrase)."""


def set_passphrase(passphrase: str | None, data_dir: str = "") -> None:
    """Enable or disable user-provided passphrase encryption.

    When *passphrase* is set (including an empty string), the hardware
    identifier and salt are wrapped in an additional AES-256-GCM layer
    derived from the passphrase before being stored by the backend.
    When ``None``, passphrase mode is disabled.

    On desktop without a passphrase, key material is stored as plain base64.
    """
    global _PASSPHRASE_KEY_CTX
    if passphrase is not None:
        import hashlib

        if data_dir:
            salt_path = os.path.join(data_dir, ".keystore", ".passphrase_salt")
            try:
                with open(salt_path, "rb") as f:
                    salt = f.read()
            except (OSError, FileNotFoundError):
                salt = secrets.token_bytes(32)
                os.makedirs(os.path.dirname(salt_path), exist_ok=True)
                with open(salt_path, "wb") as f:
                    f.write(salt)
        else:
            salt = b"wol_passphrase_salt"

        _PASSPHRASE_KEY_CTX = hashlib.pbkdf2_hmac(
            "sha256",
            passphrase.encode("utf-8"),
            salt,
            100000,
            dklen=32,
        )
    else:
        if _PASSPHRASE_KEY_CTX is not None:
            logger.warning(
                "Passphrase cleared — passphrase-encrypted data on disk is now "
                "unreadable. Call rekey() to re-encrypt existing entries."
            )
        _PASSPHRASE_KEY_CTX = None


def get_passphrase_active() -> bool:
    """Return ``True`` if a user passphrase is currently set."""
    return _PASSPHRASE_KEY_CTX is not None


def _wrap_with_passphrase(material: bytes) -> bytes:
    """Encrypt *material* with the passphrase-derived key, or pass through."""
    key = _PASSPHRASE_KEY_CTX
    if key is None:
        return material

    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    return nonce + aesgcm.encrypt(nonce, material, b"passphrase")


def _unwrap_with_passphrase(wrapped: bytes) -> bytes:
    """Decrypt *wrapped* with the passphrase key, or return it unchanged."""
    key = _PASSPHRASE_KEY_CTX
    if key is None:
        return wrapped
    if len(wrapped) < 12:
        logger.warning("Passphrase-encrypted data too short (%d bytes) — corrupted", len(wrapped))
        return wrapped
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    aesgcm = AESGCM(key)
    try:
        return aesgcm.decrypt(wrapped[:12], wrapped[12:], b"passphrase")
    except InvalidTag:
        logger.warning("Passphrase decryption failed: wrong passphrase or corrupted data")
        return wrapped


# ── Backend interface ────────────────────────────────────────────────────


class _Backend:
    """Backend interface."""

    def store(self, name: str, material: bytes) -> None:
        """Persist *material* under *name*."""
        raise NotImplementedError

    def load(self, name: str) -> bytes | None:
        """Return material for *name*, or ``None`` if absent."""
        raise NotImplementedError

    def delete(self, name: str) -> None:
        """Remove material stored under *name*."""
        raise NotImplementedError

    def is_hardware_backed(self) -> bool:
        """Return whether this backend is hardware-protected."""
        return False


# ── Filesystem fallback ──────────────────────────────────────────────────


class _FileFallback(_Backend):
    """Persistent, filesystem-backed key store.

    Material is written to ``<data_dir>/.keystore/<name>.json`` as
    base64-encoded JSON (passphrase-wrapped when set).  **Not**
    hardware-protected.
    """

    def __init__(self, data_dir: str = "") -> None:
        """Initialize with the base *data_dir* for stored entries."""
        self._data_dir = data_dir

    def _path(self, name: str) -> str:
        """Return the JSON file path for *name*, creating the directory."""
        d = os.path.join(self._data_dir, _KEYSTORE_DIR)
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, f"{name}.json")

    def store(self, name: str, material: bytes) -> None:
        """Store *material* as base64-encoded JSON under *name*."""
        wrapped = _wrap_with_passphrase(material)
        payload = json.dumps({
            "value": base64.b64encode(wrapped).decode("ascii"),
            "encoding": "base64",
            "passphrase": get_passphrase_active(),
        })
        with open(self._path(name), "w", encoding="utf-8") as f:
            f.write(payload)

    def load(self, name: str) -> bytes | None:
        """Load and decode material for *name*, importing legacy files."""
        path = self._path(name)
        if not os.path.exists(path):
            return self._load_legacy(name, path)
        try:
            with open(path, encoding="utf-8") as f:
                payload = json.load(f)
            wrapped = base64.b64decode(payload["value"])
            return _unwrap_with_passphrase(wrapped)
        except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
            logger.warning("Failed to load keystore entry %s: %s", name, exc)
            return None

    def _load_legacy(self, name: str, target: str) -> bytes | None:
        """Import an entry from the pre-v0.6 flat-file layout.

        Older versions kept ``.salt``/``.hwid`` directly in the data
        directory.  When no KeyStore entry exists yet, read those files
        and copy them into ``<data_dir>/.keystore/<name>.json`` so that
        data encrypted before the KeyStore migration still decrypts.
        """
        legacy_name = _LEGACY_FILES.get(name)
        if not legacy_name:
            return None
        legacy_path = os.path.join(self._data_dir, legacy_name)
        try:
            with open(legacy_path, "rb") as f:
                material = f.read()
        except FileNotFoundError:
            return None
        except OSError as exc:
            logger.warning("Failed to read legacy keystore file %s: %s", legacy_path, exc)
            return None
        if not material:
            return None
        try:
            self.store(name, material)
            logger.info("Migrated legacy keystore entry %s to %s", legacy_path, target)
        except OSError as exc:
            logger.warning("Failed to migrate legacy keystore entry %s: %s", legacy_path, exc)
        return material

    def delete(self, name: str) -> None:
        """Remove the JSON file for *name* if it exists."""
        path = self._path(name)
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError as exc:
            logger.warning("Failed to delete keystore entry %s: %s", name, exc)

    def is_hardware_backed(self) -> bool:
        """Return ``False``; filesystem storage is not hardware-backed."""
        return False


# ── Android KeyStore (pyjnius) ────────────────────────────────────────────


class _AndroidKeystore(_Backend):
    """Android KeyStore backed via ``pyjnius``.

    Uses ``java.security.KeyStore`` with ``AndroidKeyStore`` provider and
    ``javax.crypto.Cipher`` (AES/GCM/NoPadding) to encrypt material at rest.
    The Android KeyStore guarantees hardware-backed key storage on devices
    with a dedicated secure element (TEE/StrongBox).

    Falls back to ``_FileFallback`` when ``pyjnius`` cannot be imported,
    logging a downgrade warning.
    """

    _KEYSTORE_TYPE = "AndroidKeyStore"
    _CIPHER_ALGO = "AES/GCM/NoPadding"

    def __init__(self, data_dir: str = "") -> None:
        """Initialize and attempt to bind the Android KeyStore."""
        self._data_dir = data_dir
        self._fallback: _FileFallback | None = None
        self._jnius = None
        self._key_store = None
        self._hardware_backed = False
        self._try_init_jnius()

    def _ensure_fallback(self) -> _FileFallback:
        """Return the lazily created filesystem fallback backend."""
        if self._fallback is None:
            self._fallback = _FileFallback(self._data_dir)
        return self._fallback

    def _try_init_jnius(self) -> None:
        """Attempt to initialise pyjnius.  On failure, log and fall back."""
        try:
            import jnius  # type: ignore[import-not-found]
            self._jnius = jnius

            autoclass = jnius.autoclass

            ks_class = autoclass("java.security.KeyStore")
            ks = ks_class.getInstance(self._KEYSTORE_TYPE)
            ks.load(None)

            self._key_store = ks
            self._hardware_backed = True
        except ImportError:
            logger.warning(
                "pyjnius not available — Android KeyStore disabled, "
                "falling back to filesystem storage.  Install with: "
                "pip install pyjnius",
            )
            self._fallback = _FileFallback(self._data_dir)
        except Exception as exc:
            logger.warning(
                "Android KeyStore initialisation failed: %s — "
                "falling back to filesystem storage.",
                exc,
            )
            self._fallback = _FileFallback(self._data_dir)

    def _ensure_secret_key(self, alias: str) -> None:
        """Create an AES secret key entry in Android KeyStore if missing."""
        if self._jnius is None or self._key_store is None:
            return
        if self._key_store.containsAlias(alias):
            return
        jnius = self._jnius
        key_generator = jnius.autoclass("javax.crypto.KeyGenerator")
        key_gen_spec = jnius.autoclass(
            "android.security.keystore.KeyGenParameterSpec"
        )
        key_properties = jnius.autoclass("android.security.keystore.KeyProperties")

        kg = key_generator.getInstance("AES", self._KEYSTORE_TYPE)
        builder = key_gen_spec.Builder(
            alias,
            key_properties.PURPOSE_ENCRYPT | key_properties.PURPOSE_DECRYPT,
        )
        builder.setBlockModes("GCM")
        builder.setEncryptionPaddings("NoPadding")
        builder.setUserAuthenticationRequired(False)
        spec = builder.build()
        kg.init(spec)
        kg.generateKey()

    def store(self, name: str, material: bytes) -> None:
        """Encrypt *material* with the Android KeyStore and write it to disk."""
        if self._jnius is None or self._key_store is None:
            self._ensure_fallback().store(name, material)
            return

        alias = f"wol_{name}"
        self._ensure_secret_key(alias)

        jnius = self._jnius
        cipher_class = jnius.autoclass("javax.crypto.Cipher")

        secret_key = self._key_store.getKey(alias, None)
        if secret_key is None:
            self._ensure_fallback().store(name, material)
            return

        cipher = cipher_class.getInstance(self._CIPHER_ALGO)
        cipher.init(cipher_class.ENCRYPT_MODE, secret_key)
        iv = cipher.getIV()
        encrypted = cipher.doFinal(material.tolist() if hasattr(material, 'tolist') else material)

        tag_len = 16
        ct = encrypted[:-tag_len]
        tag_blob = encrypted[-tag_len:]

        payload = json.dumps({
            "iv": base64.b64encode(iv).decode("ascii"),
            "ct": base64.b64encode(bytes(ct)).decode("ascii"),
            "tag": base64.b64encode(bytes(tag_blob)).decode("ascii"),
        })
        p = os.path.join(self._data_dir, _KEYSTORE_DIR, f"{name}.json")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(payload)

    def load(self, name: str) -> bytes | None:
        """Load and decrypt material for *name* via the Android KeyStore."""
        if self._jnius is None or self._key_store is None:
            return self._ensure_fallback().load(name)

        p = os.path.join(self._data_dir, _KEYSTORE_DIR, f"{name}.json")
        if not os.path.exists(p):
            return None

        try:
            with open(p, encoding="utf-8") as f:
                payload = json.load(f)
            if "iv" not in payload and "value" in payload:
                logger.debug("Legacy keystore format detected for %s", name)
                wrapped = base64.b64decode(payload["value"])
                return _unwrap_with_passphrase(wrapped)
            iv = base64.b64decode(payload["iv"])
            ct = base64.b64decode(payload["ct"])
        except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
            logger.warning("Failed to read keystore entry %s: %s", name, exc)
            return None

        return self._decrypt_android_keystore(f"wol_{name}", iv, ct)

    def _decrypt_android_keystore(self, alias: str, iv: bytes, ct: bytes) -> bytes | None:
        """Decrypt *ct* with KeyStore key *alias* using *iv*."""
        jnius = self._jnius
        if jnius is None:
            return None
        cipher_class = jnius.autoclass("javax.crypto.Cipher")
        gcm_spec_class = jnius.autoclass("javax.crypto.spec.GCMParameterSpec")
        secret_key = self._key_store.getKey(alias, None)
        if secret_key is None:
            return None

        cipher = cipher_class.getInstance(self._CIPHER_ALGO)
        spec = gcm_spec_class(128, iv)
        cipher.init(cipher_class.DECRYPT_MODE, secret_key, spec)
        try:
            result = cipher.doFinal(ct.tolist() if hasattr(ct, 'tolist') else ct)
            return bytes(result) if result else b""
        except Exception as exc:
            logger.warning("Android KeyStore decrypt failed for %s: %s", alias, exc)
            return None

    def delete(self, name: str) -> None:
        """Delete the KeyStore entry and JSON file for *name*."""
        if self._jnius is not None and self._key_store is not None:
            alias = f"wol_{name}"
            try:
                self._key_store.deleteEntry(alias)
            except Exception:
                pass
        p = os.path.join(self._data_dir, _KEYSTORE_DIR, f"{name}.json")
        try:
            if os.path.exists(p):
                os.remove(p)
        except OSError as exc:
            logger.warning("Failed to delete keystore file %s: %s", name, exc)

    def is_hardware_backed(self) -> bool:
        """Return whether the Android KeyStore backend is active."""
        return self._hardware_backed


# ── iOS Keychain (rubicon-objc) ────────────────────────────────────────────


class _IosKeychain(_Backend):
    """iOS Keychain backed via ``rubicon-objc``.

    Uses the Security framework (``SecItemAdd`` / ``SecItemCopyMatching``)
    with ``kSecAttrAccessibleWhenUnlockedThisDeviceOnly`` so that key
    material is encrypted at rest and bound to the device.

    Falls back to ``_FileFallback`` when ``rubicon-objc`` cannot be imported,
    logging a downgrade warning.
    """

    def __init__(self, data_dir: str = "") -> None:
        """Initialize and attempt to bind the iOS Keychain."""
        self._data_dir = data_dir
        self._fallback: _FileFallback | None = None
        self._sec: Any = None
        self._cf: Any = None
        self._hardware_backed = False
        self._try_init_rubicon()

    def _ensure_fallback(self) -> _FileFallback:
        """Return the lazily created filesystem fallback backend."""
        if self._fallback is None:
            self._fallback = _FileFallback(self._data_dir)
        return self._fallback

    def _try_init_rubicon(self) -> None:
        """Attempt to import rubicon-objc; log and fall back on failure."""
        try:
            from rubicon.objc import (  # type: ignore[import-not-found]
                ObjCClass,
                ObjCInstance,
                ns_from_py,
                py_from_ns,
            )

            self._sec = type("_sec", (), {})()
            self._sec.SecItemAdd = ObjCClass("SecItemAdd")
            self._sec.SecItemCopyMatching = ObjCClass("SecItemCopyMatching")
            self._sec.SecItemDelete = ObjCClass("SecItemDelete")
            self._cf = type("_cf", (), {})()
            self._cf.CFStringCreateWithBytes = ObjCClass("CFStringCreateWithBytes")
            self._cf.CFDataCreate = ObjCClass("CFDataCreate")
            self._cf.ObjCInstance = ObjCInstance
            self._cf.ns_from_py = ns_from_py
            self._cf.py_from_ns = py_from_ns
            self._cf.ObjCClass = ObjCClass

            self._hardware_backed = True
        except ImportError:
            logger.warning(
                "rubicon-objc not available — iOS Keychain disabled, "
                "falling back to filesystem.  Install with: "
                "pip install rubicon-objc",
            )
            self._fallback = _FileFallback(self._data_dir)
        except Exception as exc:
            logger.warning(
                "iOS Keychain initialisation failed: %s — "
                "falling back to filesystem storage.",
                exc,
            )
            self._fallback = _FileFallback(self._data_dir)

    def _make_query(self, name: str) -> dict:
        """Build a Keychain query dictionary for *name*."""
        objc_class = self._cf.ObjCClass
        ns = self._cf.ns_from_py
        return ns({
            str(objc_class("kSecClass")): str(objc_class("kSecClassGenericPassword")),
            str(objc_class("kSecAttrService")): "wol.keystore",
            str(objc_class("kSecAttrAccount")): name,
            str(objc_class("kSecAttrAccessible")): str(
                objc_class("kSecAttrAccessibleWhenUnlockedThisDeviceOnly")
            ),
            str(objc_class("kSecUseDataProtectionKeychain")): True,
        })

    def store(self, name: str, material: bytes) -> None:
        """Store *material* in the iOS Keychain under *name*."""
        if self._sec is None:
            self._ensure_fallback().store(name, material)
            return

        self.delete(name)

        objc_class = self._cf.ObjCClass
        query = self._make_query(name)

        wrapped = _wrap_with_passphrase(material)
        ns = self._cf.ns_from_py
        query[str(objc_class("kSecValueData"))] = ns(bytes(wrapped))

        try:
            self._sec.SecItemAdd(query, None)
        except Exception as exc:
            logger.warning("iOS Keychain store failed for %s: %s", name, exc)

    def load(self, name: str) -> bytes | None:
        """Load and unwrap material for *name* from the iOS Keychain."""
        if self._sec is None:
            return self._ensure_fallback().load(name)

        objc_class = self._cf.ObjCClass
        query = self._make_query(name)
        py_from_ns = self._cf.py_from_ns

        query[str(objc_class("kSecReturnData"))] = True
        query[str(objc_class("kSecMatchLimit"))] = str(objc_class("kSecMatchLimitOne"))

        try:
            result = self._sec.SecItemCopyMatching(query, None)
            if result is None:
                return None
            wrapped = bytes(py_from_ns(result))
            return _unwrap_with_passphrase(wrapped)
        except Exception as exc:
            logger.warning("iOS Keychain load failed for %s: %s", name, exc)
            return None

    def delete(self, name: str) -> None:
        """Delete the Keychain item for *name*."""
        if self._sec is None:
            self._ensure_fallback().delete(name)
            return

        try:
            self._sec.SecItemDelete(self._make_query(name))
        except Exception:
            pass

    def is_hardware_backed(self) -> bool:
        """Return whether the iOS Keychain backend is active."""
        return self._hardware_backed


# ── Public API ────────────────────────────────────────────────────────────


class KeyStore:
    """Key-material store with a platform-appropriate backend.

    Usage::

        ks = KeyStore(data_dir)
        ks.store("my_key", b"material")
        material = ks.load("my_key")
    """

    def __init__(self, data_dir: str = "") -> None:
        """Select the platform-appropriate backend for *data_dir*."""
        self._data_dir = data_dir
        if sys.platform == "android":
            backend: _Backend = _AndroidKeystore(data_dir)
        elif sys.platform == "ios":
            backend = _IosKeychain(data_dir)
        else:
            backend = _FileFallback(data_dir)
        self._impl = backend
        if not self._impl.is_hardware_backed():
            logger.info(
                "Key material stored on filesystem at %s (not hardware-protected).",
                os.path.join(data_dir, _KEYSTORE_DIR),
            )

    def store(self, name: str, material: bytes) -> None:
        """Persist *material* under *name* in the key store."""
        self._impl.store(name, material)

    def load(self, name: str) -> bytes | None:
        """Retrieve material by *name*, or ``None`` if not found."""
        return self._impl.load(name)

    def delete(self, name: str) -> None:
        """Remove material by *name* from the key store."""
        self._impl.delete(name)

    @property
    def is_hardware_backed(self) -> bool:
        """``True`` when the backend uses platform hardware security."""
        return self._impl.is_hardware_backed()
