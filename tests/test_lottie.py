"""Tests for the Flet 1.x-compatible Lottie container."""

import flet as ft
import pytest

from wol_app.lottie import LottieContainer, register_animation


class TestLottieContainer:
    """Tests for the Flet 1.x Lottie container wrapper."""

    def test_is_flet_container(self):
        anim = LottieContainer("empty")
        assert isinstance(anim, ft.Container)
        assert isinstance(anim.content, ft.Icon)

    def test_builtin_animations_build(self):
        for name in ("empty", "sending", "error"):
            anim = LottieContainer(name)
            assert anim.width == 120
            assert anim.height == 120
            assert anim.content is not None

    def test_unknown_animation_uses_fallback(self):
        anim = LottieContainer("unknown")
        assert isinstance(anim.content, ft.Icon)

    def test_custom_size(self):
        anim = LottieContainer("empty", width=200, height=150)
        assert anim.width == 200
        assert anim.height == 150

    def test_register_animation(self):
        register_animation("custom", '{"v": "5.5.7"}')
        anim = LottieContainer("custom")
        assert isinstance(anim, ft.Container)

    @pytest.mark.asyncio
    async def test_play_unmounted_returns(self):
        anim = LottieContainer("empty")
        await anim.play()
        anim.stop()

    @pytest.mark.asyncio
    async def test_play_error_unmounted_returns(self):
        anim = LottieContainer("error")
        await anim.play()
        anim.stop()
