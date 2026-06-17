"""UI string constants (English only)."""

STRINGS = {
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
}


def get_strings() -> dict[str, str]:
    """Return the English string table."""
    return STRINGS
