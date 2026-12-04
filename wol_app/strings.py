"""UI string constants with locale support.

Usage::

    s = get_strings()          # Auto-detect or English (default)
    s = get_strings("ru")      # Russian
    s["save"]                  # "Save" or "Сохранить"

Supported locales: ``en``, ``ru``.
"""

import logging

logger = logging.getLogger(__name__)

_EN: dict[str, str] = {
    "mac": "MAC address",
    "mac_hint": "XX:XX:XX:XX:XX:XX",
    "port": "Port",
    "port_hint": "9",
    "name": "Name",
    "name_hint": "My PC",
    "wake": "Wake Up",
    "save": "Save",
    "edit": "Edit",
    "delete": "Delete",
    "no_devices": "No saved devices",
    "invalid_mac": "Invalid MAC",
    "delete_title": "Delete device?",
    "delete_body": 'Are you sure you want to delete "{name}"?',
    "confirm": "Confirm",
    "cancel": "Cancel",
    "copy_mac": "Copy MAC",
    "copied": "Copied!",
    "device_deleted": 'Deleted "{name}"',
    "device_saved": 'Saved "{name}"',
    "enter_name": "Enter a name",
    "invalid_port": "Invalid port",
    "save_failed": "Save failed",
    "use_broadcast": "Use subnet broadcast",
    "broadcast_hint": "Broadcast address",
    "app_title": "WakeOnLAN",
    "app_subtitle": "Just another WOL utility",
    "save_device": "Save device",
    "crash_badge": "Crash log available — long-press icon to view",
    "crash_title": "Crash Log",
    "clear": "Clear",
    "close": "Close",
    "privacy": "Privacy Policy",
    "toggle_theme": "Toggle theme",
    "decryption_locked": "Decryption locked — wait 60s",
    "wol_rate_limited": "Rate limited — wait {wait}s",
    "loading_devices": "Loading devices…",
    "reset_data": "Reset all data",
    "reset_data_title": "Delete all app data?",
    "reset_data_body": "This deletes all saved devices, encryption keys, "
                       "crash log and rate-limit counters. Saved devices "
                       "cannot be recovered after the reset.",
    "data_reset": "All app data cleared",
}

_RU: dict[str, str] = {
    "mac": "MAC-адрес",
    "mac_hint": "XX:XX:XX:XX:XX:XX",
    "port": "Порт",
    "port_hint": "9",
    "name": "Имя",
    "name_hint": "Мой ПК",
    "wake": "Разбудить",
    "save": "Сохранить",
    "edit": "Правка",
    "delete": "Удалить",
    "no_devices": "Нет сохранённых устройств",
    "invalid_mac": "Некорректный MAC",
    "delete_title": "Удалить устройство?",
    "delete_body": 'Вы уверены, что хотите удалить "{name}"?',
    "confirm": "Подтвердить",
    "cancel": "Отмена",
    "copy_mac": "Копировать MAC",
    "copied": "Скопировано!",
    "device_deleted": 'Удалено "{name}"',
    "device_saved": 'Сохранено "{name}"',
    "enter_name": "Введите имя",
    "invalid_port": "Некорректный порт",
    "save_failed": "Ошибка сохранения",
    "use_broadcast": "Направленный broadcast",
    "broadcast_hint": "Broadcast-адрес",
    "app_title": "WakeOnLAN",
    "app_subtitle": "Just another WOL utility",
    "save_device": "Сохранить",
    "crash_badge": "Доступен лог ошибок — зажмите иконку для просмотра",
    "crash_title": "Лог ошибок",
    "clear": "Очистить",
    "close": "Закрыть",
    "privacy": "Политика конфиденциальности",
    "toggle_theme": "Сменить тему",
    "decryption_locked": "Расшифровка заблокирована — подождите 60с",
    "wol_rate_limited": "Лимит отправки — подождите {wait}с",
    "loading_devices": "Загрузка устройств…",
    "reset_data": "Сброс всех данных",
    "reset_data_title": "Удалить все данные приложения?",
    "reset_data_body": "Будут удалены все сохранённые устройства, ключи "
                       "шифрования, crash-лог и счётчики. Восстановить "
                       "устройства после сброса нельзя.",
    "data_reset": "Все данные приложения очищены",
}

_TABLES: dict[str, dict[str, str]] = {
    "en": _EN,
    "ru": _RU,
}


def _detect_locale() -> str:
    """Detect the system locale and return a supported locale code."""
    try:
        import ctypes

        windll = ctypes.windll.kernel32  # type: ignore[attr-defined]
        raw = windll.GetUserDefaultUILanguage()
        import locale as _lc
        raw_locale = _lc.windows_locale.get(raw, "")
        if raw_locale:
            lang = raw_locale.split("_")[0].lower()
            if lang in _TABLES:
                return lang
    except (AttributeError, ImportError, OSError, ValueError, IndexError) as exc:
        logger.debug("Windows locale detection failed: %s", exc)

    try:
        import locale as _lc
        raw = _lc.setlocale(_lc.LC_ALL, "")
        if raw:
            lang = raw.split("_")[0].lower()
            if lang in _TABLES:
                return lang
    except (_lc.Error, ValueError, IndexError) as exc:
        logger.debug("Locale detection failed: %s", exc)
    return "en"


def get_strings(locale: str | None = None) -> dict[str, str]:
    """Return the string table for *locale* (falls back to English).

    If *locale* is ``None`` (the default), the system locale is detected
    automatically.
    """
    if locale is None:
        locale = _detect_locale()
    return _TABLES.get(locale, _EN).copy()
