"""Unit tests for :mod:`wol_app.config` — version reading."""

from wol_app.config import VERSION


class TestConfig:
    """Tests for version constant."""

    def test_version_is_string(self):
        assert isinstance(VERSION, str)
        assert len(VERSION) > 0

    def test_version_format(self):
        parts = VERSION.split(".")
        assert len(parts) == 3
        for p in parts:
            assert p.isdigit()
