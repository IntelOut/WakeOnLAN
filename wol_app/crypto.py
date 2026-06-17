"""AES-256-GCM encryption with device-bound key derivation.

Key derivation chain::

    HWID seed = get_stable_hwid() (platform-dependent, cached on disk)
    salt      = random 32 bytes, persisted in ``.salt``
    AES-256 key = PBKDF2-HMAC-SHA256(HWID seed, salt, 100k iterations)

The ``data_dir`` argument must point to the same directory for
``encrypt`` and ``decrypt`` — the salt is shared across all operations.

A backup copy of the salt is saved as ``.salt.backup`` and restored
if the primary salt file goes missing.
"""

import hashlib
import os
import platform
import secrets
import socket
import sys
import uuid

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from wol_app.hwid import get_stable_hwid

_SALT_FILE = ".salt"
_SALT_BACKUP_FILE = ".salt.backup"

_key_cache: dict[tuple[str, bytes], tuple[bytes, bytes]] = {}


def _salt_path(data_dir: str) -> str:
    """Return the filesystem path for the salt file inside *data_dir*."""
    return os.path.join(data_dir, _SALT_FILE)


def _salt_backup_path(data_dir: str) -> str:
    return os.path.join(data_dir, _SALT_BACKUP_FILE)


def _load_or_generate_salt(data_dir: str) -> bytes:
    """Load the persisted salt or create a new random one.

    If the primary ``.salt`` is missing, falls back to ``.salt.backup``.
    If both are missing, generates a fresh salt and backs it up.
    """
    p = _salt_path(data_dir)
    if os.path.exists(p):
        with open(p, "rb") as f:
            return f.read()

    backup = _salt_backup_path(data_dir)
    if os.path.exists(backup):
        os.makedirs(data_dir, exist_ok=True)
        with open(backup, "rb") as f:
            salt = f.read()
        with open(p, "wb") as f:
            f.write(salt)
        return salt

    os.makedirs(data_dir, exist_ok=True)
    salt = secrets.token_bytes(32)
    with open(p, "wb") as f:
        f.write(salt)
    try:
        with open(backup, "wb") as f:
            f.write(salt)
    except OSError:
        pass
    return salt


def derive_key(data_dir: str) -> bytes:
    """Derive an AES-256 key from device HWID + random salt via PBKDF2-HMAC-SHA256.

    Results are cached per (data_dir, salt_sha256) tuple so that key
    derivation is automatically invalidated when the on-disk salt changes.
    """
    salt = _load_or_generate_salt(data_dir)
    salt_digest = hashlib.sha256(salt).digest()
    cache_key = (data_dir, salt_digest)
    if cache_key in _key_cache:
        return _key_cache[cache_key][1]
    seed = get_stable_hwid()
    key = hashlib.pbkdf2_hmac("sha256", seed.encode("utf-8"), salt, 100000, dklen=32)
    _key_cache[cache_key] = (salt_digest, key)
    return key


def clear_key_cache() -> None:
    """Clear the in-memory key cache (useful for testing)."""
    _key_cache.clear()


def encrypt(plaintext: bytes, data_dir: str) -> bytes:
    """Encrypt *plaintext* with AES-256-GCM using the device-derived key.

    Returns ``nonce (12B) || ciphertext``.
    """
    key = derive_key(data_dir)
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    return nonce + aesgcm.encrypt(nonce, plaintext, None)


def _legacy_collect_seed() -> bytes:
    """Gather device identifiers using the old v0.2.x method.

    Used only for migrating data encrypted with ``uuid.getnode()``-based keys.
    ``platform.processor()`` is included for backward compatibility with
    existing encrypted data.  Empty strings are still joined (as ``b""``)
    to preserve the exact byte sequence produced by earlier versions.
    """
    parts = [
        str(uuid.getnode()).encode(),
        socket.gethostname().encode(),
        sys.platform.encode(),
        platform.machine().encode(),
        platform.processor().encode(),
    ]
    return b"|".join(parts)


def _derive_legacy_key(data_dir: str) -> bytes:
    """Derive an AES-256 key using the legacy v0.2.x seed method."""
    salt = _load_or_generate_salt(data_dir)
    seed = _legacy_collect_seed()
    return hashlib.pbkdf2_hmac("sha256", seed, salt, 100000, dklen=32)


def decrypt_legacy(ciphertext: bytes, data_dir: str) -> bytes | None:
    """Try to decrypt with the legacy v0.2.x key.

    Returns plaintext on success, ``None`` if authentication fails.
    """
    if len(ciphertext) < 13:
        return None
    key = _derive_legacy_key(data_dir)
    aesgcm = AESGCM(key)
    nonce = ciphertext[:12]
    try:
        return aesgcm.decrypt(nonce, ciphertext[12:], None)
    except InvalidTag:
        return None


def decrypt(ciphertext: bytes, data_dir: str) -> bytes:
    """Decrypt *ciphertext* (produced by ``encrypt``) using the device-derived key.

    Raises ``ValueError`` if *ciphertext* is too short to contain a valid nonce.
    """
    if len(ciphertext) < 13:
        raise ValueError(f"Ciphertext too short ({len(ciphertext)} bytes); need >= 13")
    key = derive_key(data_dir)
    aesgcm = AESGCM(key)
    nonce = ciphertext[:12]
    return aesgcm.decrypt(nonce, ciphertext[12:], None)
