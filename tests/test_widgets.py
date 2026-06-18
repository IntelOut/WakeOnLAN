"""Smoke tests for UI widget rendering (not end-to-end)."""

from unittest.mock import MagicMock

from wol_app.strings import get_strings
from wol_app.ui.widgets import build_device_card

_s = get_strings()


class TestWidgets:
    """Minimal smoke tests to ensure widgets build without crashing."""

    def test_device_card(self):
        dev = MagicMock()
        dev.name = "Test"
        dev.mac = "AA:BB:CC:DD:EE:FF"
        dev.ip = "10.0.0.1"
        dev.port = 9
        card = build_device_card(dev, 0, lambda d: None, lambda i: None, lambda m, n: None, _s, lambda t: None)
        assert card is not None

    def test_device_card_has_buttons(self):
        dev = MagicMock()
        dev.name = "Test"
        dev.mac = "AA:BB:CC:DD:EE:FF"
        dev.ip = "10.0.0.1"
        dev.port = 9
        card = build_device_card(dev, 0, lambda d: None, lambda i: None, lambda m, n: None, _s, lambda t: None)
        content = card.content.content
        btn_row = content.controls[2]
        assert len(btn_row.controls) == 3
