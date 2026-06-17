"""Unit tests for :mod:`wol_app.strings` — locale support and string tables."""

from wol_app.strings import _TABLES, get_strings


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
        for locale, table in _TABLES.items():
            assert set(table) == en_keys, f"{locale} missing keys: {en_keys - set(table)}"

    def test_supported_locales(self):
        for locale in ("en", "ru"):
            s = get_strings(locale)
            assert s["delete_title"] is not None
