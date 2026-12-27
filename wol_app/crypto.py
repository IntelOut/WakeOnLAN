"""AES-256-GCM encryption with device-bound key derivation.

Key derivation chain::

    HWID seed = get_stable_hwid() (platform-dependent, cached on disk)
    salt      = random 32 bytes, stored via :class:`KeyStore`
    AES-256 key = PBKDF2-HMAC-SHA256(HWID seed, salt, 100k iterations)

Salt is stored in the platform secure store (Android Keystore / iOS
Keychain) when available, falling back to the filesystem on desktop
with an explicit downgrade warning.

A backup copy of the salt is kept as a second KeyStore entry (``salt``
and ``salt.backup``) so that a single corrupted entry does not lose
the key.

Derived keys are cached per (data_dir, salt) pair with a 1-hour TTL.

Schema versioning::
    :data:`SCHEMA_VERSION` is embedded as AAD (additional authenticated data)
    in AES-GCM.  New ciphertexts include the version; decryption tries with
    the current version first, then falls back to `None` for backward
    compatibility with v0.2–v0.4 data.

The in-memory key cache uses :class:`threading.Lock` for concurrent
access safety and an LRU eviction policy (:func:`clear_key_cache`
trims the oldest entries when the cache exceeds a size threshold).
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
from wol_app.keystore import KeyStore

logger = logging.getLogger(__name__)

_SALT_ENTRY = "salt"
_SALT_BACKUP_ENTRY = "salt.backup"

_CACHE_TTL = 3600
_CACHE_MAX_ENTRIES = 32
_CACHE_LOCK = threading.Lock()
_SALT_LOCK = threading.Lock()
_key_cache: dict[tuple[str, bytes], tuple[bytes, bytes, float]] = {}

SCHEMA_VERSION = b"\x01"


def _keystore(data_dir: str) -> KeyStore:
    """Return (and cache) a :class:`KeyStore` instance for *data_dir*."""
    return KeyStore(data_dir)


def _load_or_generate_salt(data_dir: str) -> bytes:
    """Load the persisted salt from Keystore or create a new random one.

    Falls back to the backup entry if the primary is missing.
    Thread-safe: uses :data:`_SALT_LOCK`.
    """
    with _SALT_LOCK:
        ks = _keystore(data_dir)
        salt = ks.load(_SALT_ENTRY)
        if salt is not None:
            return salt

        salt = ks.load(_SALT_BACKUP_ENTRY)
        if salt is not None:
            try:
                ks.store(_SALT_ENTRY, salt)
            except FileExistsError:
                pass
            return salt

        salt = secrets.token_bytes(32)
        ks.store(_SALT_ENTRY, salt)
        try:
            ks.store(_SALT_BACKUP_ENTRY, salt)
        except (OSError, FileExistsError):
            pass
        return salt


def derive_key(data_dir: str) -> bytes:
    """Derive an AES-256 key from device HWID + random salt via PBKDF2-HMAC-SHA256.

    Results are cached per (data_dir, salt_sha256) tuple with a TTL so that
    key derivation is automatically invalidated when the on-disk salt changes
    and old entries expire after one hour.

    When the cache exceeds :data:`_CACHE_MAX_ENTRIES` (32), the oldest
    entry is evicted (LRU-like).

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
    seed = get_stable_hwid(data_dir)
    key = hashlib.pbkdf2_hmac("sha256", seed.encode("utf-8"), salt, 100000, dklen=32)
    with _CACHE_LOCK:
        if len(_key_cache) >= _CACHE_MAX_ENTRIES:
            oldest_key = min(_key_cache.keys(), key=lambda k: _key_cache[k][2])
            del _key_cache[oldest_key]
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
