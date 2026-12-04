"""Tests for the synchronous SharedPreferences backend adapter."""

import pytest

from wol_app.preferences import DEFAULT_KEYS, SharedPreferencesBackend


class FakePreferences:
    """Minimal stand-in for :class:`flet.SharedPreferences`."""

    def __init__(self, values: dict[str, object] | None = None):
        self.values = dict(values or {})
        self.stored: dict[str, object] = {}
        self.fail_get = False
        self.fail_set = False

    async def get(self, key: str):
        if self.fail_get:
            raise RuntimeError("get failed")
        return self.values.get(key)

    async def set(self, key: str, value: object) -> bool:
        if self.fail_set:
            raise RuntimeError("set failed")
        self.stored[key] = value
        self.values[key] = value
        return True


class FakePage:
    """Captures scheduled tasks instead of running an event loop."""

    def __init__(self):
        self.tasks: list[tuple] = []

    def run_task(self, handler, *args, **kwargs):
        self.tasks.append((handler, args, kwargs))


async def _run_next(page: FakePage):
    handler, args, kwargs = page.tasks.pop(0)
    return await handler(*args, **kwargs)


class TestSharedPreferencesBackend:
    """Tests for :class:`wol_app.preferences.SharedPreferencesBackend`."""

    def test_setitem_updates_cache(self):
        backend = SharedPreferencesBackend(FakePreferences(), FakePage())
        backend["key"] = "value"
        assert backend["key"] == "value"
        assert backend.data == {"key": "value"}

    @pytest.mark.asyncio
    async def test_setitem_persists_string(self):
        prefs = FakePreferences()
        page = FakePage()
        backend = SharedPreferencesBackend(prefs, page)
        backend["key"] = "value"
        await _run_next(page)
        assert prefs.stored == {"key": "value"}

    def test_non_string_value_is_not_persisted(self):
        prefs = FakePreferences()
        page = FakePage()
        backend = SharedPreferencesBackend(prefs, page)
        backend["key"] = 42
        assert backend["key"] == 42
        assert not page.tasks

    @pytest.mark.asyncio
    async def test_load_hydrates_cache(self):
        prefs = FakePreferences({"wol_decrypt_counter": "1,2.0"})
        backend = SharedPreferencesBackend(prefs, FakePage())
        await backend.load()
        assert backend["wol_decrypt_counter"] == "1,2.0"

    @pytest.mark.asyncio
    async def test_schedule_load_hydrates_cache(self):
        prefs = FakePreferences({"wol_decrypt_counter": "1,2.0"})
        page = FakePage()
        backend = SharedPreferencesBackend(prefs, page)
        backend.schedule_load()
        assert len(page.tasks) == 1
        await _run_next(page)
        assert backend["wol_decrypt_counter"] == "1,2.0"

    @pytest.mark.asyncio
    async def test_load_ignores_missing_values(self):
        prefs = FakePreferences()
        page = FakePage()
        backend = SharedPreferencesBackend(prefs, page)
        backend.schedule_load(("missing",))
        await _run_next(page)
        assert backend.get("missing") is None

    @pytest.mark.asyncio
    async def test_load_failure_continues(self):
        prefs = FakePreferences()
        prefs.fail_get = True
        page = FakePage()
        backend = SharedPreferencesBackend(prefs, page)
        backend.schedule_load(DEFAULT_KEYS)
        await _run_next(page)
        assert not backend.data

    @pytest.mark.asyncio
    async def test_store_failure_is_ignored(self):
        prefs = FakePreferences()
        prefs.fail_set = True
        page = FakePage()
        backend = SharedPreferencesBackend(prefs, page)
        backend["key"] = "value"
        await _run_next(page)
        assert backend["key"] == "value"

    def test_schedule_load_without_page_loop_is_safe(self):
        class BrokenPage:
            def run_task(self, handler, *args, **kwargs):
                raise RuntimeError("no loop")

        backend = SharedPreferencesBackend(FakePreferences(), BrokenPage())
        backend.schedule_load()
