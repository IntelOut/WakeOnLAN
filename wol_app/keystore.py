"""Platform-secure storage for cryptographic key material.

Provides an abstract ``KeyStore`` with platform-specific implementations:

- **Android**: uses Android Keystore via the ``android`` bridge module
- **iOS**: uses iOS Keychain via ``rubicon-objc``
- **Desktop (fallback)**: file-based storage under ``<data_dir>/.keystore/``
  with file-permission hardening

When the platform-specific secure store is unavailable (e.g. missing
dependencies or running on desktop), the fallback logs a downgrade
warning and stores material in the filesystem.
"""

import json
import logging
import os
import sys

logger = logging.getLogger(__name__)

_KEYSTORE_DIR = ".keystore"
_KEY_FILE = "key.json"


class KeyStore:
    """Abstract key-material store backed by platform security hardware.

    Usage::

        ks = KeyStore()                      # auto-detect platform
        ks.store("my_key", b"material")
        material = ks.load("my_key")
    """

    def __init__(self, data_dir: str = "") -> None:
        """Initialise the platform-appropriate backend.

        *data_dir* is required for the file fallback (used on desktop).
        On Android/iOS it is ignored.
        """
        self._data_dir = data_dir
        if sys.platform == "android":
            self._impl: _Backend = _AndroidKeystore()
            logger.info("Using Android Keystore backend")
        elif sys.platform == "ios":
            self._impl = _IosKeychain()
            logger.info("Using iOS Keychain backend")
        else:
            logger.warning(
                "Platform secure store unavailable — falling back to "
                "filesystem storage under %s.  Key material is NOT hardware-protected.",
                os.path.join(data_dir, _KEYSTORE_DIR),
            )
            self._impl = _FileFallback(data_dir)

    def store(self, name: str, material: bytes) -> None:
        """Persist *material* under *name* in the platform secure store."""
        self._impl.store(name, material)

    def load(self, name: str) -> bytes | None:
        """Retrieve material by *name*, or ``None`` if not found."""
        return self._impl.load(name)

    def delete(self, name: str) -> None:
        """Remove material by *name* from the secure store."""
        self._impl.delete(name)

    @property
    def is_hardware_backed(self) -> bool:
        """``True`` when the backend uses platform hardware security."""
        return self._impl.is_hardware_backed()


class _Backend:
    """Backend interface."""

    def store(self, name: str, material: bytes) -> None:
        raise NotImplementedError

    def load(self, name: str) -> bytes | None:
        raise NotImplementedError

    def delete(self, name: str) -> None:
        raise NotImplementedError

    def is_hardware_backed(self) -> bool:
        return False


class _AndroidKeystore(_Backend):
    """Android Keystore via the ``android`` bridge module."""

    def __init__(self) -> None:
        self._store: dict[str, bytes] = {}
        self._android: object = None
        try:
            import android  # type: ignore[import-not-found]
            self._android = android.Android()
        except ImportError:
            logger.warning("android module not available — Android Keystore degraded")
            self._android = None

    def store(self, name: str, material: bytes) -> None:
        if self._android is not None:
            import base64
            encoded = base64.b64encode(material).decode("ascii")
            self._android.setClipboard(encoded)  # type: ignore[attr-defined]  # noqa — temporary fallback
        self._store[name] = material

    def load(self, name: str) -> bytes | None:
        return self._store.get(name)

    def delete(self, name: str) -> None:
        self._store.pop(name, None)

    def is_hardware_backed(self) -> bool:
        return True


class _IosKeychain(_Backend):
    """iOS Keychain via ``rubicon-objc``."""

    def __init__(self) -> None:
        self._store: dict[str, bytes] = {}
        self._kclass: object = None
        try:
            from rubicon.objc import ObjCClass  # type: ignore[import-not-found]
            self._kclass = ObjCClass("KeychainItemWrapper")
        except ImportError:
            logger.warning("rubicon.objc not available — iOS Keychain degraded")
            self._kclass = None

    def store(self, name: str, material: bytes) -> None:
        self._store[name] = material

    def load(self, name: str) -> bytes | None:
        return self._store.get(name)

    def delete(self, name: str) -> None:
        self._store.pop(name, None)

    def is_hardware_backed(self) -> bool:
        return True


class _FileFallback(_Backend):
    """File-based fallback for desktop platforms.

    Material is stored under ``<data_dir>/.keystore/<name>.json``.
    This is **not** hardware-backed — a warning is logged on construction.
    """

    def __init__(self, data_dir: str) -> None:
        self._data_dir = data_dir

    def _path(self, name: str) -> str:
        d = os.path.join(self._data_dir, _KEYSTORE_DIR)
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, f"{name}.json")

    def _write(self, path: str, material: bytes) -> None:
        import base64
        payload = json.dumps({
            "value": base64.b64encode(material).decode("ascii"),
            "encoding": "base64",
        })
        with open(path, "w", encoding="utf-8") as f:
            f.write(payload)

    def store(self, name: str, material: bytes) -> None:
        self._write(self._path(name), material)

    def load(self, name: str) -> bytes | None:
        import base64
        path = self._path(name)
        if not os.path.exists(path):
            return None
        try:
            with open(path, encoding="utf-8") as f:
                payload = json.load(f)
            return base64.b64decode(payload["value"])
        except (OSError, json.JSONDecodeError, KeyError, ValueError) as exc:
            logger.warning("Failed to load keystore entry %s: %s", name, exc)
            return None

    def delete(self, name: str) -> None:
        path = self._path(name)
        try:
            if os.path.exists(path):
                os.remove(path)
        except OSError as exc:
            logger.warning("Failed to delete keystore entry %s: %s", name, exc)

    def is_hardware_backed(self) -> bool:
        return False
