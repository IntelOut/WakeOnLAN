"""Unit tests for :mod:`wol_app.config` — version reading."""

from wol_app.config import PRIVACY_POLICY_URL, VERSION


class TestConfig:
    """Tests for version and policy URL constants."""

    def test_version_is_string(self):
        assert isinstance(VERSION, str)
        assert len(VERSION) > 0

    def test_version_format(self):
        parts = VERSION.split(".")
        assert len(parts) == 3
        for p in parts:
            assert p.isdigit()

    def test_privacy_policy_url_is_https(self):
        assert PRIVACY_POLICY_URL.startswith("https://")
        assert "PRIVACY_POLICY.md" in PRIVACY_POLICY_URL
