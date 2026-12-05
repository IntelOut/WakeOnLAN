"""Animated UI components using Flet's built-in animation capabilities.

Provides a :class:`LottieContainer` that wraps a WebView-based dotlottie-player
for real Lottie/Bodymovin animations, with a Flet-native fallback using
opacity/scale transitions when WebView is unavailable.

Usage::

    anim = LottieContainer("empty", width=200, height=200)
    page.add(anim)

Supported animations: ``empty``, ``sending``, ``error``.
"""

import asyncio
import logging
from typing import ClassVar

import flet as ft

logger = logging.getLogger(__name__)

_LOTTIE_ASSETS: dict[str, str] = {}


def register_animation(name: str, lottie_json: str) -> None:
    """Register a named Lottie JSON string so it can be loaded by name."""
    _LOTTIE_ASSETS[name] = lottie_json


_BUILTIN_LOTTIE = {
    "empty": {
        "v": "5.5.7",
        "fr": 30,
        "ip": 0,
        "op": 90,
        "layers": [
            {
                "ddd": 0,
                "ind": 1,
                "ty": 4,
                "nm": "Pulse Circle",
                "sr": 1,
                "ks": {
                    "o": {"a": 1, "k": [{"t": 0, "v": [0.3]}, {"t": 45, "v": [0.8]}, {"t": 90, "v": [0.3]}]},
                    "p": {"a": 0, "k": [100, 100, 0]},
                    "s": {"a": 1, "k": [{"t": 0, "v": [80, 80, 100]}, {"t": 45, "v": [100, 100, 100]}, {"t": 90, "v": [80, 80, 100]}]},
                    "r": {"a": 0, "k": 0},
                },
                "shapes": [
                    {
                        "ty": "el",
                        "p": {"a": 0, "k": [0, 0]},
                        "s": {"a": 0, "k": [100, 100]},
                    },
                    {
                        "ty": "fl",
                        "c": {"a": 0, "k": [0.4, 0.4, 0.9, 1]},
                        "o": {"a": 0, "k": 100},
                    },
                ],
            }
        ],
        "w": 200,
        "h": 200,
    },
    "sending": {
        "v": "5.5.7",
        "fr": 30,
        "ip": 0,
        "op": 60,
        "layers": [
            {
                "ddd": 0,
                "ind": 1,
                "ty": 4,
                "nm": "Spinner",
                "sr": 1,
                "ks": {
                    "o": {"a": 0, "k": [100]},
                    "p": {"a": 0, "k": [100, 100, 0]},
                    "s": {"a": 0, "k": [100, 100, 100]},
                    "r": {"a": 1, "k": [{"t": 0, "v": [0]}, {"t": 60, "v": [360]}]},
                },
                "shapes": [
                    {
                        "ty": "el",
                        "p": {"a": 0, "k": [0, 0]},
                        "s": {"a": 0, "k": [80, 80]},
                        "hd": 1,
                    },
                    {
                        "ty": "tm",
                        "s": {"a": 1, "k": [{"t": 0, "v": [0]}, {"t": 30, "v": [75]}, {"t": 60, "v": [0]}]},
                        "e": {"a": 0, "k": [100]},
                        "o": {"a": 0, "k": [0]},
                    },
                    {
                        "ty": "st",
                        "c": {"a": 0, "k": [0.4, 0.7, 0.4, 1]},
                        "w": {"a": 0, "k": [8]},
                        "o": {"a": 0, "k": [100]},
                        "lc": 2,
                    },
                ],
            }
        ],
        "w": 200,
        "h": 200,
    },
    "error": {
        "v": "5.5.7",
        "fr": 30,
        "ip": 0,
        "op": 40,
        "layers": [
            {
                "ddd": 0,
                "ind": 1,
                "ty": 4,
                "nm": "Shake X",
                "sr": 1,
                "ks": {
                    "o": {"a": 0, "k": [100]},
                    "p": {"a": 1, "k": [
                        {"t": 0, "v": [100, 100, 0]},
                        {"t": 5, "v": [90, 100, 0]},
                        {"t": 10, "v": [110, 100, 0]},
                        {"t": 15, "v": [95, 100, 0]},
                        {"t": 20, "v": [105, 100, 0]},
                        {"t": 25, "v": [98, 100, 0]},
                        {"t": 30, "v": [102, 100, 0]},
                        {"t": 35, "v": [100, 100, 0]},
                    ]},
                    "s": {"a": 0, "k": [100, 100, 100]},
                    "r": {"a": 0, "k": 0},
                },
                "shapes": [
                    {
                        "ty": "el",
                        "p": {"a": 0, "k": [0, 0]},
                        "s": {"a": 0, "k": [120, 120]},
                    },
                    {
                        "ty": "fl",
                        "c": {"a": 0, "k": [0.9, 0.2, 0.2, 1]},
                        "o": {"a": 0, "k": [100]},
                    },
                    {
                        "ty": "sr",
                        "p": {"a": 0, "k": [0, 0]},
                        "s": {"a": 0, "k": [80, 80]},
                        "r": {"a": 0, "k": 0},
                        "pt": 3,
                        "ir": {"a": 0, "k": [10]},
                        "is": {"a": 0, "k": [0]},
                        "os": {"a": 0, "k": [30]},
                    },
                    {
                        "ty": "fl",
                        "c": {"a": 0, "k": [0.9, 0.2, 0.2, 0]},
                        "o": {"a": 0, "k": [50]},
                    },
                ],
            }
        ],
        "w": 200,
        "h": 200,
    },
}


class LottieContainer(ft.UserControl):
    """An animated container using a WebView-based Lottie player.

    Falls back to Flet-native opacity/scale animations if WebView
    is not available (e.g., on desktop).

    Parameters
    ----------
    ***REMOVED******REMOVED******REMOVED***-
        animation_name: One of ``empty``, ``sending``, ``error``.
        width: Container width.
        height: Container height.
        autoplay: Whether to start playing immediately (default True).
        loop: Whether to loop the animation (default True).

    """

    _webview_available: ClassVar[bool | None] = None

    def __init__(
        self,
        animation_name: str,
        width: int = 120,
        height: int = 120,
        autoplay: bool = True,
        loop: bool = True,
    ):
        super().__init__()
        self._name = animation_name
        self._width = width
        self._height = height
        self._autoplay = autoplay
        self._loop = loop
        self._native_fallback = False
        self._icon_widget: ft.Icon | None = None
        self._anim_running = False

    def _detect_webview(self) -> bool:
        if LottieContainer._webview_available is not None:
            return LottieContainer._webview_available
        try:
            LottieContainer._webview_available = hasattr(ft, "WebView") or hasattr(ft, "WebViewer")
            return LottieContainer._webview_available
        except ImportError:
            LottieContainer._webview_available = False
            return False

    def build(self):
        """Build the animation widget — WebView Lottie or Flet-native fallback."""
        if self._detect_webview():
            return self._build_lottie_view()
        self._native_fallback = True
        return self._build_fallback()

    def _build_lottie_view(self):
        lottie_data = _LOTTIE_ASSETS.get(self._name) or _BUILTIN_LOTTIE.get(self._name)
        if lottie_data is None:
            logger.warning("Unknown Lottie animation: %s, using fallback", self._name)
            return self._build_fallback()
        import json
        import os
        lottie_json = json.dumps(lottie_data) if isinstance(lottie_data, dict) else lottie_data
        autoplay = "true" if self._autoplay else "false"
        loop = "true" if self._loop else "false"
        lottie_js_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "lottie.min.js")
        lottie_js = ""
        try:
            with open(lottie_js_path, encoding="utf-8") as f:
                lottie_js = f.read()
        except OSError as exc:
            logger.warning("Failed to load lottie.min.js: %s, using fallback", exc)
            return self._build_fallback()
        html = (
            "<!DOCTYPE html><html><head>"
            f"<script>{lottie_js}</script>"
            "<style>body{margin:0;overflow:hidden;background:transparent;}"
            "#anim{width:100%;height:100%}</style></head>"
            "<body><div id='anim'></div><script>"
            f"lottie.loadAnimation({{"
            f"container:document.getElementById('anim'),"
            f"renderer:'svg',loop:{loop},autoplay:{autoplay},"
            f"animationData:{lottie_json}}});"
            "</script></body></html>"
        )
        try:
            webview_cls = getattr(ft, "WebView", None) or getattr(ft, "WebViewer", None)
            if webview_cls:
                return ft.Container(
                    content=webview_cls(
                        html=html,
                        width=self._width,
                        height=self._height,
                    ),
                    width=self._width,
                    height=self._height,
                )
        except Exception as exc:
            logger.warning("WebView creation failed: %s, using fallback", exc)
        return self._build_fallback()

    def _build_fallback(self):
        icon_map = {"empty": ft.Icons.DEVICES_OTHER_OUTLINED, "sending": ft.Icons.POWER_SETTINGS_NEW, "error": ft.Icons.ERROR_OUTLINE}
        color_map = {"empty": ft.Colors.GREY_400, "sending": ft.Colors.INDIGO_ACCENT_200, "error": ft.Colors.RED_ACCENT_400}

        icon = icon_map.get(self._name, ft.Icons.HELP_OUTLINE)
        color = color_map.get(self._name, ft.Colors.GREY_400)

        self._icon_widget = ft.Icon(icon, size=self._height // 2, color=color)
        self._anim_running = False

        return ft.Container(
            content=self._icon_widget,
            width=self._width,
            height=self._height,
            alignment=ft.alignment.center,
        )

    async def play(self):
        """Start or restart the animation."""
        if self._native_fallback and self._icon_widget:
            self._anim_running = True
            if self._name == "empty":
                await self._pulse_animation()
            elif self._name == "error":
                await self._shake_animation()

    def stop(self):
        """Stop the animation."""
        self._anim_running = False

    async def _pulse_animation(self):
        while self._anim_running and self._icon_widget and self._icon_widget.page:
            for opacity in [0.4, 0.6, 0.8, 1.0, 0.8, 0.6, 0.4]:
                if not self._anim_running:
                    break
                self._icon_widget.opacity = opacity
                await self.update_async()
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
            await self.update_async()
            await asyncio.sleep(0.05)
        self._icon_widget.margin = ft.Margin(0, 0, 0, 0)
        await self.update_async()
