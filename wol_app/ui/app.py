import asyncio
import logging

import flet as ft

from wol_app.models import Device
from wol_app.protocol import normalize_mac, send_wol, validate_mac
from wol_app.storage import load_devices, save_devices
from wol_app.strings import get_strings
from wol_app.ui.widgets import build_device_card

logger = logging.getLogger(__name__)

s = get_strings()


def _parse_port(raw: str) -> int | None:
    """Parse a port string; return 9 if empty, None if invalid or out of range."""
    raw = raw.strip()
    if not raw:
        return 9
    if not raw.isdigit():
        return None
    port = int(raw)
    if not 1 <= port <= 65535:
        return None
    return port


class WolApp:
    """Root controller that owns all UI controls and event handlers."""

    def __init__(self, page: ft.Page, crash_log: str | None = None):
        """Bind the page, build the UI, and optionally show a crash banner."""
        global s
        s = get_strings()
        self.page = page
        self._sending = False
        self._editing = -1
        self._snackbar: ft.SnackBar | None = None
        self._crash_log = crash_log
        self._mac_debounce_task: asyncio.Task | None = None
        self._build_ui()
        if crash_log:
            self._show_crash_badge(crash_log)

    def _show_crash_badge(self, log: str):
        """Show a snackbar hint that a crash log is available."""
        self._show_snack("Crash log available — long-press icon to view", True)

    def _show_crash_dialog(self, log: str):
        """Display a dialog with the full crash log content."""
        dlg: ft.AlertDialog = ft.AlertDialog(
            title=ft.Text("Crash Log", weight=ft.FontWeight.W_700),
            content=ft.Container(
                ft.Column([
                    ft.Text(log, size=11, font_family="monospace", selectable=True),
                ], scroll=ft.ScrollMode.AUTO),
                height=400,
            ),
            actions=[
                ft.TextButton("Clear", on_click=lambda _: self._clear_crash_and_close(dlg)),
                ft.TextButton("Close", on_click=lambda _: self._close_dlg(dlg)),
            ],
        )
        self.page.show_dialog(dlg)
        self.page.update()

    def _clear_crash_and_close(self, dlg):
        """Clear the crash log file and close the dialog."""
        dlg.open = False
        self.page.pop_dialog()
        self._crash_log = None
        try:
            from wol_app import crash
            crash.clear()
        except ImportError:
            pass

    def _close_dlg(self, dlg):
        """Close the currently open dialog."""
        dlg.open = False
        self.page.pop_dialog()
        self.page.update()

    async def _delete_device(self, mac: str):
        """Remove a device by its MAC address and refresh the list."""
        devices = load_devices()
        idx = next((i for i, d in enumerate(devices) if d.mac == mac), -1)
        if idx >= 0:
            d = devices.pop(idx)
            save_devices(devices)
            self._refresh()
            self._show_snack(s["device_deleted"].format(name=d.name))

    def _on_delete_confirmed(self, dlg, mac: str):
        """Close the confirmation dialog and proceed with device deletion."""
        dlg.open = False
        self.page.pop_dialog()
        self.page.run_task(self._delete_device, mac)

    def _copy_to_clipboard(self, text: str):
        """Copy text to the system clipboard."""
        if hasattr(self.page, "set_clipboard"):
            self.page.set_clipboard(text)
        self._show_snack(s["copied"])

    def _build_ui(self):
        """Construct all UI controls and add them to the page."""
        self._button_bg = self.page.theme.color_scheme.primary if self.page.theme else None
        self.mac = ft.TextField(
            label=s["mac"], hint_text=s["mac_hint"],
            prefix_icon=ft.Icons.WIFI, border_radius=12, expand=True,
            on_change=self._on_mac_change,
        )
        self.ip = ft.TextField(
            label=s["ip"], hint_text=s["ip_hint"],
            prefix_icon=ft.Icons.LAN, border_radius=12, expand=True,
            value="255.255.255.255",
        )
        self.port = ft.TextField(
            label=s["port"], hint_text=s["port_hint"],
            prefix_icon=ft.Icons.SETTINGS_ETHERNET, border_radius=12,
            value="9", width=100,
        )
        self.name = ft.TextField(
            label=s["name"], hint_text=s["name_hint"],
            prefix_icon=ft.Icons.LABEL_OUTLINE, border_radius=12, expand=True,
        )
        self.save_btn = ft.FilledButton(
            content=ft.Row([
                ft.Icon(ft.Icons.SAVE, size=20, color=ft.Colors.GREY_400),
                ft.Text(s["save"], size=16, color=ft.Colors.GREY_400),
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
            expand=True, on_click=self._on_save,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=12),
                padding=ft.Padding.symmetric(vertical=14),
            ),
        )
        self.wake_btn = ft.FilledButton(
            content=ft.Row([
                ft.Icon(ft.Icons.POWER_SETTINGS_NEW, size=20, color=ft.Colors.GREY_400),
                ft.Text(s["wake"], size=16, color=ft.Colors.GREY_400),
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
            expand=True, on_click=self._on_wake,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=12),
                padding=ft.Padding.symmetric(vertical=14),
            ),
        )
        self.broadcast_checkbox = ft.Checkbox(
            label=s["use_broadcast"],
            value=True,
            visible=False,
            on_change=self._on_broadcast_toggle,
        )
        self.loading = ft.ProgressRing(width=20, height=20, visible=False)
        self.list_view = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, expand=True)
        self.empty = ft.Container(
            content=ft.Column(
                [ft.Icon(ft.Icons.DEVICES_OTHER_OUTLINED, size=64, color=ft.Colors.GREY_400),
                 ft.Text(s["no_devices"], size=16, color=ft.Colors.GREY_500,
                         text_align=ft.TextAlign.CENTER)],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                expand=True,
            ),
            alignment=ft.alignment.Alignment.CENTER,
            expand=True,
        )
        self._device_list = ft.Container(expand=True)

        self.page.add(
            ft.SafeArea(
                ft.Column([
                    ft.Container(
                        ft.Column([
                            ft.Row([
                                ft.GestureDetector(
                                    content=ft.Image(src="project.png", width=64, height=64),
                                    on_long_press=lambda _: self._show_crash_dialog(self._crash_log)
                                    if self._crash_log else None,
                                ),
                                ft.Column([
                                    ft.Text("WakeOnLAN", size=20, weight=ft.FontWeight.W_700),
                                    ft.Text("Just another Wake-on-LAN utility", size=12,
                                            color=ft.Colors.GREY_500),
                                ], spacing=0),
                            ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            ft.Divider(height=12),
                            ft.Row([self.mac], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            ft.Text("Save device", size=16, weight=ft.FontWeight.W_600),
                            ft.Row([self.name, self.save_btn],
                                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            ft.Row([self.ip, self.port],
                                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            ft.Row([self.broadcast_checkbox],
                                   alignment=ft.MainAxisAlignment.START),
                            ft.Divider(height=8),
                            self.wake_btn,
                            ft.Row([self.loading],
                                   alignment=ft.MainAxisAlignment.CENTER),
                        ], spacing=8),
                        padding=ft.Padding.all(16),
                    ),
                    ft.Container(
                        self._device_list,
                        expand=True,
                        padding=ft.Padding(left=16, right=16, bottom=16),
                    ),
                ], expand=True, spacing=0),
                expand=True,
            ),
        )

        self._refresh()

    def _on_broadcast_toggle(self, e):
        """Toggle between broadcast and custom IP mode."""
        if self.broadcast_checkbox.value:
            self.ip.value = "255.255.255.255"
            self.ip.read_only = True
        else:
            self.ip.read_only = False
        self.page.update()

    async def _debounced_mac_format(self):
        """Debounced MAC validation: wait 100ms then update error state."""
        await asyncio.sleep(0.1)
        current = self.mac.value or ""
        self.mac.error_text = None if not current.strip() or validate_mac(current) else s["invalid_mac"]
        self.page.update()

    def _on_mac_change(self, e):
        """Auto-format MAC input to XX:XX:XX:XX:XX:XX on 12 hex chars."""
        raw = self.mac.value or ""
        cleaned = raw.replace("-", "").replace(":", "")
        if len(cleaned) == 12 and cleaned.isalnum():
            formatted = ":".join(cleaned[i:i+2].upper() for i in range(0, 12, 2))
            if formatted != raw:
                self.mac.value = formatted
                self.mac.error_text = None if validate_mac(formatted) else s["invalid_mac"]
                self.page.update()
                return
        if self._mac_debounce_task:
            self._mac_debounce_task.cancel()
        self._mac_debounce_task = asyncio.create_task(self._debounced_mac_format())

    def _close_snackbar(self):
        """Close the current snackbar by removing it from overlay."""
        if self._snackbar:
            self._snackbar.open = False
            self._snackbar.visible = False
            try:
                if self._snackbar in self.page.overlay:
                    self.page.overlay.remove(self._snackbar)
            except (AttributeError, ValueError):
                pass
            self._snackbar = None
            self.page.update()

    def _show_snack(self, msg: str, error: bool = False):
        """Show a floating snackbar, replacing any existing one."""
        self._close_snackbar()
        self._snackbar = ft.SnackBar(
            content=ft.Text(msg, size=14),
            bgcolor=ft.Colors.RED_ACCENT_700 if error else None,
            duration=4000,
            open=True,
            behavior=ft.SnackBarBehavior.FLOATING,
        )
        self.page.overlay.append(self._snackbar)
        self.page.update()

    async def _flash_button(self, btn: ft.FilledButton):
        """Flash button background to GREY_400 for 150ms."""
        assert btn.style is not None
        original = btn.style.bgcolor
        btn.style.bgcolor = ft.Colors.GREY_400
        self.page.update()
        await asyncio.sleep(0.15)
        btn.style.bgcolor = original
        self.page.update()

    def _on_save(self, e):
        """Validate inputs and save the device, updating if editing."""
        self.page.run_task(self._flash_button, self.save_btn)
        mac = self.mac.value.strip() if self.mac.value else ""
        name = self.name.value.strip() if self.name.value else ""
        if not validate_mac(mac):
            self._show_snack(s["invalid_mac"], True)
            return
        if not name:
            self._show_snack(s["enter_name"], True)
            return
        ip = self.ip.value.strip() or "255.255.255.255"
        port = _parse_port(self.port.value)
        if port is None:
            self._show_snack(s["invalid_port"], True)
            return
        dev = Device(name=name, mac=normalize_mac(mac), ip=ip, port=port)
        devices = load_devices()
        if 0 <= self._editing < len(devices):
            devices[self._editing] = dev
            self._editing = -1
        else:
            devices.append(dev)
        try:
            save_devices(devices)
        except PermissionError as exc:
            self._show_snack(f"{s['save_failed']}: {exc}", True)
            return
        except OSError as exc:
            self._show_snack(f"{s['save_failed']}: {exc}", True)
            return
        self._clear_form()
        self._refresh()
        self._show_snack(s["device_saved"].format(name=name))

    def _on_wake(self, e):
        """Start the WOL send task."""
        self.page.run_task(self._flash_button, self.wake_btn)
        self.page.run_task(self._do_wake)

    async def _do_wake(self, mac_address: str | None = None):
        """Send a WOL magic packet and show the result."""
        mac = mac_address or (self.mac.value.strip() if self.mac.value else "")
        if not validate_mac(mac):
            self._show_snack(s["invalid_mac"], True)
            return
        ip = self.ip.value.strip() or "255.255.255.255"
        port = _parse_port(self.port.value)
        if port is None:
            self._show_snack(s["invalid_port"], True)
            return
        self._sending = True
        self.wake_btn.disabled = True
        self.loading.visible = True
        self.page.update()

        ok, msg = await send_wol(mac, ip, port)

        self._sending = False
        self.wake_btn.disabled = False
        self.loading.visible = False
        self._show_snack(msg, not ok)

    def _wake_device(self, dev: Device):
        """Pre-fill form from a saved device and wake it immediately."""
        self.mac.value = dev.mac
        self.ip.value = dev.ip
        self.port.value = str(dev.port)
        self.page.run_task(self._flash_button, self.wake_btn)
        self.page.run_task(self._do_wake, dev.mac)

    def _edit_device(self, mac: str):
        """Load device data into the form for editing."""
        devices = load_devices()
        idx = next((i for i, d in enumerate(devices) if d.mac == mac), -1)
        if idx >= 0:
            d = devices[idx]
            self.mac.value = d.mac
            self.name.value = d.name
            self.ip.value = d.ip
            self.port.value = str(d.port)
            self._editing = idx
            self.page.update()

    def _confirm_delete_device(self, mac: str, name: str):
        """Show confirmation dialog before deleting a device."""
        dlg: ft.AlertDialog = ft.AlertDialog(
            title=ft.Text(s["delete_title"], weight=ft.FontWeight.W_700),
            content=ft.Text(s["delete_body"].format(name=name)),
            actions=[
                ft.TextButton(s["cancel"], on_click=lambda _: self._close_dlg(dlg)),
                ft.TextButton(
                    s["confirm"],
                    on_click=lambda _: self._on_delete_confirmed(dlg, mac),
                ),
            ],
        )
        self.page.show_dialog(dlg)
        self.page.update()

    def _refresh(self):
        """Rebuild the device list or show the empty state."""
        self.list_view.controls.clear()
        devices = load_devices()
        for i, d in enumerate(devices):
            self.list_view.controls.append(
                build_device_card(d, i, self._wake_device, self._edit_device,
                                  self._confirm_delete_device, self._copy_to_clipboard))
        if devices:
            self._device_list.content = self.list_view
        else:
            self._device_list.content = self.empty
        self.page.update()

    def _clear_form(self):
        """Reset all form fields and exit editing mode."""
        self.mac.value = ""
        self.mac.error_text = None
        self.ip.value = "255.255.255.255"
        self.port.value = "9"
        self.name.value = ""
        self._editing = -1
