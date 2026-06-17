"""Unit tests for MAC validation, normalisation, and WOL sending."""

from unittest.mock import MagicMock, patch

import pytest

from wol_app.protocol import normalize_mac, send_wol, validate_mac


class TestValidateMac:
    """Tests for :func:`wol_app.protocol.validate_mac`."""

    def test_valid(self):
        assert validate_mac("AA:BB:CC:DD:EE:FF") is True

    def test_valid_lowercase(self):
        assert validate_mac("aa:bb:cc:dd:ee:ff") is True

    def test_valid_dash(self):
        assert validate_mac("AA-BB-CC-DD-EE-FF") is True

    def test_valid_whitespace(self):
        assert validate_mac("  AA:BB:CC:DD:EE:FF  ") is True

    def test_invalid(self):
        assert validate_mac("GG:HH:II:JJ:KK:LL") is False

    def test_invalid_short(self):
        assert validate_mac("AA:BB:CC:DD:EE") is False

    def test_invalid_empty(self):
        assert validate_mac("") is False

    def test_none_raises(self):
        with pytest.raises((AttributeError, TypeError)):
            validate_mac(None)


class TestNormalizeMac:
    """Tests for :func:`wol_app.protocol.normalize_mac`."""

    def test_colon(self):
        assert normalize_mac("aa:bb:cc:dd:ee:ff") == "AA:BB:CC:DD:EE:FF"

    def test_hyphen(self):
        assert normalize_mac("aa-bb-cc-dd-ee-ff") == "AA:BB:CC:DD:EE:FF"

    def test_mixed_case(self):
        assert normalize_mac("Aa:bB:cC:dD:eE:fF") == "AA:BB:CC:DD:EE:FF"

    def test_whitespace(self):
        assert normalize_mac("  aa:bb:cc:dd:ee:ff  ") == "AA:BB:CC:DD:EE:FF"


class TestSendWol:
    """Tests for :func:`wol_app.protocol.send_wol` with mocked sockets."""

    @pytest.mark.asyncio
    async def test_success(self):
        with patch("wol_app.protocol.socket.socket") as mock_cls:
            mock_sock = MagicMock()
            mock_cls.return_value.__enter__.return_value = mock_sock
            ok, msg = await send_wol("AA:BB:CC:DD:EE:FF", "255.255.255.255", 9)
            assert ok is True
            assert "sent" in msg.lower()
            mock_sock.setsockopt.assert_called_once()
            mock_sock.sendto.assert_called_once()
            pkt = mock_sock.sendto.call_args[0][0]
            assert len(pkt) == 102
            assert pkt[:6] == b"\xff" * 6

    @pytest.mark.asyncio
    async def test_custom_ip_port(self):
        with patch("wol_app.protocol.socket.socket") as mock_cls:
            mock_sock = MagicMock()
            mock_cls.return_value.__enter__.return_value = mock_sock
            ok, _ = await send_wol("11:22:33:44:55:66", "192.168.1.255", 7)
            assert ok is True
            addr = mock_sock.sendto.call_args[0][1]
            assert addr == ("192.168.1.255", 7)

    @pytest.mark.asyncio
    async def test_error(self):
        with patch("wol_app.protocol.socket.socket") as mock_cls:
            mock_sock = MagicMock()
            mock_cls.return_value.__enter__.return_value = mock_sock
            mock_sock.sendto.side_effect = OSError("fail")
            ok, msg = await send_wol("AA:BB:CC:DD:EE:FF", "255.255.255.255", 9)
            assert ok is False
            assert "fail" in msg.lower()

    @pytest.mark.asyncio
    async def test_hyphen_mac(self):
        with patch("wol_app.protocol.socket.socket") as mock_cls:
            mock_sock = MagicMock()
            mock_cls.return_value.__enter__.return_value = mock_sock
            ok, _ = await send_wol("AA-BB-CC-DD-EE-FF", "255.255.255.255", 9)
            assert ok is True

    @pytest.mark.asyncio
    async def test_empty_mac(self):
        ok, msg = await send_wol("", "255.255.255.255", 9)
        assert ok is False
        assert "empty" in msg.lower()

    @pytest.mark.asyncio
    async def test_whitespace_mac(self):
        ok, msg = await send_wol("  ", "255.255.255.255", 9)
        assert ok is False
        assert "empty" in msg.lower()
