"""Native animated UI components.

The :class:`LottieContainer` keeps the original public API but renders only
Flet-native opacity/scale effects.  It never loads remote scripts or a WebView,
so the app makes no third-party network requests for animations.
"""

import asyncio
import logging

import flet as ft

logger = logging.getLogger(__name__)

_ANIMATIONS: dict[str, str] = {}


def register_animation(name: str, lottie_json: str) -> None:
    """Register a named animation for API compatibility.

    The native fallback does not render Lottie JSON; the argument is accepted
    so existing callers keep working.
    """
    _ANIMATIONS[name] = lottie_json


class LottieContainer(ft.Container):
    """An animated container with Flet-native effects.

    Supported animation names are ``empty``, ``sending`` and ``error``.
    Unknown names fall back to a help icon.

    Parameters
    ----------
        animation_name: Animation identifier.
        width: Container width.
        height: Container height.
        autoplay: Whether to start playing immediately (default True).
        loop: Whether to loop the animation (default True).

    """

    def __init__(
        self,
        animation_name: str,
        width: int = 120,
        height: int = 120,
        autoplay: bool = True,
        loop: bool = True,
    ):
        self._name = animation_name
        self._width = width
        self._height = height
        self._autoplay = autoplay
        self._loop = loop
        self._native_fallback = True
        self._icon_widget: ft.Icon | None = None
        self._anim_running = False
        super().__init__(width=width, height=height, alignment=ft.Alignment.CENTER)
        self.content = self._build_content()

    def _build_content(self):
        """Build the Flet-native animation widget."""
        return self._build_fallback()

    def _build_fallback(self):
        icon_map = {
            "empty": ft.Icons.DEVICES_OTHER_OUTLINED,
            "sending": ft.Icons.POWER_SETTINGS_NEW,
            "error": ft.Icons.ERROR_OUTLINE,
        }
        color_map = {
            "empty": ft.Colors.GREY_400,
            "sending": ft.Colors.INDIGO_ACCENT_200,
            "error": ft.Colors.RED_ACCENT_400,
        }

        icon = icon_map.get(self._name, ft.Icons.HELP_OUTLINE)
        color = color_map.get(self._name, ft.Colors.GREY_400)

        self._icon_widget = ft.Icon(icon, size=self._height // 2, color=color)
        self._anim_running = False
        return self._icon_widget

    def _is_mounted(self) -> bool:
        if self._icon_widget is None:
            return False
        try:
            return self._icon_widget.page is not None
        except RuntimeError:
            return False

    def _refresh(self) -> None:
        if self._icon_widget is None:
            return
        try:
            self._icon_widget.update()
        except RuntimeError:
            pass

    async def play(self):
        """Start or restart the animation in a background task."""
        if self._native_fallback and self._icon_widget:
            self._anim_running = True
            if self._name == "empty":
                asyncio.create_task(self._pulse_animation())
            elif self._name == "error":
                asyncio.create_task(self._shake_animation())

    def stop(self):
        """Stop the animation."""
        self._anim_running = False

    async def _pulse_animation(self):
        while self._anim_running and self._is_mounted():
            for opacity in [0.4, 0.6, 0.8, 1.0, 0.8, 0.6, 0.4]:
                if not self._anim_running:
                    break
                self._icon_widget.opacity = opacity
                self._refresh()
                await asyncio.sleep(0.15)
            if not self._anim_running:
                break

    async def _shake_animation(self):
        if not self._icon_widget:
            return
        offsets = [-8, 8, -6, 6, -3, 3, 0]
        for dx in offsets:
            if not self._anim_running:
                break
            self._icon_widget.margin = ft.Margin(dx, 0, -dx, 0)
            self._refresh()
            await asyncio.sleep(0.05)
        self._icon_widget.margin = ft.Margin(0, 0, 0, 0)
        self._refresh()
