"""Device data model for Wake-on-LAN.

Schema migration notes:
    v0.2–v0.3: ``ip`` field was used for subnet-directed broadcast.
    v0.4:   ``ip`` deprecated — all packets use ``255.255.255.255``.
            ``to_dict()`` no longer serialises ``ip``.
"""

from dataclasses import dataclass


@dataclass
class Device:
    """A network device that can be woken via Wake-on-LAN.

    Attributes:
        name: Human-readable device label.
        mac: MAC address in XX:XX:XX:XX:XX:XX format.
        port: UDP port (default 9).

    .. deprecated::
        ``ip`` is kept for backward compatibility with v0.2–v0.3 data
        but is no longer serialised or used at runtime.

    """

    name: str
    mac: str
    ip: str = "255.255.255.255"
    port: int = 9

    def to_dict(self) -> dict:
        """Serialize to a JSON-compatible dictionary (excludes deprecated ``ip``)."""
        return {"name": self.name, "mac": self.mac, "port": self.port}

    @classmethod
    def from_dict(cls, data: dict) -> "Device":
        """Deserialize from a dictionary created by ``to_dict`` (or legacy format)."""
        return cls(
            name=data.get("name", ""),
            mac=data.get("mac", ""),
            ip=data.get("ip", "255.255.255.255"),
            port=data.get("port", 9),
        )
