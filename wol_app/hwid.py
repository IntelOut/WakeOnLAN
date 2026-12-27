"""Stable hardware identifier for device-bound key derivation.

Provides a stable, platform-appropriate identifier instead of relying on
``uuid.getnode()``, which returns a randomised MAC address on Android
(``02:00:00:00:00:00``) and is therefore unsuitable for persistent
encryption keys.

The identifier is cached in the platform KeyStore (Android Keystore /
iOS Keychain) when available, falling back to filesystem on desktop
with a downgrade warning.
"""

import hashlib
import platform
import re
import socket
import subprocess
import sys
import uuid

from wol_app.keystore import KeyStore
from wol_app.paths import data_dir as _data_dir

_HWID_ENTRY = "hwid"
_HWID_BACKUP_ENTRY = "hwid.backup"
_HASH_LEN = 32


def _keystore(data_dir: str | None = None) -> KeyStore:
    """Return a :class:`KeyStore` instance for HWID storage."""
    return KeyStore(data_dir if data_dir is not None else _data_dir())


def _read_cached(data_dir: str | None = None) -> str | None:
    """Read the cached HWID hex digest from KeyStore, or return None.

    Falls back to the backup entry if the primary is missing.
    """
    ks = _keystore() if data_dir is None else _keystore(data_dir)
    raw = ks.load(_HWID_ENTRY)
    if raw is not None:
        try:
            value = raw.decode("ascii").strip()
            if len(value) == _HASH_LEN * 2 and re.fullmatch(r"[0-9a-f]+", value):
                return value
        except (ValueError, UnicodeDecodeError):
            pass

    raw = ks.load(_HWID_BACKUP_ENTRY)
    if raw is not None:
        try:
            value = raw.decode("ascii").strip()
            if len(value) == _HASH_LEN * 2 and re.fullmatch(r"[0-9a-f]+", value):
                try:
                    ks.store(_HWID_ENTRY, raw)
                except FileExistsError:
                    pass
                return value
        except (ValueError, UnicodeDecodeError):
            pass
    return None


def _write_cached(value: str, data_dir: str | None = None) -> None:
    """Persist the HWID hex digest to KeyStore with a backup copy."""
    ks = _keystore() if data_dir is None else _keystore(data_dir)
    data = value.encode("ascii")
    try:
        ks.store(_HWID_ENTRY, data)
    except FileExistsError:
        return
    try:
        ks.store(_HWID_BACKUP_ENTRY, data)
    except (OSError, FileExistsError):
        pass


def _windows_machine_guid() -> str | None:
    """Return the Windows MachineGuid from the registry, or None."""
    try:
        out = subprocess.check_output(
            ["reg", "query", r"HKLM\SOFTWARE\Microsoft\Cryptography", "/v", "MachineGuid"],
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        match = re.search(rb"MachineGuid\s+REG_SZ\s+([0-9a-fA-F-]+)", out)
        if match:
            return match.group(1).decode("ascii", errors="ignore")
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def _macos_io_platform_uuid() -> str | None:
    """Return the macOS IOPlatformUUID from ioreg, or None."""
    try:
        out = subprocess.check_output(
            ["ioreg", "-rd1", "-c", "IOPlatformExpertDevice"],
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
        match = re.search(rb'"IOPlatformUUID"\s*=\s*"([^"]+)"', out)
        if match:
            return match.group(1).decode("ascii", errors="ignore")
    except (OSError, subprocess.SubprocessError):
        return None
    return None


def _linux_machine_id() -> str | None:
    """Return the Linux machine-id from /etc/machine-id, or None."""
    for candidate in ("/etc/machine-id", "/var/lib/dbus/machine-id"):
        try:
            with open(candidate, encoding="utf-8") as f:
                value = f.read().strip()
            if value:
                return value
        except OSError:
            continue
    return None


def _android_id() -> str | None:
    """Return the Android ID via the android module, or None."""
    try:
        import android  # type: ignore[import-not-found]

        activity = android.Android()
        value = activity.getAndroidId()
        if value:
            return str(value)
    except (ImportError, OSError, ValueError):
        return None
    return None


def _ios_identifier_for_vendor() -> str | None:
    """Return the iOS identifierForVendor via rubicon-objc, or None."""
    try:
        from rubicon.objc import ObjCClass  # type: ignore[import-not-found]

        ui_device_class = ObjCClass("UIDevice")
        device = ui_device_class.currentDevice
        if device.respondsToSelector("identifierForVendor"):
            ns_uuid = device.identifierForVendor
            ns_string = ns_uuid.UUIDString
            if ns_string:
                return str(ns_string)
    except (ImportError, OSError, ValueError):
        return None
    return None


def _collect_system_seed() -> str:
    """Collect platform-specific stable identifiers as a seed string.

    Priority order (higher = more stable):
    1. Platform-specific hardware IDs (MachineGUID, IOPlatformUUID,
       machine-id, Android ID, iOS identifierForVendor)
    2. sys.platform + platform.machine()
    3. uuid.getnode() (MAC address — only when not randomised)
    4. socket.gethostname() (fallback, volatile)

    .. note::
        The first call to :func:`get_stable_hwid` caches the result.
        Subsequent calls return the cached value, making the HWID
        stable even if the underlying seed changes. If the .keystore
        directory is deleted, the HWID is re-derived, which will
        produce a *different* key — existing encrypted data becomes
        permanently undecryptable.  See the "Reset data" option in
        the app UI.
    """
    parts: list[str] = []

    system = platform.system()
    if system == "Windows":
        guid = _windows_machine_guid()
        if guid:
            parts.append(guid)
    elif system == "Darwin":
        mac_uuid = _macos_io_platform_uuid()
        if mac_uuid:
            parts.append(mac_uuid)
    else:
        linux_id = _linux_machine_id()
        if linux_id:
            parts.append(linux_id)

    if sys.platform == "android":
        android_id = _android_id()
        if android_id:
            parts.append(android_id)
    elif sys.platform == "ios":
        ios_uuid = _ios_identifier_for_vendor()
        if ios_uuid:
            parts.append(ios_uuid)

    parts.append(sys.platform)
    parts.append(platform.machine())

    node = uuid.getnode()
    if (node >> 40) % 2 == 0:
        parts.append(str(node))

    parts.append(socket.gethostname())

    return "|".join(parts)


def get_stable_hwid(data_dir: str | None = None) -> str:
    """Return a stable hex-encoded SHA-256 hardware identifier.

    The value is cached in the platform KeyStore so that subsequent calls
    return the same hash even if the underlying hardware seed changes
    (e.g. an Android device that initially returned a randomised MAC).
    """
    cached = _read_cached(data_dir)
    if cached:
        return cached

    seed = _collect_system_seed()
    digest = hashlib.sha256(seed.encode("utf-8", errors="replace")).hexdigest()
    _write_cached(digest, data_dir)
    return digest
