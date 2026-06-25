"""AES-256-GCM encryption with device-bound key derivation.

Key derivation chain::

    HWID seed = get_stable_hwid() (platform-dependent, cached on disk)
    salt      = random 32 bytes, persisted in ``.salt``
    AES-256 key = PBKDF2-HMAC-SHA256(HWID seed, salt, 100k iterations)

The ``data_dir`` argument must point to the same directory for
``encrypt`` and ``decrypt`` — the salt is shared across all operations.

A backup copy of the salt is saved as ``.salt.backup`` and restored
if the primary salt file goes missing.

Derived keys are cached per (data_dir, salt) pair with a 1-hour TTL
to avoid repeated PBKDF2 iterations.

Schema versioning::
    :data:`SCHEMA_VERSION` is embedded as AAD (additional authenticated data)
    in AES-GCM.  New ciphertexts include the version; decryption tries with
    the current version first, then falls back to `None` for backward
    compatibility with v0.2–v0.4 data.

The in-memory key cache is protected by :class:`threading.Lock`
for concurrent access safety.
"""

import hashlib
import logging
import os
import secrets
import threading
import time

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from wol_app.hwid import get_stable_hwid

logger = logging.getLogger(__name__)

_SALT_FILE = ".salt"
_SALT_BACKUP_FILE = ".salt.backup"

_CACHE_TTL = 3600
_CACHE_LOCK = threading.Lock()
_SALT_LOCK = threading.Lock()
_key_cache: dict[tuple[str, bytes], tuple[bytes, bytes, float]] = {}

SCHEMA_VERSION = b"\x01"


def _salt_path(data_dir: str) -> str:
    """Return the filesystem path for the salt file inside *data_dir*."""
    return os.path.join(data_dir, _SALT_FILE)


def _salt_backup_path(data_dir: str) -> str:
    return os.path.join(data_dir, _SALT_BACKUP_FILE)


def _load_or_generate_salt(data_dir: str) -> bytes:
    """Load the persisted salt or create a new random one.

    If the primary ``.salt`` is missing, falls back to ``.salt.backup``.
    If both are missing, generates a fresh salt and backs it up.

    Thread-safe: uses :data:`_SALT_LOCK` to prevent concurrent
    generate-and-write races.
    """
    with _SALT_LOCK:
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

    Results are cached per (data_dir, salt_sha256) tuple with a TTL so that
    key derivation is automatically invalidated when the on-disk salt changes
    and old entries expire after one hour.

    Access to the cache is protected by a threading lock for concurrent safety.
    """
    now = time.time()
    salt = _load_or_generate_salt(data_dir)
    salt_digest = hashlib.sha256(salt).digest()
    cache_key = (data_dir, salt_digest)
    with _CACHE_LOCK:
        if cache_key in _key_cache:
            _stored_digest, key, ts = _key_cache[cache_key]
            if now - ts < _CACHE_TTL:
                return key
    seed = get_stable_hwid()
    key = hashlib.pbkdf2_hmac("sha256", seed.encode("utf-8"), salt, 100000, dklen=32)
    with _CACHE_LOCK:
        _key_cache[cache_key] = (salt_digest, key, now)
    return key


def clear_key_cache() -> None:
    """Clear the in-memory key cache (useful for testing)."""
    with _CACHE_LOCK:
        _key_cache.clear()


def encrypt(plaintext: bytes, data_dir: str) -> bytes:
    """Encrypt *plaintext* with AES-256-GCM using the device-derived key.

    The current :data:`SCHEMA_VERSION` is included as AAD so that
    downgrade attacks are detectable.

    Returns ``nonce (12B) || SCHEMA_VERSION (1B) || ciphertext``.
    """
    key = derive_key(data_dir)
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)
    ct = aesgcm.encrypt(nonce, plaintext, SCHEMA_VERSION)
    return nonce + SCHEMA_VERSION + ct


def decrypt(ciphertext: bytes, data_dir: str) -> bytes:
    """Decrypt *ciphertext* (produced by ``encrypt``) using the device-derived key.

    Attempts AAD verification with the current :data:`SCHEMA_VERSION` first.
    If that fails with ``InvalidTag``, falls back to ``None`` (backward
    compatibility with v0.2–v0.4 data that did not use AAD).

    Raises ``ValueError`` if *ciphertext* is too short to contain a valid nonce.
    """
    if len(ciphertext) < 13:
        raise ValueError(f"Ciphertext too short ({len(ciphertext)} bytes); need >= 13")

    key = derive_key(data_dir)
    aesgcm = AESGCM(key)
    nonce = ciphertext[:12]
    body = ciphertext[12:]

    if len(body) > 1 and body[:1] == SCHEMA_VERSION:
        try:
            return aesgcm.decrypt(nonce, body[1:], SCHEMA_VERSION)
        except InvalidTag:
            logger.debug("AAD decrypt failed, trying no-AAD fallback")
        except Exception:
            logger.debug("AAD decrypt failed with unexpected error, trying no-AAD fallback")

    try:
        return aesgcm.decrypt(nonce, body, None)
    except InvalidTag:
        logger.error(
            "Decryption failed: key mismatch or corrupted data. "
            "Check that .salt and .hwid in %s are intact "
            "or delete devices.json to start fresh.",
            data_dir,
        )
        raise
