"""Consent management: store, check, clear, and revoke consent markers."""
import logging
import os

from wol_app.paths import data_dir

logger = logging.getLogger(__name__)

_CONSENT_FILE = ".consent_accepted"


def check_accepted() -> bool:
    """Return True if the user has accepted the agreement."""
    path = os.path.join(data_dir(), _CONSENT_FILE)
    return os.path.exists(path)


def write_accepted() -> None:
    """Persist the consent marker or fail without allowing app startup."""
    try:
        os.makedirs(data_dir(), exist_ok=True)
        with open(os.path.join(data_dir(), _CONSENT_FILE), "x", encoding="utf-8") as f:
            f.write("1")
            f.flush()
            os.fsync(f.fileno())
    except FileExistsError:
        return
    except OSError:
        logger.exception("Failed to persist consent")
        raise


def revoke_and_clean_data() -> None:
    """Remove application data, reporting any incomplete cleanup to the caller."""
    from wol_app import ratelimit, security

    directory = data_dir()
    failures = []
    for cleanup in (security.clear_counter, ratelimit.clear_history):
        try:
            cleanup(directory)
        except Exception as exc:
            failures.append(exc)
    try:
        from wol_app.hwid import _keystore
        ks = _keystore()
        for entry in ("hwid", "hwid.backup", "salt", "salt.backup"):
            try:
                ks.delete(entry)
            except Exception as exc:
                failures.append(exc)
    except Exception as exc:
        failures.append(exc)
    # Only remove files owned by the application, not the entire data directory.
    for name in (_CONSENT_FILE, "devices.json", "crash.log", ".decrypt_counter",
                 ".wol_send_counter", ".salt", ".salt.backup", ".hwid", ".hwid.backup"):
        try:
            os.remove(os.path.join(directory, name))
        except FileNotFoundError:
            pass
        except OSError as exc:
            failures.append(exc)
    # The passphrase salt is needed by the active session after re-consent.
    from wol_app.keystore import get_passphrase_active
    if not get_passphrase_active():
        try:
            os.remove(os.path.join(directory, ".keystore", ".passphrase_salt"))
        except FileNotFoundError:
            pass
        except OSError as exc:
            failures.append(exc)
    from wol_app.crypto import clear_key_cache
    clear_key_cache()
    if failures:
        logger.error("Consent cleanup incomplete: %s", failures)
        raise OSError("Could not remove all application data") from failures[0]
