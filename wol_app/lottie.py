"""Animated placeholder components for the Wake-on-LAN UI.

Provides Flet-native animated placeholders (pulse / shake) used for the
empty, sending, and error states.

.. note::
    Real Lottie/Bodymovin playback via a WebView player is **not** available
    in the current Flet build (``ft.WebView`` does not exist in Flet 1.x),
    so these Flet-native fallbacks are always used.
"""

import asyncio
import logging

import flet as ft

logger = logging.getLogger(__name__)

_ICONS = {
    "empty": ft.Icons.DEVICES_OTHER_OUTLINED,
    "sending": ft.Icons.POWER_SETTINGS_NEW,
    "error": ft.Icons.ERROR_OUTLINE,
}
_COLORS = {
    "empty": ft.Colors.GREY_400,
    "sending": ft.Colors.INDIGO,
    "error": ft.Colors.ERROR,
}


def build_animation(name: str, width: int = 120, height: int = 120) -> ft.Container:
    """Return a Flet-native placeholder for the animation *name*.

    Args:
        name: One of ``empty``, ``sending``, ``error``.
        width: Container width.
        height: Container height.

    """
    icon = _ICONS.get(name, ft.Icons.HELP_OUTLINE)
    color = _COLORS.get(name, ft.Colors.GREY_400)
    return ft.Container(
        content=ft.Icon(icon, size=height // 2, color=color),
        width=width,
        height=height,
        alignment=ft.alignment.Alignment.CENTER,
    )


async def animate(container: ft.Container, name: str, cycles: int = 3) -> None:
    """Animate *container* in place (best-effort, non-blocking).

    ``empty`` pulses opacity, ``error`` shakes horizontally.  ``sending``
    is a no-op (a ProgressRing is used elsewhere in the UI).
    """
    if name == "empty":
        await _pulse(container, cycles)
    elif name == "error":
        await _shake(container)


async def _pulse(container: ft.Container, cycles: int) -> None:
    """Pulse the container icon's opacity for *cycles* rounds."""
    icon = container.content
    for _ in range(cycles):
        for opacity in (0.4, 0.6, 0.8, 1.0, 0.8, 0.6, 0.4):
            if icon is not None:
                icon.opacity = opacity
            container.update()
            await asyncio.sleep(0.15)


async def _shake(container: ft.Container) -> None:
    """Shake the container icon horizontally once."""
    for dx in (-8, 8, -6, 6, -3, 3, 0):
        icon = container.content
        if isinstance(icon, ft.Icon):
            icon.margin = ft.Margin(dx, 0, -dx, 0)
        container.update()
        await asyncio.sleep(0.05)
    icon = container.content
    if isinstance(icon, ft.Icon):
        icon.margin = ft.Margin(0, 0, 0, 0)
    container.update()
