"""Reusable Flet widgets for the Wake-on-LAN app."""

import flet as ft

from wol_app.models import Device
from wol_app.strings import get_strings

s = get_strings()


def build_device_card(dev: Device, index: int,
                      on_wake, on_edit, on_delete) -> ft.Card:
    """Return a Card widget for a saved device with Wake/Edit/Delete buttons."""
    subtitle = ft.Text(f"{dev.mac}  |  {dev.ip}:{dev.port}", size=12, color=ft.Colors.GREY_600)

    return ft.Card(
        content=ft.Container(
            content=ft.Row([
                ft.Container(
                    content=ft.Icon(ft.Icons.DEVICES, size=20),
                    padding=ft.Padding.only(right=4),
                ),
                ft.Column([
                    ft.Text(dev.name, size=14, weight=ft.FontWeight.W_600),
                    subtitle,
                ], expand=True, spacing=0),
                ft.Row([
                    ft.IconButton(icon=ft.Icons.POWER_SETTINGS_NEW, icon_size=20,
                                  tooltip=s["wake"], on_click=lambda _: on_wake(dev)),
                    ft.IconButton(icon=ft.Icons.EDIT, icon_size=20,
                                  tooltip="Edit", on_click=lambda _: on_edit(dev.mac)),
                    ft.IconButton(icon=ft.Icons.DELETE_OUTLINE, icon_size=20,
                                  tooltip=s["delete"], on_click=lambda _: on_delete(dev.mac, dev.name)),
                ], spacing=0),
            ], spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER),
            padding=ft.Padding.symmetric(vertical=8, horizontal=10),
        ),
        elevation=1,
        margin=ft.Margin.symmetric(vertical=2),
    )
