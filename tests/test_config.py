"""Unit tests for :mod:`wol_app.config` — version resolution chain."""
import builtins
import sys
from unittest.mock import patch

from wol_app import _version
from wol_app.config import _FALLBACK_VERSION, VERSION


class TestConfig:
    """Tests for version value."""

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

    def test_version_matches_pyproject(self):
        import tomllib
        with open("pyproject.toml", "rb") as f:
            data = tomllib.load(f)
        assert VERSION == data["project"]["version"]


def _fresh_config(version_value=None, version_raises=None):
    """Import config from scratch with mocked importlib.metadata.version.

    Makes wol_app._version unimportable, then patches
    importlib.metadata.version so the module picks up the mock.
    Saves and restores all wol_app.* modules in sys.modules.
    """
    orig_import = builtins.__import__

    def mock_import(name, *args, **kw):
        if name == "wol_app._version":
            raise ImportError("simulated missing _version")
        return orig_import(name, *args, **kw)

    saved = {}
    for key in list(sys.modules):
        if key.startswith("wol_app"):
            saved[key] = sys.modules.pop(key)

    if version_value is not None:
        patcher = patch("importlib.metadata.version", return_value=version_value)
    elif version_raises is not None:
        patcher = patch("importlib.metadata.version", side_effect=version_raises)
    else:
        patcher = patch("importlib.metadata.version", return_value="1.0.0-test")

    builtins.__import__ = mock_import
    patcher.start()
    importlib_mod = __import__("importlib")
    importlib_mod.invalidate_caches()

    try:
        from wol_app import config as cfg
        return cfg
    finally:
        patcher.stop()
        builtins.__import__ = orig_import
        # Restore cached modules so other tests aren't affected
        sys.modules.update(saved)


class TestConfigResolutionChain:
    """Tests for the three-level version resolution chain."""

    def test_resolves_from_version_module(self):
        assert VERSION == _version.__version__

    def test_fallback_on_missing_version_module(self):
        cfg = _fresh_config(version_value="1.2.3")
        assert cfg.VERSION == "1.2.3"

    def test_fallback_on_missing_version_module_and_package(self):
        from importlib.metadata import PackageNotFoundError
        cfg = _fresh_config(
            version_raises=PackageNotFoundError("not found")
        )
        assert cfg.VERSION == _FALLBACK_VERSION
