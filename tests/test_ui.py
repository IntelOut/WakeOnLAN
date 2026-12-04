"""Unit tests for the WolApp UI controller with a mocked Flet page."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from wol_app.config import PRIVACY_POLICY_URL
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
        assert app._loading is False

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
        app.port.value = "7"
        app._editing = 0
        app._clear_form()
        assert app.mac.value == ""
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
        await app._refresh_async()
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
        page.show_dialog.assert_called_once()
        assert app._snackbar is not None

    def test_show_snack_twice(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app._show_snack("first")
        first = app._snackbar
        app._show_snack("second")
        assert page.show_dialog.call_count == 2
        assert first is not app._snackbar
        assert first.open is False

    @pytest.mark.asyncio
    async def test_clipboard_copy(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app._clipboard = AsyncMock()
        await app._do_copy("AA:BB:CC:DD:EE:FF")
        app._clipboard.set.assert_awaited_once_with("AA:BB:CC:DD:EE:FF")

    @pytest.mark.asyncio
    async def test_clipboard_errors_are_ignored(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app._clipboard = AsyncMock()
        app._clipboard.set.side_effect = RuntimeError("unsupported")
        await app._do_copy("text")

    def test_copy_to_clipboard_schedules_task(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app._copy_to_clipboard("text")
        page.run_task.assert_called()

    @pytest.mark.asyncio
    async def test_haptic_feedback(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app._haptic = AsyncMock()
        await app._do_haptic()
        app._haptic.vibrate.assert_awaited_once()

    def test_haptic_feedback_schedules_task(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app._haptic_feedback()
        page.run_task.assert_called()

    @pytest.mark.asyncio
    async def test_open_privacy_policy_uses_url(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        app._url_launcher = AsyncMock()
        await app._do_open_privacy_policy()
        app._url_launcher.launch_url.assert_awaited_once_with(PRIVACY_POLICY_URL)

    def test_privacy_policy_schedules_task(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        page.run_task.reset_mock()
        app._open_privacy_policy(None)
        page.run_task.assert_called_once()

    def test_reset_data_calls_clear_all_data(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        dlg = MagicMock()
        with patch("wol_app.storage.clear_all_data") as clear:
            app._do_reset_data(dlg)
        clear.assert_called_once()

    def test_close_dialog_pops_top_dialog(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        dlg = MagicMock()
        dlg.open = True
        page._dialogs.controls = [dlg]
        app._close_dialog(dlg)
        page.pop_dialog.assert_called_once()
        dlg.update.assert_not_called()

    def test_close_dialog_updates_when_not_top(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        dlg = MagicMock()
        dlg.open = True
        top = MagicMock()
        top.open = True
        page._dialogs.controls = [dlg, top]
        app._close_dialog(dlg)
        page.pop_dialog.assert_not_called()
        assert dlg.open is False
        dlg.update.assert_called_once()

    def test_empty_state_visible(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        assert app._device_list.content is app.empty

    @pytest.mark.asyncio
    async def test_non_empty_state(self, patched_storage):
        save_devices([Device(name="A", mac="AA:AA:AA:AA:AA:AA")])
        page = _mock_page()
        app = WolApp(page)
        await app._refresh_async()
        assert len(app.list_view.controls) == 1
        assert app._device_list.content is app.list_view

    def test_init_sets_loading_false(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        assert app._loading is False

    def test_wol_rate_limit_check_allowed(self, patched_storage):
        page = _mock_page()
        app = WolApp(page)
        assert app._check_wol_rate_limit() is True

    def test_wol_rate_limit_blocked(self, patched_storage):
        data_dir = __import__("os").environ["WOL_DATA_DIR"]
        from wol_app.ratelimit import record_send
        for _ in range(10):
            record_send(data_dir)
        page = _mock_page()
        app = WolApp(page)
        assert app._check_wol_rate_limit() is False

    def test_wake_button_checks_rate_limit(self, patched_storage):
        data_dir = __import__("os").environ["WOL_DATA_DIR"]
        from wol_app.ratelimit import record_send
        for _ in range(10):
            record_send(data_dir)
        page = _mock_page()
        app = WolApp(page)
        with patch("wol_app.ui.app.send_wol") as mock_send:
            app._on_wake(None)
            mock_send.assert_not_called()

    @pytest.mark.asyncio
    async def test_refresh_async_populates_list(self, patched_storage):
        save_devices([Device(name="A", mac="AA:AA:AA:AA:AA:AA")])
        page = _mock_page()
        app = WolApp(page)
        assert len(app.list_view.controls) == 0
        await app._refresh_async()
        assert len(app.list_view.controls) == 1
