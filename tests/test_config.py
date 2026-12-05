"""Unit tests for :mod:`wol_app.config` — version reading."""
import tempfile
from unittest.mock import patch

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

    def test_version_dot_separated(self):
        assert VERSION.count(".") == 2


class TestConfigFallback:
    """Tests for fallback version on read failure.

    We re-import config after patching to force fresh evaluation.
    """

    def test_fallback_on_missing_file(self):
        with patch("wol_app.config._PYPROJECT", "nonexistent.toml"):
            import importlib

            from wol_app import config as cfg
            importlib.reload(cfg)
            assert cfg.VERSION == cfg._FALLBACK_VERSION

    def test_fallback_on_corrupted_file(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".toml", delete=False) as f:
            f.write("not valid toml {{{")
            f.flush()
            with patch("wol_app.config._PYPROJECT", f.name):
                import importlib

                from wol_app import config as cfg
                importlib.reload(cfg)
                assert cfg.VERSION == cfg._FALLBACK_VERSION

    def test_fallback_on_permission_error(self):
        with patch("wol_app.config.open", side_effect=PermissionError("denied")):
            import importlib

            from wol_app import config as cfg
            importlib.reload(cfg)
            assert cfg.VERSION == cfg._FALLBACK_VERSION
