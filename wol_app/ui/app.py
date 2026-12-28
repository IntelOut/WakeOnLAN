"""WolApp UI controller — Flet-based Material 3 interface for Wake-on-LAN.

Layout (top to bottom):
  Header:   app icon (long-press → crash log), title, subtitle, version, locale/theme toggles
  Form:     Save device (section header)
            MAC address — full width (auto-format + debounced validation)
            name — full width
            [port 100px] [Save — remaining width]
            ‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾‾
            Wake Up — full width + loading spinner
  List:     saved device cards or empty state (async-loaded via thread executor)
  Footer:   Legal links, consent revocation, operator contact

Features:
  - Async device list refresh (PBKDF2 in thread executor, non-blocking startup)
  - WOL send rate-limiting (10/60s via :mod:`wol_app.ratelimit`)
  - Haptic/vibration feedback on send (platform-aware)
  - WOL rate-limit check before every send
  - Consent revocation with data wipe and app restart

Strings are localised via :data:`self.s` (EN/RU, switchable at runtime).
"""

import asyncio
import logging
import webbrowser
from collections.abc import Callable

import flet as ft

from wol_app import VERSION
from wol_app.models import Device
from wol_app.protocol import PACKETS_PER_SEND, normalize_mac, send_wol, validate_mac
from wol_app.storage import DecryptionLockedError, DeviceLoadError, load_devices, save_devices
from wol_app.strings import detect_locale, get_strings
from wol_app.ui.widgets import build_device_card

logger = logging.getLogger(__name__)


def _parse_port(raw: str) -> int | None:
    """Parse a port string; return 9 if empty, None if invalid or out of range."""
    raw = raw.strip()
    if not raw:
        return 9
    if not raw.isascii() or not raw.isdigit():
        return None
    if len(raw.lstrip("0")) > 5:
        return None
    port = int(raw.lstrip("0") or "0")
    if not 1 <= port <= 65535:
        return None
    return port


class WolApp:
    """Root controller that owns all UI controls and event handlers."""

    def __init__(
        self,
        page: ft.Page,
        crash_log: str | None = None,
        on_restart: Callable[[], None] | None = None,
    ):
        """Bind the page, build the UI, and optionally show a crash banner.

        *on_restart* is invoked after consent revocation to return to the
        consent screen; when ``None`` the page is left cleared.
        """
        self.page = page
        self.s = get_strings()
        self._sending = False
        self._loading = False
        self._editing = -1
        self._snackbar: ft.SnackBar | None = None
        self._crash_log = crash_log
        self._mac_debounce_task: asyncio.Task | None = None
        self._on_restart = on_restart
        self._clipboard: ft.Clipboard | None = None
        self._drawer: ft.NavigationDrawer | None = None
        self._revoke_dlg: ft.AlertDialog | None = None
        self._build_ui()
        if crash_log:
            self._show_crash_badge(crash_log)
        page.run_task(self._refresh_async)

    @property
    def s(self) -> dict[str, str]:
        """Localised UI string table (EN/RU)."""
        return self._strings

    @s.setter
    def s(self, value: dict[str, str]):
        """Set the localised UI string table."""
        self._strings = value

    def _cancel_mac_debounce(self):
        """Cancel any pending MAC-format debounce task."""
        if self._mac_debounce_task:
            self._mac_debounce_task.cancel()
            self._mac_debounce_task = None

    def _show_crash_badge(self, log: str):
        """Show a snackbar hint that a crash log is available."""
        self._show_snack(self.s["crash_badge"], True)

    def _show_crash_dialog(self, log: str):
        """Display a dialog with the full crash log content."""
        dlg: ft.AlertDialog = ft.AlertDialog(
            title=ft.Text(self.s["crash_title"], weight=ft.FontWeight.W_700),
            content=ft.Container(
                ft.Column([
                    ft.Text(log, size=11, font_family="monospace", selectable=True),
                ], scroll=ft.ScrollMode.AUTO),
                height=400,
            ),
            actions=[
                ft.TextButton(self.s["clear"], on_click=lambda _: self._clear_crash_and_close(dlg)),
                ft.TextButton(self.s["reset_data"], on_click=lambda _: self._confirm_reset_data(dlg)),
                ft.TextButton(self.s["close"], on_click=lambda _: self._close_dlg(dlg)),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()

    def _clear_crash_and_close(self, dlg):
        """Clear the crash log file and close the dialog."""
        dlg.open = False
        self.page.overlay.remove(dlg)
        self._crash_log = None
        try:
            from wol_app import crash
            crash.clear()
        except ImportError:
            pass

    def _close_dlg(self, dlg):
        """Close the currently open dialog."""
        dlg.open = False
        self.page.overlay.remove(dlg)
        self.page.update()

    async def _delete_device(self, mac: str):
        """Remove a device by its MAC address and refresh the list."""
        devices = self._load_for_action()
        if devices is None:
            return
        idx = next((i for i, d in enumerate(devices) if d.mac == mac), -1)
        if idx >= 0:
            d = devices.pop(idx)
            try:
                save_devices(devices)
            except (OSError, DeviceLoadError, DecryptionLockedError):
                self._show_snack(self.s["save_failed"], True)
                return
            await self._refresh_async()
            self._show_snack(self.s["device_deleted"].format(name=d.name))

    def _on_delete_confirmed(self, dlg, mac: str):
        """Close the confirmation dialog and proceed with device deletion."""
        dlg.open = False
        self.page.overlay.remove(dlg)
        self.page.run_task(self._delete_device, mac)

    def _confirm_reset_data(self, dlg):
        """Show confirmation before clearing all saved device data."""
        dlg.open = False
        self.page.overlay.remove(dlg)
        confirm_dlg: ft.AlertDialog = ft.AlertDialog(
            title=ft.Text(self.s["reset_data_title"], weight=ft.FontWeight.W_700),
            content=ft.Text(self.s["reset_data_body"]),
            actions=[
                ft.TextButton(self.s["cancel"], on_click=lambda _: self._close_dlg(confirm_dlg)),
                ft.TextButton(
                    self.s["confirm"],
                    on_click=lambda _: self._do_reset_data(confirm_dlg),
                ),
            ],
        )
        self.page.show_dialog(confirm_dlg)
        self.page.update()

    def _do_reset_data(self, dlg):
        """Clear saved device data and refresh."""
        dlg.open = False
        self.page.overlay.remove(dlg)
        try:
            from wol_app.storage import clear_data
            clear_data()
        except PermissionError as exc:
            self._show_snack(f"{self.s['save_failed']}: {exc}", True)
            return
        self.page.run_task(self._refresh_async)
        self._show_snack(self.s["data_reset"])

    def _copy_to_clipboard(self, text: str):
        """Copy text to the system clipboard."""
        if self._clipboard is None:
            self._clipboard = ft.Clipboard()
            self.page.services.append(self._clipboard)
        self.page.run_task(self._clipboard.set, text)
        self._show_snack(self.s["copied"])

    def _haptic_feedback(self):
        """Trigger haptic/vibration feedback if the platform supports it.

        Falls back silently on platforms without vibration API.
        """
        vibrate = getattr(self.page, "vibrate", None)
        if vibrate is None:
            return
        try:
            vibrate(duration=50)
        except Exception:  # noqa: BLE001 — vibration is best-effort
            logger.debug("Haptic feedback unavailable on this platform")

    def _build_ui(self):
        """Construct all UI controls and add them to the page."""
        theme = self.page.theme
        self._button_bg = theme.color_scheme.primary if theme and theme.color_scheme else None
        parts = self.s["legal_footer"].split("|")
        self._legal_license_btn = ft.TextButton(
            content=ft.Text(parts[0].strip() if len(parts) >= 1 else "", size=11, color=ft.Colors.GREY_500),
            on_click=lambda _: self._open_legal("LICENSE.html"),
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=2, vertical=0)),
        )
        self._legal_privacy_btn = ft.TextButton(
            content=ft.Text(parts[1].strip() if len(parts) >= 2 else "", size=11, color=ft.Colors.GREY_500),
            on_click=lambda _: self._open_legal("PRIVACY_POLICY.html"),
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=2, vertical=0)),
        )
        self._legal_footer_container = ft.Container(
            content=ft.Column([
                ft.Row([
                    self._legal_license_btn,
                    ft.Text("|", size=11, color=ft.Colors.GREY_500),
                    self._legal_privacy_btn,
                ], alignment=ft.MainAxisAlignment.CENTER, spacing=2),
            ], spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.Padding.symmetric(vertical=4),
        )
        self.mac = ft.TextField(
            label=self.s["mac"], hint_text=self.s["mac_hint"],
            prefix_icon=ft.Icons.WIFI, border_radius=12, expand=True,
            on_change=self._on_mac_change,
        )
        self.port = ft.TextField(
            label=self.s["port"], hint_text=self.s["port_hint"],
            prefix_icon=ft.Icons.SETTINGS_ETHERNET, border_radius=12,
            value="9", width=100,
        )
        self.name = ft.TextField(
            label=self.s["name"], hint_text=self.s["name_hint"],
            prefix_icon=ft.Icons.LABEL_OUTLINE, border_radius=12, expand=True,
        )
        _save_btn_text = ft.Text(self.s["save"], size=16)
        self._save_btn_text = _save_btn_text
        self.save_btn = ft.FilledButton(
            content=ft.Row([
                ft.Icon(ft.Icons.SAVE, size=20),
                _save_btn_text,
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
            expand=True, on_click=self._on_save,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=12),
                padding=ft.Padding.symmetric(vertical=14),
            ),
        )
        _wake_btn_text = ft.Text(self.s["wake"], size=16)
        self._wake_btn_text = _wake_btn_text
        self.wake_btn = ft.FilledButton(
            content=ft.Row([
                ft.Icon(ft.Icons.POWER_SETTINGS_NEW, size=20),
                _wake_btn_text,
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=6),
            expand=True, on_click=self._on_wake,
            style=ft.ButtonStyle(
                shape=ft.RoundedRectangleBorder(radius=12),
                padding=ft.Padding.symmetric(vertical=14),
            ),
        )
        self.loading = ft.ProgressRing(width=20, height=20, visible=False)
        self._list_loading = ft.ProgressRing(width=24, height=24, visible=False)
        self._device_list = ft.Container(expand=True)

        self.list_view = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, expand=True)
        self._empty_text = ft.Text(self.s["no_devices"], size=16, color=ft.Colors.GREY_500,
                                    text_align=ft.TextAlign.CENTER)
        self.empty = ft.Container(
            content=ft.Column(
                [ft.Icon(ft.Icons.DEVICES_OTHER_OUTLINED, size=64, color=ft.Colors.GREY_400),
                 self._empty_text],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                alignment=ft.MainAxisAlignment.CENTER,
                expand=True,
            ),
            alignment=ft.alignment.Alignment.CENTER,
            expand=True,
        )
        self._device_list.content = self.empty

        locale_code = self._detect_current_locale()
        self._locale_btn = ft.TextButton(
            content=ft.Text(locale_code.upper(), size=14),
            on_click=self._on_locale_toggle,
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=4, vertical=0)),
        )
        self._theme_icon_btn = ft.IconButton(
            icon=ft.Icons.LIGHT_MODE,
            tooltip=self.s["toggle_theme"],
            on_click=self._on_theme_toggle,
            icon_size=20,
        )
        self._menu_btn = ft.IconButton(
            icon=ft.Icons.MENU,
            tooltip="Menu",
            on_click=self._open_drawer,
            icon_size=20,
        )
        self._build_drawer()
        self._logo_image = ft.Image(src="project.png", width=64, height=64)

        _title_text = ft.Text(
            self.s["app_title"], size=20, weight=ft.FontWeight.W_700,
            max_lines=1, overflow=ft.TextOverflow.ELLIPSIS,
        )
        _subtitle_text = ft.Text(self.s["app_subtitle"], size=12,
                                  color=ft.Colors.GREY_500)
        _version_text = ft.Text(f"v{VERSION} (c) IntelOut", size=10, color=ft.Colors.GREY_400)
        self._title_text = _title_text
        self._subtitle_text = _subtitle_text
        self._version_text = _version_text
        _save_device_header = ft.Text(self.s["save_device"], size=16, weight=ft.FontWeight.W_600)
        self._save_device_header = _save_device_header

        self.page.add(
            ft.SafeArea(
                ft.Column([
                    ft.Container(
                        ft.Column([
                            ft.Row([
                                ft.GestureDetector(
                                    content=self._logo_image,
                                    on_long_press=lambda _: self._show_crash_dialog(self._crash_log)
                                    if self._crash_log else None,
                                ),
                                ft.Column([
                                    _title_text,
                                    _subtitle_text,
                                    _version_text,
                                ], spacing=0, expand=True),
                                ft.Row([self._locale_btn, self._theme_icon_btn, self._menu_btn], spacing=0),
                            ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            ft.Divider(height=12),
                            _save_device_header,
                            ft.Row([self.mac],
                                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            ft.Row([self.name],
                                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            ft.Row([self.port, self.save_btn],
                                   vertical_alignment=ft.CrossAxisAlignment.CENTER),
                            ft.Divider(height=8),
                            self.wake_btn,
                            ft.Row([self.loading],
                                   alignment=ft.MainAxisAlignment.CENTER),
                        ], spacing=8),
                        padding=ft.Padding.all(16),
                    ),
                    ft.Container(
                        content=ft.Stack([
                            self._device_list,
                            ft.Container(
                                content=ft.Column(
                                    [self._list_loading],
                                    alignment=ft.MainAxisAlignment.CENTER,
                                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                                alignment=ft.alignment.Alignment.CENTER,
                                expand=True,
                                visible=False,
                            ),
                        ]),
                        expand=True,
                        padding=ft.Padding(left=16, right=16, bottom=16),
                    ),
                    self._legal_footer_container,
                ], expand=True, spacing=0),
                expand=True,
            ),
        )

    def _detect_current_locale(self) -> str:
        """Return the currently detected UI locale."""
        return detect_locale()

    def _on_locale_toggle(self, e):
        """Toggle the UI language between English and Russian."""
        label = self._locale_btn.content
        assert isinstance(label, ft.Text)
        current = label.value if label else "EN"
        locale = "ru" if current == "EN" else "en"
        self.s = get_strings(locale)
        label.value = locale.upper()
        self._rebuild_ui_labels()
        self._build_drawer()
        self.page.run_task(self._refresh_async)
        self.page.update()

    def _on_theme_toggle(self, e):
        """Switch between the light and dark theme."""
        if self.page.theme_mode in (ft.ThemeMode.DARK, None):
            self.page.theme_mode = ft.ThemeMode.LIGHT
            self._theme_icon_btn.icon = ft.Icons.DARK_MODE
            self._logo_image.src = "project_light.png"
        else:
            self.page.theme_mode = ft.ThemeMode.DARK
            self._theme_icon_btn.icon = ft.Icons.LIGHT_MODE
            self._logo_image.src = "project.png"
        self.page.update()

    def _rebuild_ui_labels(self):
        """Apply the current string table to all UI labels."""
        self.mac.label = self.s["mac"]
        self.mac.hint_text = self.s["mac_hint"]
        self.port.label = self.s["port"]
        self.port.hint_text = self.s["port_hint"]
        self.name.label = self.s["name"]
        self.name.hint_text = self.s["name_hint"]
        self._save_btn_text.value = self.s["save"]
        self._wake_btn_text.value = self.s["wake"]
        self._title_text.value = self.s["app_title"]
        self._subtitle_text.value = self.s["app_subtitle"]
        self._save_device_header.value = self.s["save_device"]
        self._empty_text.value = self.s["no_devices"]
        self._theme_icon_btn.tooltip = self.s["toggle_theme"]
        parts = self.s["legal_footer"].split("|")
        if len(parts) >= 2:
            license_content = self._legal_license_btn.content
            privacy_content = self._legal_privacy_btn.content
            if isinstance(license_content, ft.Text):
                license_content.value = parts[0].strip()
            if isinstance(privacy_content, ft.Text):
                privacy_content.value = parts[1].strip()

    async def _debounced_mac_format(self):
        """Debounced MAC validation: wait 100ms then update error state."""
        await asyncio.sleep(0.1)
        current = self.mac.value or ""
        self.mac.error_text = None if not current.strip() or validate_mac(current) else self.s["invalid_mac"]  # type: ignore[attr-defined]
        self.page.update()

    def _on_mac_change(self, e):
        """Auto-format MAC input to XX:XX:XX:XX:XX:XX on 12 hex chars."""
        self._cancel_mac_debounce()
        raw = self.mac.value or ""
        cleaned = raw.replace("-", "").replace(":", "")
        if len(raw) == 12 and validate_mac(raw):
            formatted = ":".join(cleaned[i:i+2].upper() for i in range(0, 12, 2))
            if formatted != raw:
                self.mac.value = formatted
                self.mac.error_text = None if validate_mac(formatted) else self.s["invalid_mac"]  # type: ignore[attr-defined]
                self.page.update()
                return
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
            bgcolor=ft.Colors.ERROR if error else None,
            duration=4000,
            open=True,
            behavior=ft.SnackBarBehavior.FLOATING,
        )
        self.page.overlay.append(self._snackbar)
        self.page.update()

    def _open_legal(self, path: str) -> None:
        """Open the legal document *path* in the system browser."""
        try:
            webbrowser.open(f"https://intelout.ru/legal/{path}")
        except OSError as exc:
            logger.warning("Failed to open legal doc: %s", exc)

    def _open_url(self, url: str) -> None:
        """Open *url* in the system browser, logging failures."""
        try:
            webbrowser.open(url)
        except OSError as exc:
            logger.warning("Failed to open URL: %s", exc)

    def _build_drawer(self) -> None:
        """Build the NavigationDrawer with legal links, contact, and consent revocation."""
        self._drawer = ft.NavigationDrawer(
            on_dismiss=lambda _: None,
            controls=[
                ft.Container(
                    content=ft.Column([
                        ft.Container(height=16),
                        ft.Image(src="project.png", width=56, height=56),
                        ft.Text(self.s["app_title"], size=22, weight=ft.FontWeight.W_700),
                        ft.Text(self.s["contact_operator"], size=11, color=ft.Colors.GREY_500),
                        ft.Divider(height=16),
                        ft.ListTile(
                            leading=ft.Icon(ft.Icons.DESCRIPTION_OUTLINED),
                            title=ft.Text(self.s["accept_license"], size=15),
                            on_click=lambda _: self._open_legal_drawer("LICENSE.html"),
                        ),
                        ft.ListTile(
                            leading=ft.Icon(ft.Icons.PRIVACY_TIP_OUTLINED),
                            title=ft.Text(self.s["accept_privacy"], size=15),
                            on_click=lambda _: self._open_legal_drawer("PRIVACY_POLICY.html"),
                        ),
                        ft.Divider(height=12),
                        ft.Container(
                            content=ft.Column([
                                ft.Text(self.s["revoke_consent_title"], size=14, weight=ft.FontWeight.W_600),
                                ft.Text(self.s["revoke_consent_body"], size=11, color=ft.Colors.GREY_500),
                                ft.Container(height=8),
                                ft.FilledButton(
                                    content=ft.Row([
                                        ft.Icon(ft.Icons.DELETE_FOREVER, size=18, color=ft.Colors.WHITE),
                                        ft.Text(self.s["revoke_consent"], color=ft.Colors.WHITE, size=13),
                                    ], alignment=ft.MainAxisAlignment.CENTER),
                                    on_click=lambda _: self._revoke_from_drawer(),
                                    style=ft.ButtonStyle(
                                        bgcolor=ft.Colors.RED_ACCENT_700,
                                        shape=ft.RoundedRectangleBorder(radius=8),
                                        padding=ft.Padding.symmetric(vertical=10),
                                    ),
                                ),
                            ]),
                            padding=ft.Padding.symmetric(horizontal=16),
                        ),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER),
                    padding=ft.Padding.symmetric(horizontal=8),
                ),
            ],
        )
        self.page.drawer = self._drawer

    def _open_drawer(self, _e) -> None:
        """Open the navigation drawer."""
        self.page.run_task(self.page.show_drawer)

    def _open_legal_drawer(self, path: str) -> None:
        """Close the drawer, then open the legal document *path*."""
        self.page.run_task(self._close_drawer_then_open, path)

    def _revoke_from_drawer(self) -> None:
        """Close the drawer, then show the revocation confirmation."""
        self.page.run_task(self._close_drawer_then_revoke)

    async def _close_drawer_then_open(self, path: str) -> None:
        """Close the drawer and open the legal document *path*."""
        await self.page.close_drawer()
        self._open_legal(path)

    async def _close_drawer_then_revoke(self) -> None:
        """Close the drawer and show the revocation confirmation."""
        await self.page.close_drawer()
        self._confirm_revoke_consent()

    def _confirm_revoke_consent(self) -> None:
        """Show confirmation before revoking consent and deleting all data."""
        self._revoke_dlg = ft.AlertDialog(
            modal=True,
            title=ft.Text(self.s["revoke_consent_title"], weight=ft.FontWeight.W_700),
            content=ft.Text(self.s["revoke_consent_body"]),
            actions=[
                ft.TextButton(self.s["cancel"], on_click=lambda _: self._do_cancel_revoke()),
                ft.TextButton(
                    self.s["confirm"],
                    on_click=lambda _: self._do_revoke_consent(),
                ),
            ],
        )
        self.page.show_dialog(self._revoke_dlg)

    def _do_cancel_revoke(self) -> None:
        """Close the revocation dialog without changing anything."""
        if self._revoke_dlg is not None:
            self._revoke_dlg.open = False
        self.page.update()

    def _do_revoke_consent(self) -> None:
        """Start the asynchronous consent revocation."""
        self.page.run_task(self._do_revoke_async)

    async def _do_revoke_async(self) -> None:
        """Revoke consent, delete local data, and return to the consent screen."""
        dlg = self._revoke_dlg
        if dlg is not None:
            dlg.open = False
        self.page.update()
        await asyncio.sleep(0.05)
        if dlg is not None and dlg in self.page.overlay:
            self.page.overlay.remove(dlg)
        self.page.pop_dialog()
        self.page.update()
        await asyncio.sleep(0.15)
        try:
            self._close_snackbar()
            from wol_app.consent import revoke_and_clean_data
            revoke_and_clean_data()
        except Exception as exc:
            logger.exception("Consent revocation failed: %s", exc)
            self._show_snack(self.s["consent_cleanup_failed"], True)
            # The consent marker may already be removed; never keep the app usable.
            self.page.run_task(self._restart_to_consent)
            return
        self._show_snack(self.s["consent_revoked"])
        self.page.run_task(self._restart_to_consent)

    async def _restart_to_consent(self) -> None:
        """Return to the consent screen after a short delay.

        Delegates to the *on_restart* callback supplied by the entry point,
        avoiding a circular import of :mod:`main`.
        """
        await asyncio.sleep(1.5)
        self.page.controls.clear()
        if self._on_restart is not None:
            self._on_restart()
        self.page.update()

    async def _flash_button(self, btn: ft.FilledButton):
        """Briefly change button overlay to indicate press feedback."""
        assert btn.style is not None
        original = btn.style.overlay_color
        btn.style.overlay_color = "#40FFFFFF"
        self.page.update()
        await asyncio.sleep(0.15)
        btn.style.overlay_color = original
        self.page.update()

    def _check_wol_rate_limit(self) -> bool:
        """Check WOL rate-limit and show snackbar if blocked.  Returns True if allowed."""
        from wol_app.paths import data_dir
        from wol_app.ratelimit import check_send_allowed

        allowed, remaining_or_wait = check_send_allowed(data_dir(), PACKETS_PER_SEND)
        if not allowed:
            self._show_snack(self.s["wol_rate_limited"].format(wait=remaining_or_wait), True)
            return False
        return True

    def _load_for_action(self) -> list[Device] | None:
        try:
            return load_devices(raise_on_lockout=True)
        except DecryptionLockedError:
            self._show_snack(self.s["decryption_locked"], True)
        except DeviceLoadError:
            self._show_snack(self.s["load_failed"], True)
        return None

    def _on_save(self, e):
        """Validate inputs and save the device, updating if editing."""
        self.page.run_task(self._flash_button, self.save_btn)
        mac = self.mac.value.strip() if self.mac.value else ""
        name = self.name.value.strip() if self.name.value else ""
        if not validate_mac(mac):
            self._show_snack(self.s["invalid_mac"], True)
            return
        if not name:
            self._show_snack(self.s["enter_name"], True)
            return
        port = _parse_port(self.port.value)
        if port is None:
            self._show_snack(self.s["invalid_port"], True)
            return
        dev = Device(name=name, mac=normalize_mac(mac), port=port)
        devices = self._load_for_action()
        if devices is None:
            return
        if 0 <= self._editing < len(devices):
            devices[self._editing] = dev
            self._editing = -1
        else:
            devices.append(dev)
        try:
            save_devices(devices)
        except (DeviceLoadError, DecryptionLockedError):
            self._show_snack(self.s["load_failed"], True)
            return
        except OSError as exc:
            self._show_snack(f"{self.s['save_failed']}: {exc}", True)
            return
        self._clear_form()
        self.page.run_task(self._refresh_async)
        self._show_snack(self.s["device_saved"].format(name=name))

    def _on_wake(self, e):
        """Start the WOL send task."""
        if not self._check_wol_rate_limit():
            return
        self.page.run_task(self._flash_button, self.wake_btn)
        self._haptic_feedback()
        self.page.run_task(self._do_wake, self.mac.value or "", self.port.value or "")

    async def _do_wake(self, mac_address: str | None = None, raw_port: str | None = None):
        """Send a WOL magic packet and show the result."""
        if self._sending:
            return
        mac = mac_address if mac_address is not None else (self.mac.value or "").strip()
        if not validate_mac(mac):
            self._show_snack(self.s["invalid_mac"], True)
            return
        port = _parse_port(raw_port if raw_port is not None else self.port.value)
        if port is None:
            self._show_snack(self.s["invalid_port"], True)
            return
        from wol_app.paths import data_dir
        from wol_app.ratelimit import reserve_packets

        allowed, wait = reserve_packets(data_dir(), PACKETS_PER_SEND)
        if not allowed:
            self._show_snack(self.s["wol_rate_limited"].format(wait=wait), True)
            return
        self._sending = True
        self.wake_btn.disabled = True
        self.loading.visible = True
        try:
            self.page.update()
            ok, msg = await send_wol(mac, "255.255.255.255", port)
        finally:
            self._sending = False
            self.wake_btn.disabled = False
            self.loading.visible = False
            self.page.update()
        self._show_snack(msg, not ok)

    def _wake_device(self, dev: Device):
        """Pre-fill form from a saved device and wake it immediately."""
        if not self._check_wol_rate_limit():
            return
        self.mac.value = dev.mac
        self.port.value = str(dev.port)
        self.page.run_task(self._flash_button, self.wake_btn)
        self._haptic_feedback()
        self.page.run_task(self._do_wake, dev.mac, str(dev.port))

    def _edit_device(self, mac: str):
        """Load device data into the form for editing."""
        devices = self._load_for_action()
        if devices is None:
            return
        idx = next((i for i, d in enumerate(devices) if d.mac == mac), -1)
        if idx >= 0:
            d = devices[idx]
            self.mac.value = d.mac
            self.name.value = d.name
            self.port.value = str(d.port)
            self._editing = idx
            self.page.update()

    def _confirm_delete_device(self, mac: str, name: str):
        """Show confirmation dialog before deleting a device."""
        dlg: ft.AlertDialog = ft.AlertDialog(
            title=ft.Text(self.s["delete_title"], weight=ft.FontWeight.W_700),
            content=ft.Text(self.s["delete_body"].format(name=name)),
            actions=[
                ft.TextButton(self.s["cancel"], on_click=lambda _: self._close_dlg(dlg)),
                ft.TextButton(
                    self.s["confirm"],
                    on_click=lambda _: self._on_delete_confirmed(dlg, mac),
                ),
            ],
        )
        self.page.overlay.append(dlg)
        dlg.open = True
        self.page.update()

    async def _refresh_async(self):
        """Rebuild the device list asynchronously, showing loading indicator.

        Runs ``load_devices()`` in a thread executor to avoid blocking
        the UI thread during PBKDF2 key derivation.
        """
        self._loading = True
        self._list_loading.visible = True
        self.page.update()

        loop = asyncio.get_running_loop()
        try:
            devices = await loop.run_in_executor(
                None, lambda: load_devices(raise_on_lockout=True)
            )
        except DecryptionLockedError:
            devices = []
            self._show_snack(self.s["decryption_locked"], True)
        except DeviceLoadError:
            devices = []
            self._show_snack(self.s["load_failed"], True)

        self.list_view.controls.clear()
        for i, d in enumerate(devices):
            self.list_view.controls.append(
                build_device_card(d, i, self._wake_device, self._edit_device,
                                  self._confirm_delete_device, self.s,
                                  self._copy_to_clipboard))
        if devices:
            self._device_list.content = self.list_view
        else:
            self._device_list.content = self.empty
        self._loading = False
        self._list_loading.visible = False
        self.page.update()

    def _clear_form(self):
        """Reset all form fields and exit editing mode."""
        self.mac.value = ""
        self.mac.error_text = None  # type: ignore[attr-defined]
        self.port.value = "9"
        self.name.value = ""
        self._editing = -1
