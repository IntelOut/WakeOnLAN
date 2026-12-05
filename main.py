"""Entry point for the Wake-on-LAN Flet application.

Initialises crash handler, injects ``client_storage`` backend into
:mod:`wol_app.security` (decryption rate-limiter) and
:mod:`wol_app.ratelimit` (WOL send rate-limiter), shows the
licence-acceptance dialog on first launch, then launches
the :class:`~wol_app.ui.WolApp` controller.

Consent revocation is available from the app UI and deletes all
local data, key material, and the consent marker, then restarts
the app to the consent screen.
"""

import logging
import os
import shutil
import webbrowser

import flet as ft

from wol_app import ratelimit, security
from wol_app.crash import read as read_crash
from wol_app.crash import setup_handler as setup_crash_handler
from wol_app.paths import data_dir
from wol_app.strings import detect_locale, get_strings
from wol_app.ui import WolApp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

_CONSENT_FILE = ".consent_accepted"
_DOCS_BASE = "https://intelout.ru/legal/"


def _set_window_size(page: ft.Page) -> None:
    if page.platform not in (
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.MACOS,
        ft.PagePlatform.LINUX,
    ):
        return
    page.window.width = 420
    page.window.height = 720
    page.window.min_width = 360
    page.window.min_height = 500


def main(page: ft.Page) -> None:
    """Configure the page and launch the WolApp UI."""
    setup_crash_handler()

    page.title = "WakeOnLAN"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    _set_window_size(page)

    if hasattr(page, "client_storage"):
        security.set_storage_backend(page.client_storage)
        ratelimit.set_storage_backend(page.client_storage)

    s = get_strings()
    if not _check_accepted():
        _show_consent_flow(page)
        return
    _start_app(page, s)


def _check_accepted() -> bool:
    path = os.path.join(data_dir(), _CONSENT_FILE)
    return os.path.exists(path)


def _write_accepted() -> None:
    try:
        os.makedirs(data_dir(), exist_ok=True)
        with open(os.path.join(data_dir(), _CONSENT_FILE), "w", encoding="utf-8") as f:
            f.write("1")
    except OSError as exc:
        logger.warning("Failed to persist consent: %s", exc)


def _remove_consent_file() -> None:
    """Remove the consent acceptance marker file."""
    path = os.path.join(data_dir(), _CONSENT_FILE)
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError as exc:
        logger.warning("Failed to remove consent file: %s", exc)


def _show_consent_flow(page: ft.Page) -> None:
    s = [get_strings(detect_locale())]
    locale = [detect_locale()]

    def _on_accept(_e) -> None:
        dlg.open = False
        _write_accepted()
        page.controls.clear()
        page.update()
        _start_app(page, s[0])

    def _toggle_locale(_e) -> None:
        locale[0] = "ru" if locale[0] == "en" else "en"
        s[0] = get_strings(locale[0])
        dlg.title = ft.Text(s[0]["accept_title"], weight=ft.FontWeight.W_700)
        dlg.content = _dialog_content(s[0])
        dlg.actions = [ft.TextButton(s[0]["accept"], on_click=_on_accept)]
        locale_text.value = locale[0].upper()
        page.update()

    locale_text = ft.Text(locale[0].upper(), size=14)
    locale_btn = ft.TextButton(
        content=locale_text,
        on_click=_toggle_locale,
        style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=4, vertical=0)),
    )
    dlg = ft.AlertDialog(
        modal=True,
        title=ft.Text(s[0]["accept_title"], weight=ft.FontWeight.W_700),
        content=_dialog_content(s[0]),
        actions=[ft.TextButton(s[0]["accept"], on_click=_on_accept)],
        actions_alignment=ft.MainAxisAlignment.END,
    )
    page.add(
        ft.Container(
            ft.Column([
                ft.Row([locale_btn], alignment=ft.MainAxisAlignment.END),
                ft.Container(expand=True),
            ], expand=True, spacing=0),
            expand=True,
        )
    )
    page.show_dialog(dlg)
    dlg.open = True
    page.update()


def _dialog_content(s: dict[str, str]) -> ft.Column:
    return ft.Column([
        ft.Text(s["accept_body"], size=14),
        ft.Divider(height=8),
        ft.TextButton(
            content=ft.Text(s["accept_license"], size=13, color=ft.Colors.INDIGO),
            on_click=lambda _: _open_url(_DOCS_BASE + "LICENSE.html"),
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(vertical=2)),
        ),
        ft.TextButton(
            content=ft.Text(s["accept_privacy"], size=13, color=ft.Colors.INDIGO),
            on_click=lambda _: _open_url(_DOCS_BASE + "PRIVACY_POLICY.html"),
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(vertical=2)),
        ),
        ft.Divider(height=4),
        ft.Text(s["contact_operator"], size=11, color=ft.Colors.GREY_500),
    ], tight=True, spacing=4)


def _open_url(url: str) -> None:
    try:
        webbrowser.open(url)
    except OSError as exc:
        logger.warning("Failed to open URL %s: %s", url, exc)


def _clear_consent() -> None:
    """Delete consent marker file, all saved data, key material, and crash log."""
    try:
        _remove_consent_file()
    except OSError as exc:
        logger.warning("Failed to remove consent: %s", exc)
    try:
        from wol_app.storage import clear_data
        clear_data()
    except Exception as exc:
        logger.warning("Failed to clear device data: %s", exc)
    try:
        from wol_app.crash import clear as clear_crash
        clear_crash()
    except Exception as exc:
        logger.warning("Failed to clear crash log: %s", exc)
    try:
        from wol_app.hwid import _keystore
        ks = _keystore()
        ks.delete("hwid")
        ks.delete("hwid.backup")
    except Exception as exc:
        logger.warning("Failed to clear HWID from keystore: %s", exc)
    try:
        d = data_dir()
        keystore_dir = os.path.join(d, ".keystore")
        if os.path.exists(keystore_dir):
            shutil.rmtree(keystore_dir, ignore_errors=True)
    except Exception as exc:
        logger.warning("Failed to clean keystore dir: %s", exc)


def _start_app(page: ft.Page, s: dict[str, str]) -> None:
    page.title = "WakeOnLAN"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.theme = ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=ft.Colors.INDIGO,
            secondary=ft.Colors.TEAL,
        ),
        use_material3=True,
    )
    page.dark_theme = ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=ft.Colors.INDIGO,
            secondary=ft.Colors.TEAL,
        ),
        use_material3=True,
    )
    WolApp(page, read_crash())


if __name__ == "__main__":
    ft.run(main=main, name="WakeOnLAN", assets_dir="assets")
