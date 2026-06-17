"""Integration tests combining protocol, storage, and full workflows."""

from unittest.mock import MagicMock, patch

import pytest

from wol_app.models import Device
from wol_app.protocol import send_wol, validate_mac
from wol_app.storage import load_devices, save_devices


class TestIntegration:
    """Tests that exercise multiple layers together."""

    @pytest.mark.asyncio
    async def test_validate_and_send(self):
        mac = "AA:BB:CC:DD:EE:FF"
        assert validate_mac(mac) is True
        with patch("wol_app.protocol.socket.socket") as mock_cls:
            mock_sock = MagicMock()
            mock_cls.return_value.__enter__.return_value = mock_sock
            ok, msg = await send_wol(mac, "255.255.255.255", 9)
            assert ok is True
            assert "sent" in msg.lower()

    def test_save_then_load(self, patched_storage):
        mac = "AA:BB:CC:DD:EE:FF"
        save_devices([Device(name="PC", mac=mac)])
        loaded = load_devices()
        assert loaded[0].mac == "AA:BB:CC:DD:EE:FF"

    @pytest.mark.asyncio
    async def test_save_then_load_and_send(self, patched_storage):
        save_devices([Device(name="PC", mac="AA:BB:CC:DD:EE:FF")])
        loaded = load_devices()
        with patch("wol_app.protocol.socket.socket") as mock_cls:
            mock_sock = MagicMock()
            mock_cls.return_value.__enter__.return_value = mock_sock
            ok, _ = await send_wol(loaded[0].mac, "255.255.255.255", 9)
            assert ok is True
