"""Reusable Flet widgets for the Wake-on-LAN app."""

import flet as ft

from wol_app.models import Device


def build_device_card(dev: Device, index: int,
                      on_wake, on_edit, on_delete,
                      strings: dict[str, str],
                      on_copy=None) -> ft.Card:
    """Return a Card widget for a saved device with Wake/Edit/Delete buttons.

    *on_copy* is called with ``dev.mac`` on long-press of the device info.
    """
    subtitle = ft.Text(f"{dev.mac}  |  port {dev.port}", size=12, color=ft.Colors.GREY_600)

    return ft.Card(
        content=ft.Container(
            content=ft.Row([
                ft.Container(
                    content=ft.Icon(ft.Icons.DEVICES, size=20),
                    padding=ft.Padding.only(right=4),
                ),
                ft.GestureDetector(
                    content=ft.Column([
                        ft.Text(dev.name, size=14, weight=ft.FontWeight.W_600),
                        subtitle,
                    ], expand=True, spacing=0),
                    on_long_press=lambda _: on_copy(dev.mac) if on_copy else None,
                    expand=True,
                ),
                ft.Row([
                    ft.IconButton(icon=ft.Icons.POWER_SETTINGS_NEW, icon_size=20,
                                  tooltip=strings["wake"], on_click=lambda _: on_wake(dev)),
                    ft.IconButton(icon=ft.Icons.EDIT, icon_size=20,
                                  tooltip=strings["edit"], on_click=lambda _: on_edit(dev.mac)),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_size=20,
                                  tooltip=strings["delete"], on_click=lambda _: on_delete(dev.mac, dev.name)),
                ], spacing=0),
            ], spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.Padding.symmetric(vertical=8, horizontal=10),
        ),
        elevation=1,
        margin=ft.Margin.symmetric(vertical=2),
    )
