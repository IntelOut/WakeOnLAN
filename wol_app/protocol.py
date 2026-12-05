"""WOL protocol: MAC validation, normalisation, and magic-packet sending."""

import asyncio
import logging
import re
import socket

logger = logging.getLogger(__name__)


def validate_mac(mac: str) -> bool:
    """Return True if *mac* matches XX:XX:XX:XX:XX:XX or XX-XX-XX-XX-XX-XX."""
    return re.fullmatch(r"([0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}", mac.strip()) is not None


def normalize_mac(mac: str) -> str:
    """Convert MAC to uppercase colon-separated form.

    Accepts input with colons, hyphens, or plain hex.
    """
    return ":".join(p.upper() for p in mac.strip().replace("-", ":").split(":") if p)


async def send_wol(mac_address: str, ip: str, port: int) -> tuple[bool, str]:
    """Send a WOL magic packet and return (success, message).

    Returns ``(False, ...)`` immediately if *mac_address* is empty.
    """
    if not mac_address.strip():
        return (False, "MAC address is empty")
    mac_bytes = bytes.fromhex(mac_address.replace(":", "").replace("-", ""))
    packet = b"\xff" * 6 + mac_bytes * 16
    loop = asyncio.get_running_loop()

    def _send():
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            sock.sendto(packet, (ip.strip(), port))

    try:
        await asyncio.wait_for(loop.run_in_executor(None, _send), timeout=10)
        return (True, f"Sent to {mac_address}")
    except TimeoutError as e:
        return (False, f"Timeout: {e}")
    except (OSError, PermissionError) as e:
        return (False, f"Network error: {e}")
    except Exception as e:  # noqa: BLE001 — surface any unexpected error to the UI
        logger.exception("Unexpected error sending WOL packet: %s", e)
        return (False, f"Error: {e}")
