"""Entry point for the Wake-on-LAN Flet application.

Initialises crash handler, injects a :class:`flet.SharedPreferences` backend
into both :mod:`wol_app.security` (decryption rate-limiter) and
:mod:`wol_app.ratelimit` (WOL send rate-limiter), then launches
the :class:`~wol_app.ui.WolApp` controller.
"""

import logging

import flet as ft

from wol_app import ratelimit, security
from wol_app.crash import read as read_crash
from wol_app.crash import setup_handler as setup_crash_handler
from wol_app.preferences import SharedPreferencesBackend
from wol_app.ui import WolApp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


async def main(page: ft.Page):
    """Configure the page and launch the WolApp UI."""
    setup_crash_handler()

    backend = SharedPreferencesBackend(ft.SharedPreferences(), page)
    await backend.load()
    security.set_storage_backend(backend)
    ratelimit.set_storage_backend(backend)

    page.title = "WakeOnLAN"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    page.theme = ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=ft.Colors.INDIGO,
            secondary=ft.Colors.TEAL,
        ),
    )
    page.dark_theme = ft.Theme(
        color_scheme=ft.ColorScheme(
            primary=ft.Colors.INDIGO_ACCENT_200,
            secondary=ft.Colors.TEAL_ACCENT_200,
        ),
    )

    if page.platform == ft.PagePlatform.WINDOWS:
        page.window.width = 420
        page.window.height = 720
        page.window.min_width = 360
        page.window.min_height = 500

    WolApp(page, read_crash())


if __name__ == "__main__":
    ft.run(main=main, name="WakeOnLAN")
