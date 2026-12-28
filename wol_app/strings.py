"""UI string constants with locale support.

Usage::

    s = get_strings()              # Auto-detect or English (default)
    s = get_strings("ru")          # Russian
    s = get_strings(page=page)     # Use Flet page.locale (preferred)

Supported locales: ``en``, ``ru``.
"""

import logging
import os
import sys

logger = logging.getLogger(__name__)

_EN: dict[str, str] = {
    "accept": "Accept",
    "accept_title": "User Agreement",
    "accept_body": "Review the documents and explicitly accept both items below to continue.",
    "accept_terms": "I accept the User Agreement and License Agreement",
    "accept_data": "I consent to local processing of data as described in the Privacy Policy",
    "decline": "Decline and exit",
    "accept_error": "Could not save your consent. Nothing was accepted; try again.",
    "accept_license": "View License Agreement",
    "accept_user_agreement": "View User Agreement",
    "accept_privacy": "View Privacy Policy",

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
    "copied": "Copied!",
    "device_deleted": 'Deleted "{name}"',
    "device_saved": 'Saved "{name}"',
    "enter_name": "Enter a name",
    "invalid_port": "Invalid port",
    "save_failed": "Save failed",
    "load_failed": "Could not load saved devices. Existing data was not changed.",
    "app_title": "WakeOnLAN",
    "app_subtitle": "Just another Wake-on-LAN utility",
    "save_device": "Save device",
    "crash_badge": "Crash log available — long-press icon to view",
    "crash_title": "Crash Log",
    "clear": "Clear",
    "close": "Close",
    "toggle_theme": "Toggle theme",
    "decryption_locked": "Decryption locked — wait 60s",
    "wol_rate_limited": "Rate limited — wait {wait}s",
    "reset_data": "Reset data",
    "reset_data_title": "Clear all devices?",
    "reset_data_body": "This will delete all saved devices. "
                       "Use this only if decryption keeps failing and "
                       "you want to start fresh.",
    "data_reset": "Device data cleared",
    "legal_footer": "License Agreement | Privacy Policy",
    "revoke_consent": "Revoke Consent",
    "revoke_consent_title": "Revoke Consent & Delete Data",
    "revoke_consent_body": "This will permanently delete all saved device data, encryption keys, and crash logs. The app will restart and ask you to accept the agreement again. Continue?",
    "consent_revoked": "Consent revoked; application data cleanup completed",
    "consent_cleanup_failed": "Consent was revoked, but some data could not be deleted. Remove it manually or retry.",
    "contact_operator": "Contact: privacy@intelout.ru",
}

_RU: dict[str, str] = {
    "accept": "Принять",
    "accept_title": "Пользовательское соглашение",
    "accept_body": "Ознакомьтесь с документами и отдельно подтвердите оба пункта, чтобы продолжить.",
    "accept_terms": "Принимаю пользовательское и лицензионное соглашения",
    "accept_data": "Согласен на локальную обработку данных согласно политике конфиденциальности",
    "decline": "Отказаться и выйти",
    "accept_error": "Не удалось сохранить согласие. Оно не принято. Попробуйте ещё раз.",
    "accept_license": "Посмотреть лицензионное соглашение",
    "accept_user_agreement": "Посмотреть пользовательское соглашение",
    "accept_privacy": "Посмотреть политику конфиденциальности",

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
    "copied": "Скопировано!",
    "device_deleted": 'Удалено "{name}"',
    "device_saved": 'Сохранено "{name}"',
    "enter_name": "Введите имя",
    "invalid_port": "Некорректный порт",
    "save_failed": "Ошибка сохранения",
    "load_failed": "Не удалось загрузить устройства. Сохранённые данные не изменены.",
    "app_title": "WakeOnLAN",
    "app_subtitle": "Just another Wake-on-LAN utility",
    "save_device": "Сохранить устройство",
    "crash_badge": "Доступен лог ошибок — зажмите иконку для просмотра",
    "crash_title": "Лог ошибок",
    "clear": "Очистить",
    "close": "Закрыть",
    "toggle_theme": "Сменить тему",
    "decryption_locked": "Расшифровка заблокирована — подождите 60с",
    "wol_rate_limited": "Лимит отправки — подождите {wait}с",
    "reset_data": "Сброс данных",
    "reset_data_title": "Удалить все устройства?",
    "reset_data_body": "Все сохранённые устройства будут удалены. "
                       "Используйте, только если расшифровка постоянно "
                       "ошибается и вы хотите начать заново.",
    "data_reset": "Данные устройств очищены",
    "legal_footer": "Лицензионное соглашение | Политика конфиденциальности",
    "revoke_consent": "Отозвать согласие",
    "revoke_consent_title": "Отзыв согласия и удаление данных",
    "revoke_consent_body": "Все сохранённые устройства, ключи шифрования и crash-log будут безвозвратно удалены. Приложение перезапустится и запросит принятие согласия заново. Продолжить?",
    "consent_revoked": "Согласие отозвано, очистка данных приложения завершена",
    "consent_cleanup_failed": "Согласие отозвано, но не все данные удалось удалить. Очистите их вручную или повторите попытку.",
    "contact_operator": "Контакты: privacy@intelout.ru",
}

_TABLES: dict[str, dict[str, str]] = {
    "en": _EN,
    "ru": _RU,
}


def detect_locale(page=None) -> str:
    """Detect the system locale and return a supported locale code.

    Optionally accepts a Flet *page* object whose ``locale`` attribute
    takes priority over all other detection mechanisms.
    """
    return _detect_locale(page)


def _detect_locale_from_page(page=None) -> str | None:
    """Detect locale from a Flet page object (page.locale), or None."""
    if page is None:
        return None
    try:
        raw = getattr(page, "locale", None)
        if raw and isinstance(raw, str):
            lang = raw.split("_")[0].split("-")[0].lower()
            if lang in _TABLES:
                return lang
    except Exception:
        pass
    return None


def _android_locale_from_jnius() -> str | None:
    """Detect locale via Android's ``java.util.Locale`` (pyjnius)."""
    try:
        import jnius  # type: ignore[import-not-found]
        autoclass = jnius.autoclass
        locale = autoclass("java.util.Locale")
        raw = str(locale.getDefault())
        if raw:
            lang = raw.split("_", maxsplit=1)[0].lower()
            if lang in _TABLES:
                return lang
    except ImportError:
        logger.debug("pyjnius not available for Android locale detection")
    except Exception as exc:
        logger.debug("Android locale detection via jnius failed: %s", exc)
    return None


def _detect_locale(page=None) -> str:
    """Detect the system locale and return a supported locale code.

    Detection order:
    1. Flet ``page.locale`` (when provided)
    2. Android ``java.util.Locale`` (when on Android with pyjnius)
    3. Windows ``GetUserDefaultUILanguage`` (ctypes)
    4. Python ``locale.setlocale``
    5. Android ``LANG``/``LC_ALL``/``LC_MESSAGES`` env vars
    6. English fallback
    """
    # 1. Flet page.locale (overrides everything)
    result = _detect_locale_from_page(page)
    if result:
        return result

    # 2. Android pyjnius
    result = _android_locale_from_jnius()
    if result:
        return result

    # 3. Windows GetUserDefaultUILanguage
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

    # 4. Python locale.setlocale
    try:
        import locale as _lc
        raw = _lc.setlocale(_lc.LC_ALL, "")
        if raw:
            lang = raw.split("_")[0].lower()
            if lang in _TABLES:
                return lang
    except (_lc.Error, ValueError, IndexError) as exc:
        logger.debug("Locale detection failed: %s", exc)

    # 5. Android env vars (fallback without pyjnius)
    if sys.platform == "android":
        for var in ("LANG", "LC_ALL", "LC_MESSAGES"):
            val = os.environ.get(var, "")
            if val:
                lang = val.split(".")[0].split("_")[0].lower()
                if lang in _TABLES:
                    return lang

    return "en"


def get_strings(locale: str | None = None, page=None) -> dict[str, str]:
    """Return the string table for *locale* (falls back to English).

    If *locale* is ``None`` (the default), the system locale is detected
    automatically.  Pass a Flet *page* object to use ``page.locale`` as
    the primary detection source.
    """
    if locale is None:
        locale = _detect_locale(page)
    return _TABLES.get(locale, _EN).copy()
