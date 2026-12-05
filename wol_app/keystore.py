"""Platform-aware storage for cryptographic key material.

Provides an abstract ``KeyStore`` with platform-specific backends:

- **Android**: app-private storage (real Android Keystore integration is
  *not* implemented in this pure-Python build)
- **iOS**: app-private storage (real iOS Keychain integration is *not*
  implemented in this pure-Python build)
- **Desktop**: app-private storage under ``<data_dir>/.keystore/``

.. warning::
    Because no real hardware-backed integration is available, every backend
    persists material to the filesystem as base64-encoded JSON and
    :meth:`KeyStore.is_hardware_backed` returns ``False``.  Anyone with read
    access to ``<data_dir>`` can recover the stored key material.  See the
    "Security" section of the README for the threat model.

Persisting to disk (rather than keeping material only in memory) is
deliberate: it guarantees that key material survives an application restart
and that previously saved devices remain decryptable.
"""

import base64
import json
import logging
import os
import sys

logger = logging.getLogger(__name__)

_KEYSTORE_DIR = ".keystore"


class _Backend:
    """Backend interface."""

    def store(self, name: str, material: bytes) -> None:
        """Persist *material* under *name*."""
        raise NotImplementedError

    def load(self, name: str) -> bytes | None:
        """Return material stored under *name*, or ``None``."""
        raise NotImplementedError

    def delete(self, name: str) -> None:
        """Remove the entry stored under *name*."""
        raise NotImplementedError

    def is_hardware_backed(self) -> bool:
        """Return ``True`` when the backend uses platform hardware security."""
        return False


class _FileFallback(_Backend):
    """Persistent, filesystem-backed key store.

    Material is written to ``<data_dir>/.keystore/<name>.json`` as
    base64-encoded JSON.  This backend is **not** hardware-protected; it is
    the concrete storage used on every platform in this build.
    """

    def __init__(self, data_dir: str = "") -> None:
        self._data_dir = data_dir

    def _path(self, name: str) -> str:
        d = os.path.join(self._data_dir, _KEYSTORE_DIR)
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, f"{name}.json")

    def store(self, name: str, material: bytes) -> None:
        payload = json.dumps({
            "value": base64.b64encode(material).decode("ascii"),
            "encoding": "base64",
        })
        with open(self._path(name), "w", encoding="utf-8") as f:
            f.write(payload)

    def load(self, name: str) -> bytes | None:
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


class _AndroidKeystore(_FileFallback):
    """Android backend — persists key material to app-private storage.

    Real Android Keystore (hardware-backed) integration is not yet
    implemented, so this backend is **not** hardware-backed and reports
    :meth:`is_hardware_backed` as ``False``.
    """


class _IosKeychain(_FileFallback):
    """iOS backend — persists key material to app-private storage.

    Real iOS Keychain (hardware-backed) integration is not yet implemented,
    so this backend is **not** hardware-backed and reports
    :meth:`is_hardware_backed` as ``False``.
    """


class KeyStore:
    """Key-material store with a platform-appropriate backend.

    Usage::

        ks = KeyStore(data_dir)
        ks.store("my_key", b"material")
        material = ks.load("my_key")
    """

    def __init__(self, data_dir: str = "") -> None:
        """Select the backend for the current platform.

        *data_dir* is the app-private directory where key material is
        persisted (used by every backend in this build).
        """
        self._data_dir = data_dir
        if sys.platform == "android":
            self._impl: _Backend = _AndroidKeystore(data_dir)
        elif sys.platform == "ios":
            self._impl = _IosKeychain(data_dir)
        else:
            self._impl = _FileFallback(data_dir)
        if not self._impl.is_hardware_backed():
            logger.info(
                "Key material stored on filesystem at %s (not hardware-protected).",
                os.path.join(data_dir, _KEYSTORE_DIR),
            )

    def store(self, name: str, material: bytes) -> None:
        """Persist *material* under *name* in the secure store."""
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
