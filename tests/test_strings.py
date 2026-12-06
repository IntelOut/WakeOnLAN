"""Unit tests for :mod:`wol_app.strings` — locale support and string tables."""

import locale as _locale
import sys
from unittest.mock import MagicMock, patch

from wol_app.strings import _TABLES, _detect_locale, get_strings


class TestGetStrings:
    """Tests for :func:`wol_app.strings.get_strings`."""

    def test_english_default(self):
        s = get_strings("en")
        assert s["save"] == "Save"
        assert s["wake"] == "Wake Up"

    def test_russian(self):
        s = get_strings("ru")
        assert s["save"] == "Сохранить"
        assert s["wake"] == "Разбудить"

    def test_fallback_to_english(self):
        s = get_strings("xx")
        assert s["save"] == "Save"

    def test_none_locale_returns_copy(self):
        s = get_strings("en")
        s["save"] = "modified"
        s2 = get_strings("en")
        assert s2["save"] == "Save"
        assert s2["save"] != s["save"]

    def test_all_tables_have_same_keys(self):
        en_keys = set(_TABLES["en"])
        for table in _TABLES.values():
            assert set(table) == en_keys

    def test_supported_locales(self):
        for loc in ("en", "ru"):
            s = get_strings(loc)
            assert s["delete_title"] is not None

    def test_none_detects_locale(self):
        with patch("wol_app.strings._detect_locale", return_value="ru"):
            s = get_strings()
            assert s["save"] == "Сохранить"


class TestDetectLocale:
    """Tests for :func:`wol_app.strings._detect_locale`."""

    def test_detects_russian_via_windows_api(self):
        mock_ctypes = MagicMock()
        mock_ctypes.windll.kernel32.GetUserDefaultUILanguage.return_value = 0x0419
        with (
            patch.dict(sys.modules, {"ctypes": mock_ctypes}),
            patch.object(_locale, "windows_locale", {0x0419: "ru_RU"}, create=True),
        ):
            assert _detect_locale() == "ru"

    def test_detects_english_via_windows_api(self):
        mock_ctypes = MagicMock()
        mock_ctypes.windll.kernel32.GetUserDefaultUILanguage.return_value = 0x0409
        with (
            patch.dict(sys.modules, {"ctypes": mock_ctypes}),
            patch.object(_locale, "windows_locale", {0x0409: "en_US"}, create=True),
        ):
            assert _detect_locale() == "en"

    def test_windows_api_failure_falls_back_to_setlocale(self):
        mock_ctypes = MagicMock()
        mock_ctypes.windll.kernel32.GetUserDefaultUILanguage.side_effect = AttributeError
        with (
            patch.dict(sys.modules, {"ctypes": mock_ctypes}),
            patch.object(_locale, "setlocale", return_value="ru_RU.UTF-8"),
        ):
            assert _detect_locale() == "ru"

    def test_windows_api_and_setlocale_fall_back_to_english(self):
        mock_ctypes = MagicMock()
        mock_ctypes.windll.kernel32.GetUserDefaultUILanguage.side_effect = AttributeError
        with (
            patch.dict(sys.modules, {"ctypes": mock_ctypes}),
            patch.object(_locale, "setlocale", return_value=""),
        ):
            assert _detect_locale() == "en"

    def test_unsupported_locale_falls_back_to_english(self):
        mock_ctypes = MagicMock()
        mock_ctypes.windll.kernel32.GetUserDefaultUILanguage.side_effect = AttributeError
        with (
            patch.dict(sys.modules, {"ctypes": mock_ctypes}),
            patch.object(_locale, "setlocale", return_value="de_DE.UTF-8"),
        ):
            assert _detect_locale() == "en"

    def test_android_russian_via_env(self):
        mock_ctypes = MagicMock()
        mock_ctypes.windll.kernel32.GetUserDefaultUILanguage.side_effect = AttributeError
        with (
            patch.object(sys, "platform", "android"),
            patch.dict(sys.modules, {"ctypes": mock_ctypes}),
            patch.object(_locale, "setlocale", return_value="C"),
            patch("wol_app.strings.os.environ", {"LANG": "ru_RU.UTF-8"}),
        ):
            assert _detect_locale() == "ru"

    def test_android_english_fallback(self):
        mock_ctypes = MagicMock()
        mock_ctypes.windll.kernel32.GetUserDefaultUILanguage.side_effect = AttributeError
        with (
            patch.object(sys, "platform", "android"),
            patch.dict(sys.modules, {"ctypes": mock_ctypes}),
            patch.object(_locale, "setlocale", return_value="C"),
            patch("wol_app.strings.os.environ", {}),
        ):
            assert _detect_locale() == "en"


class TestDetectLocaleFromPage:
    """Tests for page.locale detection."""

    def test_page_locale_russian(self):
        page = MagicMock()
        page.locale = "ru_RU"
        assert _detect_locale(page) == "ru"

    def test_page_locale_english(self):
        page = MagicMock()
        page.locale = "en_US"
        assert _detect_locale(page) == "en"

    def test_page_locale_with_dash(self):
        page = MagicMock()
        page.locale = "ru-RU"
        assert _detect_locale(page) == "ru"

    def test_page_locale_unsupported_falls_back(self):
        page = MagicMock()
        page.locale = "de_DE"
        result = _detect_locale(page)
        # Should fall through to system detection (English in CI)
        assert result in ("en", "ru")

    def test_page_locale_none_falls_back(self):
        page = MagicMock()
        page.locale = None
        result = _detect_locale(page)
        assert result in ("en", "ru")

    def test_get_strings_with_page(self):
        page = MagicMock()
        page.locale = "ru_RU"
        s = get_strings(page=page)
        assert s["save"] == "Сохранить"

    def test_get_strings_page_overrides_explicit_none(self):
        page = MagicMock()
        page.locale = "ru_RU"
        s = get_strings(locale=None, page=page)
        assert s["save"] == "Сохранить"

    def test_get_strings_explicit_locale_overrides_page(self):
        page = MagicMock()
        page.locale = "ru_RU"
        s = get_strings(locale="en", page=page)
        assert s["save"] == "Save"


class TestDetectLocaleAndroidJNius:
    """Tests for Android locale detection via pyjnius."""

    def test_android_russian_via_jnius(self):
        mock_locale = MagicMock()
        mock_locale.getDefault.return_value = "ru_RU"
        mock_jnius = MagicMock()
        mock_jnius.autoclass.return_value = mock_locale
        with patch.dict(sys.modules, {"jnius": mock_jnius}):
            from wol_app.strings import _android_locale_from_jnius
            result = _android_locale_from_jnius()
            assert result == "ru"

    def test_android_english_via_jnius(self):
        mock_locale = MagicMock()
        mock_locale.getDefault.return_value = "en_US"
        mock_jnius = MagicMock()
        mock_jnius.autoclass.return_value = mock_locale
        with patch.dict(sys.modules, {"jnius": mock_jnius}):
            from wol_app.strings import _android_locale_from_jnius
            result = _android_locale_from_jnius()
            assert result == "en"

    def test_android_unsupported_fallback(self):
        mock_locale = MagicMock()
        mock_locale.getDefault.return_value = "de_DE"
        mock_jnius = MagicMock()
        mock_jnius.autoclass.return_value = mock_locale
        with patch.dict(sys.modules, {"jnius": mock_jnius}):
            from wol_app.strings import _android_locale_from_jnius
            result = _android_locale_from_jnius()
            assert result is None

    def test_android_jnius_import_error(self):
        with patch.dict(sys.modules, {"jnius": None}):
            from wol_app.strings import _android_locale_from_jnius
            result = _android_locale_from_jnius()
            assert result is None
