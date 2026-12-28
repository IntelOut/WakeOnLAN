"""Entry point for the Wake-on-LAN Flet application.

Initialises crash handler, injects ``client_storage`` backend into
:mod:`wol_app.security` (decryption rate-limiter) and
:mod:`wol_app.ratelimit` (WOL send rate-limiter), shows the
licence-acceptance dialog on first launch, then launches
the :class:`~wol_app.ui.WolApp` controller.

Consent revocation is available from the app UI and deletes all
local data, key material, and the consent marker, then restarts
the app to the consent screen.

Optional passphrase support
---------------------------
Set the environment variable ``WOL_PASSPHRASE`` to encrypt salt/HWID
material with an additional AES-256-GCM layer derived from the passphrase.
This works on any platform, including desktop, and protects key material
at rest on the filesystem.
"""

import logging
import os
import webbrowser

import flet as ft

from wol_app import ratelimit, security
from wol_app.consent import check_accepted, write_accepted
from wol_app.crash import read as read_crash
from wol_app.crash import setup_handler as setup_crash_handler
from wol_app.keystore import set_passphrase
from wol_app.paths import data_dir
from wol_app.strings import detect_locale, get_strings
from wol_app.ui import WolApp

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

_DOCS_BASE = "https://intelout.ru/legal/"


def _set_window_size(page: ft.Page) -> None:
    """Size and constrain the window on desktop platforms."""
    if page.platform not in (
        ft.PagePlatform.WINDOWS,
        ft.PagePlatform.MACOS,
        ft.PagePlatform.LINUX,
    ):
        return
    page.window.width = 420
    page.window.height = 720
    page.window.min_width = 360
    page.window.min_height = 500


def main(page: ft.Page) -> None:
    """Configure the page and launch the WolApp UI."""
    setup_crash_handler()

    page.title = "WakeOnLAN"
    page.theme_mode = ft.ThemeMode.DARK
    page.padding = 0
    _set_window_size(page)

    if hasattr(page, "client_storage"):
        security.set_storage_backend(page.client_storage)
        ratelimit.set_storage_backend(page.client_storage)

    s = get_strings(page=page)
    if not check_accepted():
        _show_consent_flow(page)
        return
    _configure_passphrase()
    _start_app(page, s)


def _configure_passphrase() -> None:
    """Initialize optional key protection only after consent is accepted."""
    passphrase = os.environ.pop("WOL_PASSPHRASE", None)
    if passphrase:
        set_passphrase(passphrase, data_dir())


def _show_consent_flow(page: ft.Page) -> None:
    """Show the first-launch consent dialog and wait for acceptance."""
    s = [get_strings(detect_locale(page))]
    locale = [detect_locale()]

    terms_accepted = ft.Checkbox(label=s[0]["accept_terms"], value=False)
    data_accepted = ft.Checkbox(label=s[0]["accept_data"], value=False)
    consent_error = ft.Text("", color=ft.Colors.RED_400, size=12)

    def _on_accept(_e) -> None:
        """Persist explicit consent and start only when both choices are checked."""
        if not terms_accepted.value or not data_accepted.value:
            consent_error.value = s[0]["accept_error"]
            page.update()
            return
        try:
            write_accepted()
        except OSError:
            consent_error.value = s[0]["accept_error"]
            page.update()
            return
        dlg.open = False
        page.controls.clear()
        page.update()
        _configure_passphrase()
        _start_app(page, s[0])

    async def _on_decline(_e) -> None:
        """Close the app without persisting consent or starting the UI."""
        dlg.open = False
        page.update()
        await page.window.close()

    async def _on_dismiss(_e) -> None:
        """Treat back/outside dismissal as refusal, never as acceptance."""
        if not check_accepted():
            await _on_decline(_e)

    def _toggle_locale(_e) -> None:
        """Switch the consent dialog between English and Russian."""
        locale[0] = "ru" if locale[0] == "en" else "en"
        s[0] = get_strings(locale[0])
        dlg.title = ft.Text(s[0]["accept_title"], weight=ft.FontWeight.W_700)
        dlg.actions = [
            ft.TextButton(s[0]["decline"], on_click=_on_decline),
            ft.TextButton(s[0]["accept"], on_click=_on_accept),
        ]
        dlg.content = _dialog_content(s[0], terms_accepted, data_accepted, consent_error)
        locale_text.value = locale[0].upper()
        page.update()

    locale_text = ft.Text(locale[0].upper(), size=14)
    locale_btn = ft.TextButton(
        content=locale_text,
        on_click=_toggle_locale,
        style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=4, vertical=0)),
    )
    dlg = ft.AlertDialog(
        modal=True,
        title=ft.Text(s[0]["accept_title"], weight=ft.FontWeight.W_700),
        content=_dialog_content(s[0], terms_accepted, data_accepted, consent_error),
        actions=[
            ft.TextButton(s[0]["decline"], on_click=_on_decline),
            ft.TextButton(s[0]["accept"], on_click=_on_accept),
        ],
        actions_alignment=ft.MainAxisAlignment.END,
        scrollable=True,
        inset_padding=ft.Padding.symmetric(horizontal=16, vertical=20),
        on_dismiss=_on_dismiss,
    )
    page.add(
        ft.Container(
            ft.Column([
                ft.Row([locale_btn], alignment=ft.MainAxisAlignment.END),
                ft.Container(expand=True),
            ], expand=True, spacing=0),
            expand=True,
        )
    )
    page.show_dialog(dlg)
    page.update()


def _dialog_content(
    s: dict[str, str], terms_accepted: ft.Checkbox, data_accepted: ft.Checkbox,
    consent_error: ft.Text,
) -> ft.Column:
    """Return the consent dialog body with separate, unchecked confirmations."""
    return ft.Column([
        ft.Text(s["accept_body"], size=14),
        ft.Divider(height=8),
        ft.TextButton(
            content=ft.Text(s["accept_license"], size=13, color=ft.Colors.INDIGO),
            on_click=lambda _: _open_url(_DOCS_BASE + "LICENSE.html"),
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(vertical=2)),
        ),
        ft.TextButton(
            content=ft.Text(s["accept_user_agreement"], size=13, color=ft.Colors.INDIGO),
            on_click=lambda _: _open_url(_DOCS_BASE + "USER_AGREEMENT.html"),
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(vertical=2)),
        ),
        ft.TextButton(
            content=ft.Text(s["accept_privacy"], size=13, color=ft.Colors.INDIGO),
            on_click=lambda _: _open_url(_DOCS_BASE + "PRIVACY_POLICY.html"),
            style=ft.ButtonStyle(padding=ft.Padding.symmetric(vertical=2)),
        ),
        terms_accepted,
        data_accepted,
        consent_error,
        ft.Divider(height=4),
        ft.Text(s["contact_operator"], size=11, color=ft.Colors.GREY_500),
    ], tight=True, spacing=4)


def _open_url(url: str) -> None:
    """Open *url* in the system browser, logging failures."""
    try:
        webbrowser.open(url)
    except OSError as exc:
        logger.warning("Failed to open URL %s: %s", url, exc)


def _start_app(page: ft.Page, s: dict[str, str]) -> None:
    """Apply theming and launch the main application controller."""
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
            primary=ft.Colors.INDIGO,
            secondary=ft.Colors.TEAL,
        ),
        use_material3=True,
    )
    WolApp(page, read_crash(), on_restart=lambda: _show_consent_flow(page))


if __name__ == "__main__":
    ft.run(main=main, name="WakeOnLAN", assets_dir="assets")
