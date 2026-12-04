"""Synchronous dict-like cache backed by Flet's SharedPreferences service.

Flet 1.x removed the synchronous ``page.client_storage`` mapping in favour of
the asynchronous :class:`flet.SharedPreferences` service.  The rate limiters in
:mod:`wol_app.security` and :mod:`wol_app.ratelimit` are intentionally
synchronous, so this adapter preserves their pluggable backend contract:
reads are served from an in-memory cache, while writes are mirrored to
SharedPreferences on the page event loop (fire-and-forget).
"""

import logging
from collections.abc import Iterator, MutableMapping

import flet as ft

from wol_app.storage_keys import DECRYPT_COUNTER_KEY, SEND_HISTORY_KEY

logger = logging.getLogger(__name__)

DEFAULT_KEYS = (DECRYPT_COUNTER_KEY, SEND_HISTORY_KEY)


class SharedPreferencesBackend(MutableMapping[str, object]):
    """Dict-like view of a :class:`flet.SharedPreferences` store.

    Values are cached in memory so synchronous readers never block.  Writes
    update the cache immediately and schedule an async ``set()`` call on the
    page loop.  :meth:`load` hydrates the cache before the UI starts; until
    then readers fall back to the file backend in :mod:`wol_app.security`
    and :mod:`wol_app.ratelimit`.
    """

    def __init__(self, preferences: ft.SharedPreferences, page: ft.Page):
        self._preferences = preferences
        self._page = page
        self._data: dict[str, object] = {}

    async def load(self, keys: tuple[str, ...] = DEFAULT_KEYS) -> None:
        """Load *keys* from SharedPreferences into the memory cache."""
        for key in keys:
            try:
                value = await self._preferences.get(key)
            except Exception as exc:
                logger.warning("Failed to load %s from SharedPreferences: %s", key, exc)
                continue
            if value is not None:
                self._data[key] = value

    def schedule_load(self, keys: tuple[str, ...] = DEFAULT_KEYS) -> None:
        """Schedule an asynchronous load of *keys* into the memory cache."""
        try:
            self._page.run_task(self.load, keys)
        except Exception as exc:
            logger.warning("Failed to schedule SharedPreferences load: %s", exc)

    async def _store(self, key: str, value: str) -> None:
        try:
            await self._preferences.set(key, value)
        except Exception as exc:
            logger.warning("Failed to persist %s to SharedPreferences: %s", key, exc)

    def __getitem__(self, key: str) -> object:
        """Return the cached value for *key*."""
        return self._data[key]

    def __setitem__(self, key: str, value: object) -> None:
        """Cache *value* and mirror string values to SharedPreferences."""
        self._data[key] = value
        if not isinstance(value, str):
            logger.warning("SharedPreferences only stores strings, got %s", type(value))
            return
        try:
            self._page.run_task(self._store, key, value)
        except Exception as exc:
            logger.warning("Failed to schedule SharedPreferences write: %s", exc)

    def __delitem__(self, key: str) -> None:
        """Remove *key* from the in-memory cache."""
        del self._data[key]

    def __iter__(self) -> Iterator[str]:
        """Iterate over cached keys."""
        return iter(self._data)

    def __len__(self) -> int:
        """Return the number of cached keys."""
        return len(self._data)

    @property
    def preferences(self) -> ft.SharedPreferences:
        """The underlying Flet service."""
        return self._preferences

    @property
    def data(self) -> dict[str, object]:
        """In-memory snapshot of the cached values."""
        return dict(self._data)
