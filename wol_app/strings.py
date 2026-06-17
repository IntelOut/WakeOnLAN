"""UI string constants with locale support.

Usage::

    s = get_strings()          # English (default)
    s = get_strings("ru")      # Russian
    s["save"]                  # "Save" or "Сохранить"
"""

_EN: dict[str, str] = {
    "mac": "MAC address",
    "mac_hint": "XX:XX:XX:XX:XX:XX",
    "ip": "IP",
    "ip_hint": "255.255.255.255",
    "port": "Port",
    "port_hint": "9",
    "name": "Name",
    "name_hint": "My PC",
    "wake": "Wake Up",
    "save": "Save",
    "delete": "Delete",
    "no_devices": "No saved devices",
    "invalid_mac": "Invalid MAC",
    "delete_title": "Delete device?",
    "delete_body": 'Are you sure you want to delete "{name}"?',
    "confirm": "Confirm",
    "cancel": "Cancel",
}

_TABLES: dict[str, dict[str, str]] = {
    "en": _EN,
}


def get_strings(locale: str = "en") -> dict[str, str]:
    """Return the string table for *locale* (falls back to English)."""
    return _TABLES.get(locale, _EN)
