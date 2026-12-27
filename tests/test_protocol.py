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

    @pytest.mark.parametrize("mac", ["AABBCCDDEEFF", "aa-bb-cc-dd-ee-ff"])
    def test_valid_compact_or_separated(self, mac):
        assert validate_mac(mac)
        assert normalize_mac(mac) == "AA:BB:CC:DD:EE:FF"

    @pytest.mark.parametrize("mac", ["AA:BB-CC:DD:EE:FF", "AA::BB:CC:DD:EE:FF", "GG1122334455", "1234"])
    def test_invalid_formats(self, mac):
        assert not validate_mac(mac)
        with pytest.raises(ValueError):
            normalize_mac(mac)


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
    async def test_invalid_mac_never_opens_socket(self):
        with patch("wol_app.protocol.socket.socket") as sock:
            ok, _ = await send_wol("not a mac", "255.255.255.255", 9)
            assert not ok
            sock.assert_not_called()

    @pytest.mark.asyncio
    async def test_success(self):
        with patch("wol_app.protocol.socket.socket") as mock_cls:
            mock_sock = MagicMock()
            mock_cls.return_value.__enter__.return_value = mock_sock
            ok, msg = await send_wol("AA:BB:CC:DD:EE:FF", "255.255.255.255", 9)
            assert ok is True
            assert "sent" in msg.lower()
            from wol_app.protocol import _SEND_COUNT
            assert mock_sock.sendto.call_count == _SEND_COUNT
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
            from wol_app.protocol import _SEND_COUNT
            assert mock_sock.sendto.call_count == _SEND_COUNT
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
    async def test_empty_mac(self):
        ok, msg = await send_wol("", "255.255.255.255", 9)
        assert ok is False
        assert "empty" in msg.lower()

    @pytest.mark.asyncio
    async def test_whitespace_mac(self):
        ok, msg = await send_wol("  ", "255.255.255.255", 9)
        assert ok is False
        assert "empty" in msg.lower()

    @pytest.mark.asyncio
    async def test_sends_multiple_packets(self):
        from wol_app.protocol import _SEND_COUNT
        with patch("wol_app.protocol.socket.socket") as mock_cls:
            mock_sock = MagicMock()
            mock_cls.return_value.__enter__.return_value = mock_sock
            ok, msg = await send_wol("AA-BB-CC-DD-EE-FF", "255.255.255.255", 9)
            assert ok is True
            assert str(_SEND_COUNT) in msg
            assert mock_sock.sendto.call_count == _SEND_COUNT

    @pytest.mark.asyncio
    async def test_multi_packet_network_error(self):
        with patch("wol_app.protocol.socket.socket") as mock_cls:
            mock_sock = MagicMock()
            mock_sock.sendto.side_effect = OSError("network unreachable")
            mock_cls.return_value.__enter__.return_value = mock_sock
            ok, msg = await send_wol("AA-BB-CC-DD-EE-FF", "255.255.255.255", 9)
            assert ok is False
            assert "network error" in msg.lower()
