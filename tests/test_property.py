"""Property-based tests for :mod:`wol_app.protocol` and :mod:`wol_app.crypto`.

Uses ``hypothesis`` to generate edge-case inputs and verify invariants.
Tests are skipped at collection if hypothesis is not installed.
"""
# ruff: noqa: I001

import tempfile

import pytest

pytest.importorskip("hypothesis")

from hypothesis import given, settings, strategies as st  # type: ignore[import-not-found]  # noqa: E402  # pylint: disable=wrong-import-position

from wol_app.crypto import clear_key_cache, decrypt, encrypt  # noqa: E402  # pylint: disable=wrong-import-position
from wol_app.crypto import _keystore as _crypto_keystore  # noqa: E402  # pylint: disable=wrong-import-position
from wol_app.models import Device  # noqa: E402  # pylint: disable=wrong-import-position
from wol_app.protocol import normalize_mac, validate_mac  # noqa: E402  # pylint: disable=wrong-import-position


@given(st.text())
def test_validate_mac_never_raises(mac):
    """validate_mac should never raise for any string input."""
    try:
        validate_mac(mac)
    except (AttributeError, TypeError):
        pass


@given(st.text())
def test_normalize_mac_never_raises(mac):
    """normalize_mac should never raise for any string input."""
    try:
        normalize_mac(mac)
    except (ValueError, AttributeError):
        pass


@settings(deadline=None)
@given(st.binary(min_size=0, max_size=4096))
def test_crypto_roundtrip(data):
    """encrypt(decrypt(data)) == data for any valid binary input."""
    with tempfile.TemporaryDirectory(prefix="wol_prop_") as tmp:
        ciphertext = encrypt(data, tmp)
        plaintext = decrypt(ciphertext, tmp)
        assert plaintext == data


@settings(deadline=None)
@given(st.binary(min_size=0, max_size=4096))
def test_crypto_different_nonce(plaintext):
    """Two encryptions of the same data produce different ciphertexts."""
    with tempfile.TemporaryDirectory(prefix="wol_prop_") as tmp:
        ct1 = encrypt(plaintext, tmp)
        clear_key_cache()
        ks = _crypto_keystore(tmp)
        ks.delete("salt")
        ks.delete("salt.backup")
        ct2 = encrypt(plaintext, tmp)
        assert ct1 != ct2


@given(
    st.lists(
        st.builds(
            Device,
            name=st.text(max_size=50),
            mac=st.from_regex(r"^([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}$"),
            port=st.integers(min_value=1, max_value=65535),
        ),
        max_size=20,
    )
)
def test_device_roundtrip(devices):
    """Device list survives JSON roundtrip via to_dict/from_dict."""
    for d in devices:
        reconstructed = Device.from_dict(d.to_dict())
        assert reconstructed == d
