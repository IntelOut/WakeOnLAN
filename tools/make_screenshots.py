#!/usr/bin/env python3
# ruff: noqa: E402, D103
"""Automated screenshot generator for WakeOnLAN store listings.

Usage::

    python tools/make_screenshots.py

Output (``screenshots/``):

    1. 01-empty.png       — empty state, no devices
    2. 02-devices.png     — several saved devices visible
    3. 03-form-filled.png — form filled with MAC / name / port
    4. 04-waking.png      — device being woken (progress ring)
    5. 05-drawer.png      — navigation drawer open
"""

import asyncio
import os
import shutil
import sys
import tempfile

_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

_ASSETS_DIR = os.path.join(_PROJECT_ROOT, "assets")

import flet as ft

from wol_app.consent import write_accepted
from wol_app.models import Device
from wol_app.paths import clear_cache as clear_paths_cache
from wol_app.paths import data_dir
from wol_app.storage import save_devices

_OUTPUT_DIR = os.path.join(_PROJECT_ROOT, "screenshots")
_TMP_DATA = os.path.join(tempfile.gettempdir(), ".wol_screenshots") if not os.environ.get("WOL_DATA_DIR") else None

_DEVICES = [
    Device(name="Workstation",  mac="AC:BC:32:D4:E5:F6", port=9),
    Device(name="Media Server", mac="DE:AD:BE:EF:00:01", port=9),
    Device(name="Gaming PC",    mac="1A:2B:3C:4D:5E:6F", port=7),
    Device(name="Raspberry Pi", mac="B8:27:EB:AA:BB:CC", port=9),
    Device(name="Storage NAS",  mac="00:11:22:33:44:55", port=9),
]


def _reset():
    if _TMP_DATA and os.path.exists(_TMP_DATA):
        shutil.rmtree(_TMP_DATA, ignore_errors=True)
    clear_paths_cache()
    if _TMP_DATA:
        os.environ["WOL_DATA_DIR"] = _TMP_DATA
    os.makedirs(data_dir(), exist_ok=True)
    write_accepted()


async def _shot(page: ft.Page, name: str, delay: float = 1.5) -> str:
    await asyncio.sleep(delay)
    page.update()
    data = await page.take_screenshot()
    if data is None:
        raise RuntimeError(f"screenshot returned None for {name}")
    path = os.path.join(_OUTPUT_DIR, name)
    with open(path, "wb") as f:
        f.write(data)
    return path


async def _fill_form(page: ft.Page) -> None:
    for ctrl in page.controls:
        safe = ctrl.content if hasattr(ctrl, 'content') else ctrl
        col = safe.content if hasattr(safe, 'content') else safe
        if hasattr(col, 'controls'):
            for top in col.controls:
                form = top.content if hasattr(top, 'content') else None
                if form and hasattr(form, 'controls'):
                    for item in form.controls:
                        if isinstance(item, ft.Row):
                            for rc in item.controls:
                                if isinstance(rc, ft.TextField):
                                    label = (rc.label or "").lower()
                                    if "mac" in label:
                                        rc.value = "AC:BC:32:D4:E5:F6"
                                    elif "name" in label or "имя" in label:
                                        rc.value = "Workstation"
                                    elif "port" in label or "порт" in label:
                                        rc.value = "9"


async def _show_loading(page: ft.Page) -> None:
    for ctrl in page.controls:
        safe = ctrl.content if hasattr(ctrl, 'content') else ctrl
        col = safe.content if hasattr(safe, 'content') else safe
        if hasattr(col, 'controls'):
            for top in col.controls:
                form = top.content if hasattr(top, 'content') else None
                if form and hasattr(form, 'controls'):
                    for item in form.controls:
                        if isinstance(item, ft.Row):
                            for rc in item.controls:
                                if isinstance(rc, ft.ProgressRing):
                                    rc.visible = True


async def _reinit(page: ft.Page, with_devices: bool = False):
    page.clean()
    page.controls.clear()
    page.overlay.clear()
    _reset()
    if with_devices:
        save_devices(_DEVICES)
    from main import main
    main(page)
    await asyncio.sleep(0.5)
    page.update()


async def run(page: ft.Page) -> None:
    page.enable_screenshots = True
    os.makedirs(_OUTPUT_DIR, exist_ok=True)

    # 1. Empty
    await _reinit(page)
    await _shot(page, "01-empty.png", delay=2.0)

    # 2. Device list
    await _reinit(page, with_devices=True)
    await _shot(page, "02-devices.png", delay=2.5)

    # 3. Form filled
    await _reinit(page, with_devices=True)
    await asyncio.sleep(0.5)
    await _fill_form(page)
    await _shot(page, "03-form-filled.png", delay=1.0)

    # 4. Waking
    await _reinit(page, with_devices=True)
    await _show_loading(page)
    await _shot(page, "04-waking.png", delay=0.8)

    # 5. Drawer
    await _reinit(page, with_devices=True)
    page.run_task(page.show_drawer)
    await _shot(page, "05-drawer.png", delay=1.0)

    print(f"\nScreenshots saved to {_OUTPUT_DIR}")
    for f in sorted(os.listdir(_OUTPUT_DIR)):
        if f.lower().endswith(".png"):
            print(f"  {f}")


if __name__ == "__main__":
    ft.run(main=run, name="WakeOnLAN", assets_dir=_ASSETS_DIR)
    if _TMP_DATA and os.path.exists(_TMP_DATA):
        shutil.rmtree(_TMP_DATA, ignore_errors=True)
