"""First-launch consent flow must fail closed until explicit acceptance."""

from unittest.mock import AsyncMock, MagicMock, patch

import flet as ft

import main


def _page():
    page = MagicMock()
    page.platform = ft.PagePlatform.ANDROID
    page.controls = []
    page.window = MagicMock()
    return page


def test_consent_checkboxes_start_unchecked_and_decline_does_not_accept(patched_storage):
    page = _page()
    with patch.object(main, "_start_app") as start:
        main._show_consent_flow(page)
        dlg = page.show_dialog.call_args.args[0]
        assert dlg.scrollable is True
        assert dlg.inset_padding == ft.Padding.symmetric(horizontal=16, vertical=20)
        checks = [control for control in dlg.content.controls if isinstance(control, ft.Checkbox)]
        assert len(checks) == 2
        assert all(control.value is False for control in checks)

        page.window.close = AsyncMock()
        import asyncio
        asyncio.run(dlg.actions[0].on_click(None))

    assert not main.check_accepted()
    start.assert_not_called()


def test_accept_requires_both_checkboxes(patched_storage):
    page = _page()
    with patch.object(main, "_start_app") as start:
        main._show_consent_flow(page)
        dlg = page.show_dialog.call_args.args[0]
        checks = [control for control in dlg.content.controls if isinstance(control, ft.Checkbox)]
        checks[0].value = True
        dlg.actions[1].on_click(None)
        assert not main.check_accepted()
        start.assert_not_called()


def test_persistence_failure_keeps_app_blocked(patched_storage, monkeypatch):
    page = _page()
    monkeypatch.setattr(main, "write_accepted", MagicMock(side_effect=OSError("disk full")))
    with patch.object(main, "_start_app") as start:
        main._show_consent_flow(page)
        dlg = page.show_dialog.call_args.args[0]
        checks = [control for control in dlg.content.controls if isinstance(control, ft.Checkbox)]
        for control in checks:
            control.value = True
        dlg.actions[1].on_click(None)
    assert not main.check_accepted()
    start.assert_not_called()


def test_passphrase_not_initialized_before_acceptance(patched_storage, monkeypatch):
    page = _page()
    monkeypatch.setenv("WOL_PASSPHRASE", "test-secret")
    with patch.object(main, "set_passphrase") as configure, patch.object(main, "_start_app"):
        main.main(page)
    configure.assert_not_called()
    assert main.check_accepted() is False
    assert __import__("os").environ.get("WOL_PASSPHRASE") == "test-secret"
