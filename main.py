"""Entry point for the Wake-on-LAN Flet application."""

import flet as ft

from wol_app.ui import WolApp


def main(page: ft.Page):
    """Configure the page and launch the WolApp UI.

    Sets Material 3 theme with system dark/light mode and an indigo
    colour scheme, then hands control to `WolApp`.
    """
    page.title = "WakeOnLAN"
    page.theme_mode = ft.ThemeMode.SYSTEM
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

    WolApp(page)


if __name__ == "__main__":
    ft.run(main=main, name="WakeOnLAN")
