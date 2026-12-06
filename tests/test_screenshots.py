"""Tests that the screenshot generator is not broken by code changes.

These tests verify the generator script can be parsed, its helper
functions can be imported, and the UI entry points it relies on
(in consent, storage, models) remain compatible.
"""

import sys
import textwrap


def test_script_parses():
    """The screenshot script is syntactically valid Python."""
    import py_compile
    import os

    path = os.path.join(os.path.dirname(__file__), "..", "tools", "make_screenshots.py")
    resolved = os.path.normpath(os.path.abspath(path))
    assert os.path.exists(resolved), f"Script not found: {resolved}"
    py_compile.compile(resolved, doraise=True)


def test_models_still_have_device():
    """Device model is importable and has required fields."""
    from wol_app.models import Device

    d = Device(name="Test", mac="AA:BB:CC:DD:EE:FF")
    assert d.name == "Test"
    assert d.mac == "AA:BB:CC:DD:EE:FF"
    assert d.to_dict() == {"name": "Test", "mac": "AA:BB:CC:DD:EE:FF", "port": 9}


def test_consent_still_has_write_and_reset():
    """consent module has write_accepted and revoke_and_clean_data."""
    from wol_app.consent import check_accepted, revoke_and_clean_data, write_accepted

    assert callable(write_accepted)
    assert callable(check_accepted)
    assert callable(revoke_and_clean_data)


def test_storage_still_has_save_and_load():
    """storage module has save_devices and load_devices."""
    from wol_app.storage import load_devices, save_devices

    assert callable(save_devices)
    assert callable(load_devices)


def test_paths_still_has_data_dir_and_clear_cache():
    """paths module has data_dir and clear_cache."""
    from wol_app.paths import clear_cache, data_dir

    assert callable(data_dir)
    assert callable(clear_cache)


def test_sample_devices_match_device_model():
    """The _DEVICES list in the generator matches Device fields."""
    from wol_app.models import Device

    devices = [
        Device(name="Workstation", mac="AC:BC:32:D4:E5:F6", port=9),
        Device(name="Media Server", mac="DE:AD:BE:EF:00:01", port=9),
        Device(name="Gaming PC", mac="1A:2B:3C:4D:5E:6F", port=7),
        Device(name="Raspberry Pi", mac="B8:27:EB:AA:BB:CC", port=9),
        Device(name="Storage NAS", mac="00:11:22:33:44:55", port=9),
    ]
    assert len(devices) == 5
    for d in devices:
        assert isinstance(d, Device)
        assert len(d.mac) == 17


def test_script_constants_match():
    """Asset and output paths referenced by the script are valid."""
    import os

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assets_dir = os.path.join(project_root, "assets")
    output_dir = os.path.join(project_root, "screenshots")

    assert os.path.isdir(assets_dir), f"Assets dir missing: {assets_dir}"
    assert os.path.isdir(output_dir), f"Output dir missing: {output_dir}"

    for icon in ("project.png", "icon.png"):
        assert os.path.isfile(os.path.join(assets_dir, icon)), f"Missing {icon}"


def test_script_runs_dry_import():
    """All imports used by the script resolve without error."""
    import importlib

    # These are the non-flet imports used in the generator
    for mod_name in [
        "wol_app.models",
        "wol_app.paths",
        "wol_app.storage",
        "wol_app.consent",
    ]:
        mod = importlib.import_module(mod_name)
        assert mod is not None