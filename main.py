"""Entry point for the Wake-on-LAN Flet application.

Initialises crash handler, injects ``client_storage`` backend into
:mod:`wol_app.security` (decryption rate-limiter) and
:mod:`wol_app.ratelimit` (WOL send rate-limiter), shows the
licence-acceptance dialog on first launch, then launches
the :class:`~wol_app.ui.WolApp` controller.
"""

import logging
import os

import flet as ft

from wol_app import ratelimit, security
from wol_app.crash import read as read_crash
from wol_app.crash import setup_handler as setup_crash_handler
from wol_app.paths import data_dir
from wol_app.strings import get_strings
from wol_app.ui import WolApp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

_CONSENT_FILE = ".consent_accepted"


def main(page: ft.Page):
    """Configure the page and launch the WolApp UI."""
    setup_crash_handler()

    if hasattr(page, "client_storage"):
        security.set_storage_backend(page.client_storage)
        ratelimit.set_storage_backend(page.client_storage)

    s = get_strings()
    if not _check_accepted():
        page.title = "WakeOnLAN"
        page.theme_mode = ft.ThemeMode.DARK
        page.padding = 0
        dlg = _build_accept_dialog(page, s)
        page.show_dialog(dlg)
        dlg.open = True
        page.update()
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


def _build_accept_dialog(page: ft.Page, s: dict[str, str]) -> ft.AlertDialog:
    """Return a modal consent dialog that calls _start_app on accept."""
    import webbrowser

    _docs_base = "https://intelout.ru/legal/"

    def _open_url(url: str) -> None:
        try:
            webbrowser.open(url)
        except OSError as exc:
            logger.warning("Failed to open URL %s: %s", url, exc)

    def _on_accept(e) -> None:
        dlg.open = False
        _write_accepted()
        page.controls.clear()
        page.update()
        _start_app(page, s)

    dlg = ft.AlertDialog(
        modal=True,
        title=ft.Text(s["accept_title"], weight=ft.FontWeight.W_700),
        content=ft.Column([
            ft.Text(s["accept_body"], size=14),
            ft.Divider(height=8),
            ft.TextButton(
                content=ft.Text(s["accept_license"], size=13, color=ft.Colors.INDIGO),
                on_click=lambda _: _open_url(_docs_base + "LICENSE"),
                style=ft.ButtonStyle(padding=ft.Padding.symmetric(vertical=2)),
            ),
            ft.TextButton(
                content=ft.Text(s["accept_privacy"], size=13, color=ft.Colors.INDIGO),
                on_click=lambda _: _open_url(_docs_base + "PRIVACY_POLICY.md"),
                style=ft.ButtonStyle(padding=ft.Padding.symmetric(vertical=2)),
            ),
        ], tight=True, spacing=4),
        actions=[
            ft.TextButton(
                s["accept"],
                on_click=_on_accept,
            ),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
    )
    return dlg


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
            primary=ft.Colors.INDIGO_ACCENT_200,
            secondary=ft.Colors.TEAL_ACCENT_200,
        ),
        use_material3=True,
    )

    if page.platform == ft.PagePlatform.WINDOWS:
        page.window.width = 420
        page.window.height = 720
        page.window.min_width = 360
        page.window.min_height = 500

    WolApp(page, read_crash())


if __name__ == "__main__":
    ft.run(main=main, name="WakeOnLAN")
