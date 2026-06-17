"""AES-256-GCM encryption with device-bound key derivation.

Key derivation chain::

    HWID seed = MAC|hostname|platform|machine|processor
    salt      = random 32 bytes, persisted in ``.salt``
    AES-256 key = PBKDF2-HMAC-SHA256(HWID seed, salt, 100k iterations)

The ``data_dir`` argument must point to the same directory for
``encrypt`` and ``decrypt`` — the salt is shared across all operations.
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


def _collect_seed() -> bytes:
    """Gather stable device identifiers to form the HWID seed."""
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


def _load_or_generate_salt(data_dir: str) -> bytes:
    """Load the persisted salt or create a new random one."""
    p = _salt_path(data_dir)
    if os.path.exists(p):
        with open(p, "rb") as f:
            return f.read()
    os.makedirs(data_dir, exist_ok=True)
    salt = secrets.token_bytes(32)
    with open(p, "wb") as f:
        f.write(salt)
    return salt


def derive_key(data_dir: str) -> bytes:
    """Derive an AES-256 key from device HWID + random salt via PBKDF2-HMAC-SHA256."""
    seed = _collect_seed()
    salt = _load_or_generate_salt(data_dir)
    return hashlib.pbkdf2_hmac("sha256", seed, salt, 100000, dklen=32)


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
