"""WOL protocol: MAC validation, normalisation, and magic-packet sending."""

import asyncio
import logging
import re
import socket

logger = logging.getLogger(__name__)

#: Number of magic packets sent per call (UDP is unreliable).
PACKETS_PER_SEND = 3
_SEND_COUNT = PACKETS_PER_SEND


def validate_mac(mac: str) -> bool:
    """Accept six hex octets separated consistently, or twelve plain hex digits."""
    return re.fullmatch(
        r"(?:[0-9A-Fa-f]{12}|[0-9A-Fa-f]{2}([:-])(?:[0-9A-Fa-f]{2}\1){4}[0-9A-Fa-f]{2})",
        mac.strip(),
    ) is not None


def normalize_mac(mac: str) -> str:
    """Convert MAC to uppercase colon-separated form.

    Accepts input with colons, hyphens, or plain hex.
    """
    if not validate_mac(mac):
        raise ValueError("Invalid MAC address")
    compact = mac.strip().replace(":", "").replace("-", "").upper()
    return ":".join(compact[i:i + 2] for i in range(0, 12, 2))


async def send_wol(mac_address: str, ip: str, port: int) -> tuple[bool, str]:
    """Send WOL magic packets and return (success, message).

    Sends :data:`_SEND_COUNT` (3) packets in quick succession to
    improve reliability over lossy UDP.

    Returns ``(False, ...)`` immediately if *mac_address* is empty.
    """
    if not validate_mac(mac_address):
        return (False, "Invalid MAC address" if mac_address.strip() else "MAC address is empty")
    if not 1 <= port <= 65535:
        return (False, f"Invalid port: {port}")
    mac_bytes = bytes.fromhex(normalize_mac(mac_address).replace(":", ""))
    packet = b"\xff" * 6 + mac_bytes * 16
    loop = asyncio.get_running_loop()

    def _send():
        """Send the magic packet *_SEND_COUNT* times over UDP broadcast."""
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            for _ in range(_SEND_COUNT):
                sock.sendto(packet, (ip.strip(), port))

    try:
        await asyncio.wait_for(loop.run_in_executor(None, _send), timeout=10)
        return (True, f"Sent to {mac_address} ({_SEND_COUNT}x)")
    except TimeoutError as e:
        return (False, f"Timeout: {e}")
    except (OSError, PermissionError) as e:
        return (False, f"Network error: {e}")
    except Exception as e:  # noqa: BLE001 — surface any unexpected error to the UI
        logger.exception("Unexpected error sending WOL packet: %s", e)
        return (False, f"Error: {e}")
