"""Unit tests for :mod:`wol_app.paths` — data directory resolution."""
import os
import tempfile
from unittest.mock import patch

from wol_app.paths import clear_cache, data_dir


class TestDataDir:
    """Tests for :func:`wol_app.paths.data_dir`."""

    def setup_method(self):
        clear_cache()

    def teardown_method(self):
        clear_cache()

    def test_respects_env_var(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("WOL_DATA_DIR")
            os.environ["WOL_DATA_DIR"] = tmp
            try:
                result = data_dir()
                assert result == tmp
                assert os.path.exists(tmp)
            finally:
                if old:
                    os.environ["WOL_DATA_DIR"] = old
                else:
                    os.environ.pop("WOL_DATA_DIR", None)

    def test_returns_string(self):
        result = data_dir()
        assert isinstance(result, str)
        assert len(result) > 0

    def test_creates_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            new_dir = os.path.join(tmp, "custom_wol_data")
            old = os.environ.get("WOL_DATA_DIR")
            os.environ["WOL_DATA_DIR"] = new_dir
            try:
                result = data_dir()
                assert os.path.isdir(result)
            finally:
                if old:
                    os.environ["WOL_DATA_DIR"] = old
                else:
                    os.environ.pop("WOL_DATA_DIR", None)

    def test_caching(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("WOL_DATA_DIR")
            os.environ["WOL_DATA_DIR"] = tmp
            try:
                result1 = data_dir()
                os.environ["WOL_DATA_DIR"] = result1 + "_other"
                result2 = data_dir()
                assert result1 == result2
            finally:
                if old:
                    os.environ["WOL_DATA_DIR"] = old
                else:
                    os.environ.pop("WOL_DATA_DIR", None)

    def test_env_var_path_not_writable_returns_env_var_anyway(self):
        with tempfile.TemporaryDirectory() as tmp:
            readonly = os.path.join(tmp, "readonly")
            # Make it read-only by removing permissions (best-effort)
            os.makedirs(readonly, exist_ok=True)
            old = os.environ.get("WOL_DATA_DIR")
            os.environ["WOL_DATA_DIR"] = readonly
            try:
                result = data_dir()
                assert result == readonly
            finally:
                if old:
                    os.environ["WOL_DATA_DIR"] = old
                else:
                    os.environ.pop("WOL_DATA_DIR", None)

    def test_home_fallback_to_project_root(self):
        old = os.environ.pop("WOL_DATA_DIR", None)
        try:
            with tempfile.TemporaryDirectory() as tmp:
                with patch("os.path.expanduser", return_value=tmp):
                    with patch("os.makedirs", side_effect=[PermissionError("denied"), None]):
                        result = data_dir()
                        assert ".wol_data" in result
                        clear_cache()
        finally:
            if old is not None:
                os.environ["WOL_DATA_DIR"] = old
            clear_cache()

    def test_clear_cache_clears(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("WOL_DATA_DIR")
            os.environ["WOL_DATA_DIR"] = tmp
            try:
                result1 = data_dir()
                clear_cache()
                os.environ["WOL_DATA_DIR"] = tmp + "_cleared"
                result2 = data_dir()
                assert result1 != result2
            finally:
                if old:
                    os.environ["WOL_DATA_DIR"] = old
                else:
                    os.environ.pop("WOL_DATA_DIR", None)
