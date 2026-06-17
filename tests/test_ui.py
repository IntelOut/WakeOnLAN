"""Unit tests for the WolApp UI controller with a mocked Flet page."""

from unittest.mock import MagicMock, patch

import pytest

from wol_app.models import Device
from wol_app.storage import load_devices, save_devices
from wol_app.ui import WolApp
from wol_app.ui.app import _parse_port


def _mock_page():
    page = MagicMock()
    page.padding = None
    page.theme_mode = None
    page.overlay = []
    return page


class TestParsePort:
    """Tests for :func:`wol_app.ui.app._parse_port`."""

    def test_default(self):
        assert _parse_port("") == 9

    def test_whitespace(self):
        assert _parse_port("  ") == 9

    def test_valid(self):
        assert _parse_port("7") == 7

    def test_invalid(self):
        assert _parse_port("abc") is None

    def test_negative(self):
        assert _parse_port("-1") is None

    def test_leading_zero(self):
        assert _parse_port("09") == 9

    def test_out_of_range(self):
        assert _parse_port("0") is None
        assert _parse_port("65536") is None
        assert _parse_port("99999") is None


class TestWolApp:
    """Tests for :class:`wol_app.ui.WolApp`."""

    def test_init(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        assert app.page is page
        assert app._sending is False
        assert app._editing == -1

    def test_save_device(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app.mac.value = "AA:BB:CC:DD:EE:FF"
        app.name.value = "My PC"
        app._on_save(None)
        devs = load_devices()
        assert len(devs) == 1
        assert devs[0].name == "My PC"
        assert devs[0].mac == "AA:BB:CC:DD:EE:FF"

    def test_save_rejects_invalid_mac(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app.mac.value = "invalid"
        app.name.value = "Bad"
        app._on_save(None)
        assert load_devices() == []

    def test_save_rejects_empty_name(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app.mac.value = "AA:BB:CC:DD:EE:FF"
        app.name.value = ""
        app._on_save(None)
        assert load_devices() == []

    def test_save_rejects_invalid_port(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app.mac.value = "AA:BB:CC:DD:EE:FF"
        app.name.value = "PC"
        app.port.value = "abc"
        app._on_save(None)
        assert load_devices() == []

    def test_edit_device(self, patched_storage):
        save_devices([Device(name="Old", mac="AA:BB:CC:DD:EE:FF")])
        page = _mock_page()
        app = WolApp(page)
        app._edit_device("AA:BB:CC:DD:EE:FF")
        assert app.mac.value == "AA:BB:CC:DD:EE:FF"
        assert app.name.value == "Old"
        assert app._editing == 0

    @pytest.mark.asyncio
    async def test_delete_device(self, patched_storage):
        save_devices([Device(name="A", mac="AA:AA:AA:AA:AA:AA")])
        page = _mock_page()
        app = WolApp(page)
        await app._delete_device("AA:AA:AA:AA:AA:AA")
        assert load_devices() == []

    def test_clear_form(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app.mac.value = "AA:BB:CC:DD:EE:FF"
        app.name.value = "X"
        app.ip.value = "10.0.0.1"
        app.port.value = "7"
        app._editing = 0
        app._clear_form()
        assert app.mac.value == ""
        assert app.ip.value == "255.255.255.255"
        assert app.port.value == "9"
        assert app.name.value == ""
        assert app._editing == -1

    @pytest.mark.asyncio
    async def test_wake(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app.mac.value = "AA:BB:CC:DD:EE:FF"
        with patch("wol_app.ui.app.send_wol", return_value=(True, "sent")):
            await app._do_wake()
        assert app._sending is False
        assert app.wake_btn.disabled is False

    @pytest.mark.asyncio
    async def test_wake_invalid_mac(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app.mac.value = "bad"
        await app._do_wake()
        assert app._sending is False

    @pytest.mark.asyncio
    async def test_wake_invalid_port(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app.mac.value = "AA:BB:CC:DD:EE:FF"
        app.port.value = "xyz"
        await app._do_wake()
        assert app._sending is False

    @pytest.mark.asyncio
    async def test_wake_device(self, patched_storage):
        save_devices([Device(name="PC", mac="AA:BB:CC:DD:EE:FF")])
        page = _mock_page()
        app = WolApp(page)
        app._refresh()
        app.mac.value = ""
        with patch("wol_app.ui.app.send_wol", return_value=(True, "sent")):
            app._wake_device(Device(name="PC", mac="AA:BB:CC:DD:EE:FF"))
            await app._do_wake()
        assert app.mac.value == "AA:BB:CC:DD:EE:FF"

    def test_save_rejects_lockout(self, patched_storage):
        from wol_app.security import record_failure
        data_dir = __import__("os").environ["WOL_DATA_DIR"]
        for _ in range(5):
            record_failure(data_dir)
        page = _mock_page()
        app = WolApp(page)
        app.mac.value = "AA:BB:CC:DD:EE:FF"
        app.name.value = "PC"
        app._on_save(None)
        page.run_task.assert_called()
        assert load_devices() == []

    def test_show_snack(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app._show_snack("hello")
        assert len(page.overlay) == 1

    def test_show_snack_twice(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app._show_snack("first")
        app._show_snack("second")
        assert len(page.overlay) == 1

    def test_empty_state_visible(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        assert app._device_list.content is app.empty

    def test_non_empty_state(self, patched_storage):
        save_devices([Device(name="A", mac="AA:AA:AA:AA:AA:AA")])
        page = _mock_page()
        app = WolApp(page)
        assert len(app.list_view.controls) == 1
        assert app._device_list.content is app.list_view
