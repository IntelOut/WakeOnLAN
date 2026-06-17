"""Device data model for Wake-on-LAN."""

from dataclasses import asdict, dataclass


@dataclass
class Device:
    """A network device that can be woken via Wake-on-LAN.

    Attributes:
        name: Human-readable device label.
        mac: MAC address in XX:XX:XX:XX:XX:XX format.
        ip: Target IP or broadcast address (default 255.255.255.255).
        port: UDP port (default 9).

    """

    name: str
    mac: str
    ip: str = "255.255.255.255"
    port: int = 9

    def to_dict(self) -> dict:
        """Serialize to a JSON-compatible dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Device":
        """Deserialize from a dictionary created by `to_dict`."""
        return cls(
            name=data.get("name", ""),
            mac=data.get("mac", ""),
            ip=data.get("ip", "255.255.255.255"),
            port=data.get("port", 9),
        )
