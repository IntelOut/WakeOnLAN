"""Consent management: store, check, clear, and revoke consent markers."""
import logging
import os
import shutil

from wol_app.paths import data_dir

logger = logging.getLogger(__name__)

_CONSENT_FILE = ".consent_accepted"


def check_accepted() -> bool:
    """Return True if the user has accepted the agreement."""
    path = os.path.join(data_dir(), _CONSENT_FILE)
    return os.path.exists(path)


def write_accepted() -> None:
    """Persist the consent acceptance marker."""
    try:
        os.makedirs(data_dir(), exist_ok=True)
        with open(os.path.join(data_dir(), _CONSENT_FILE), "w", encoding="utf-8") as f:
            f.write("1")
    except OSError as exc:
        logger.warning("Failed to persist consent: %s", exc)


def _remove_consent_file() -> None:
    """Remove the consent acceptance marker file."""
    path = os.path.join(data_dir(), _CONSENT_FILE)
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError as exc:
        logger.warning("Failed to remove consent file: %s", exc)


def revoke_and_clean_data() -> None:
    """Revoke consent: delete all local data, key material, and crash log."""
    try:
        _remove_consent_file()
    except OSError as exc:
        logger.warning("Failed to remove consent: %s", exc)
    try:
        from wol_app.storage import clear_data
        clear_data()
    except Exception as exc:
        logger.warning("Failed to clear device data: %s", exc)
    try:
        from wol_app.crash import clear as clear_crash
        clear_crash()
    except Exception as exc:
        logger.warning("Failed to clear crash log: %s", exc)
    try:
        from wol_app.hwid import _keystore
        ks = _keystore()
        for entry in ("hwid", "hwid.backup", "salt", "salt.backup"):
            ks.delete(entry)
    except Exception as exc:
        logger.warning("Failed to clear key material from keystore: %s", exc)
    try:
        d = data_dir()
        keystore_dir = os.path.join(d, ".keystore")
        if os.path.exists(keystore_dir):
            shutil.rmtree(keystore_dir, ignore_errors=True)
    except Exception as exc:
        logger.warning("Failed to clean keystore dir: %s", exc)
