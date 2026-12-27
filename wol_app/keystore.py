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
_LEGACY_PASSPHRASE_KEY: bytes | None = None
"""When set, salt/HWID are encrypted with AES-GCM from PBKDF2(passphrase)."""


def set_passphrase(passphrase: str | None, data_dir: str = "") -> None:
    """Enable or disable user-provided passphrase encryption.

    When *passphrase* is set (including an empty string), the hardware
    identifier and salt are wrapped in an additional AES-256-GCM layer
    derived from the passphrase before being stored by the backend.
    When ``None``, passphrase mode is disabled.

    On desktop without a passphrase, key material is stored as plain base64.
    """
    global _PASSPHRASE_KEY_CTX, _LEGACY_PASSPHRASE_KEY
    if passphrase is not None:
        import hashlib

        if data_dir:
            salt_path = os.path.join(data_dir, ".keystore", ".passphrase_salt")
            try:
                with open(salt_path, "rb") as f:
                    salt = f.read()
            except FileNotFoundError:
                salt = secrets.token_bytes(32)
                os.makedirs(os.path.dirname(salt_path), mode=0o700, exist_ok=True)
                with open(salt_path, "xb") as f:
                    f.write(salt)
                os.chmod(salt_path, 0o600)
            if len(salt) != 32:
                raise ValueError("Invalid passphrase salt")
        else:
            salt = b"wol_passphrase_salt"

        _PASSPHRASE_KEY_CTX = hashlib.pbkdf2_hmac(
            "sha256",
            passphrase.encode("utf-8"),
            salt,
            100000,
            dklen=32,
        )
        _LEGACY_PASSPHRASE_KEY = (
            hashlib.pbkdf2_hmac("sha256", passphrase.encode("utf-8"),
                                b"wol_passphrase_salt", 100000, dklen=32)
            if data_dir else None
        )
    else:
        if _PASSPHRASE_KEY_CTX is not None:
            logger.warning(
                "Passphrase cleared — passphrase-encrypted data on disk is now "
                "unreadable. Call rekey() to re-encrypt existing entries."
            )
        _PASSPHRASE_KEY_CTX = None
        _LEGACY_PASSPHRASE_KEY = None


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


def _unwrap_with_passphrase(wrapped: bytes) -> bytes | None:
    """Decrypt *wrapped* with the passphrase key, or return it unchanged."""
    key = _PASSPHRASE_KEY_CTX
    if key is None:
        return wrapped
    if len(wrapped) < 12:
        logger.warning("Passphrase-encrypted data too short (%d bytes) — corrupted", len(wrapped))
        return None
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    aesgcm = AESGCM(key)
    try:
        return aesgcm.decrypt(wrapped[:12], wrapped[12:], b"passphrase")
    except InvalidTag:
        if _LEGACY_PASSPHRASE_KEY is not None:
            try:
                return AESGCM(_LEGACY_PASSPHRASE_KEY).decrypt(
                    wrapped[:12], wrapped[12:], b"passphrase"
                )
            except InvalidTag:
                pass
        logger.warning("Passphrase decryption failed: wrong passphrase or corrupted data")
        return None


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
        try:
            os.chmod(d, 0o700)
        except OSError:
            pass
        return os.path.join(d, f"{name}.json")

    def _set_private(self, path: str) -> None:
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass

    def store(self, name: str, material: bytes) -> None:
        """Store *material* as base64-encoded JSON under *name*."""
        path = self._path(name)
        if os.path.exists(path):
            raise FileExistsError(f"Keystore entry already exists: {name}")
        wrapped = _wrap_with_passphrase(material)
        payload = json.dumps({
            "value": base64.b64encode(wrapped).decode("ascii"),
            "encoding": "base64",
            "passphrase": get_passphrase_active(),
        })
        with open(path, "x", encoding="utf-8") as f:
            f.write(payload)
        self._set_private(path)

    def load(self, name: str) -> bytes | None:
        """Load and decode material for *name*, importing legacy files."""
        path = self._path(name)
        if not os.path.exists(path):
            return self._load_legacy(name, path)
        try:
            with open(path, encoding="utf-8") as f:
                payload = json.load(f)
            wrapped = base64.b64decode(payload["value"])
            if not payload.get("passphrase", False):
                return wrapped
            if not get_passphrase_active():
                logger.warning("Passphrase required for keystore entry %s", name)
                return None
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
            os.remove(path)
        except FileNotFoundError:
            pass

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
            # Backend availability does not establish hardware backing.
            self._hardware_backed = False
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
        wrapped = _wrap_with_passphrase(material)
        encrypted = cipher.doFinal(wrapped)

        tag_len = 16
        ct = encrypted[:-tag_len]
        tag_blob = encrypted[-tag_len:]

        payload = json.dumps({
            "iv": base64.b64encode(iv).decode("ascii"),
            "ct": base64.b64encode(bytes(ct)).decode("ascii"),
            "tag": base64.b64encode(bytes(tag_blob)).decode("ascii"),
            "passphrase": get_passphrase_active(),
        })
        p = os.path.join(self._data_dir, _KEYSTORE_DIR, f"{name}.json")
        if os.path.exists(p):
            raise FileExistsError(f"Keystore entry already exists: {name}")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            f.write(payload)
        try:
            os.chmod(p, 0o600)
        except OSError:
            pass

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
                if payload.get("passphrase", False):
                    wrapped = _unwrap_with_passphrase(wrapped) if get_passphrase_active() else None
                return wrapped
            iv = base64.b64decode(payload["iv"])
            ct = base64.b64decode(payload["ct"])
            tag = base64.b64decode(payload["tag"], validate=True)
            if len(iv) != 12 or len(tag) != 16:
                raise ValueError("Invalid Android keystore GCM payload")
        except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
            logger.warning("Failed to read keystore entry %s: %s", name, exc)
            return None

        material = self._decrypt_android_keystore(f"wol_{name}", iv, ct + tag)
        if material is not None and payload.get("passphrase", False):
            return _unwrap_with_passphrase(material) if get_passphrase_active() else None
        return material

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
            except Exception as exc:
                raise OSError(f"Failed to delete Android key {name}") from exc
        p = os.path.join(self._data_dir, _KEYSTORE_DIR, f"{name}.json")
        if os.path.exists(p):
            os.remove(p)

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
        """Bind Security's C API; these symbols are not Objective-C classes."""
        import ctypes as c

        try:
            cf = c.CDLL("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
            sec = c.CDLL("/System/Library/Frameworks/Security.framework/Security")
            ptr = c.c_void_p
            size = c.c_long
            signatures = {
                "CFDictionaryCreateMutable": ([ptr, size, ptr, ptr], ptr),
                "CFDictionarySetValue": ([ptr, ptr, ptr], None),
                "CFStringCreateWithCString": ([ptr, c.c_char_p, c.c_uint32], ptr),
                "CFDataCreate": ([ptr, ptr, size], ptr),
                "CFDataGetLength": ([ptr], size),
                "CFDataGetBytePtr": ([ptr], ptr),
                "CFRelease": ([ptr], None),
            }
            for name, (args, result) in signatures.items():
                fn = getattr(cf, name)
                fn.argtypes, fn.restype = args, result
            for name, args in (("SecItemAdd", [ptr, ptr]),
                               ("SecItemCopyMatching", [ptr, c.POINTER(ptr)]),
                               ("SecItemDelete", [ptr])):
                fn = getattr(sec, name)
                fn.argtypes, fn.restype = args, c.c_int32
            self._constants = {
                name: ptr.in_dll(sec, name).value for name in (
                    "kSecClass", "kSecClassGenericPassword", "kSecAttrService",
                    "kSecAttrAccount", "kSecAttrAccessible",
                    "kSecAttrAccessibleWhenUnlockedThisDeviceOnly", "kSecValueData",
                    "kSecReturnData", "kSecMatchLimit", "kSecMatchLimitOne")
            }
            self._true = ptr.in_dll(cf, "kCFBooleanTrue").value
            self._cf, self._sec = cf, sec
        except (OSError, AttributeError, ValueError) as exc:
            logger.warning("iOS Keychain unavailable; using filesystem: %s", exc)
            self._fallback = _FileFallback(self._data_dir)

    def _query(self, name: str, operation: str, material: bytes = b"") -> bytes | None:
        """Execute a Keychain operation while keeping CF objects alive."""
        import ctypes as c

        cf, sec, keys = self._cf, self._sec, self._constants
        query = cf.CFDictionaryCreateMutable(None, 0, None, None)
        if not query:
            raise OSError("Cannot allocate Keychain query")
        owned = [query]

        def string(value: str):
            ref = cf.CFStringCreateWithCString(None, value.encode("utf-8"), 0x08000100)
            if not ref:
                raise OSError("Cannot allocate Keychain string")
            owned.append(ref)
            return ref

        def put(key: str, value):
            cf.CFDictionarySetValue(query, keys[key], value)

        try:
            put("kSecClass", keys["kSecClassGenericPassword"])
            put("kSecAttrService", string("wol.keystore"))
            put("kSecAttrAccount", string(name))
            if operation == "store":
                put("kSecAttrAccessible", keys["kSecAttrAccessibleWhenUnlockedThisDeviceOnly"])
                buf = c.create_string_buffer(material)
                data = cf.CFDataCreate(None, buf, len(material))
                if not data:
                    raise OSError("Cannot allocate Keychain data")
                owned.append(data)
                put("kSecValueData", data)
                status = sec.SecItemAdd(query, None)
            elif operation == "load":
                put("kSecReturnData", self._true)
                put("kSecMatchLimit", keys["kSecMatchLimitOne"])
                result = c.c_void_p()
                status = sec.SecItemCopyMatching(query, c.byref(result))
                if status == 0 and result.value:
                    owned.append(result.value)
                    return c.string_at(cf.CFDataGetBytePtr(result), cf.CFDataGetLength(result))
            else:
                status = sec.SecItemDelete(query)
            if status == -25300 and operation != "store":
                return None
            if status == -25299:
                raise FileExistsError(f"Keychain entry already exists: {name}")
            if status != 0:
                raise OSError(f"Keychain {operation} failed (OSStatus {status})")
            return None
        finally:
            for ref in reversed(owned):
                cf.CFRelease(ref)

    def store(self, name: str, material: bytes) -> None:
        """Store *material* in the iOS Keychain under *name*."""
        if self._sec is None:
            self._ensure_fallback().store(name, material)
            return

        self._query(name, "store", _wrap_with_passphrase(material))

    def load(self, name: str) -> bytes | None:
        """Load and unwrap material for *name* from the iOS Keychain."""
        if self._sec is None:
            return self._ensure_fallback().load(name)

        wrapped = self._query(name, "load")
        return _unwrap_with_passphrase(wrapped) if wrapped is not None else None

    def delete(self, name: str) -> None:
        """Delete the Keychain item for *name*."""
        if self._sec is None:
            self._ensure_fallback().delete(name)
            return

        self._query(name, "delete")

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
        self._data_dir = os.path.abspath(data_dir) if data_dir else os.getcwd()
        data_dir = self._data_dir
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
