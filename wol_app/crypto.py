"""AES-256-GCM encryption with device-bound key derivation.

Key derivation chain::

    HWID seed = MAC|hostname|platform|machine|processor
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

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_SALT_FILE = ".salt"
_SALT_BACKUP_FILE = ".salt.backup"

_key_cache: dict[tuple[str, bytes], tuple[bytes, bytes]] = {}


def _collect_seed() -> bytes:
    """Gather stable device identifiers to form the HWID seed.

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
    seed = _collect_seed()
    key = hashlib.pbkdf2_hmac("sha256", seed, salt, 100000, dklen=32)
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


def decrypt(ciphertext: bytes, data_dir: str) -> bytes:
    """Decrypt *ciphertext* (produced by ``encrypt``) using the device-derived key."""
    key = derive_key(data_dir)
    aesgcm = AESGCM(key)
    nonce = ciphertext[:12]
    return aesgcm.decrypt(nonce, ciphertext[12:], None)
