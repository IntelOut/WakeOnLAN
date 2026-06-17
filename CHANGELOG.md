# Changelog

All notable changes to this project will be documented in this file.

## [0.2.1] — 2026-06-17

### Added
- `wol_app/paths.py` — centralized data directory resolution (moved from `crash.py` and `storage.py`)
- `wol_app/security.py` — decryption rate-limiting (5 failures → 60s lockout)
- Salt backup file (`.salt.backup`) — restored automatically if primary salt is deleted
- In-memory key derivation cache — avoids repeated PBKDF2 for the same salt
- `_close_dlg` method in `WolApp` (replaces duplicated `_close_delete_dlg`)
- Debounced MAC validation — error state updates 100ms after the last keystroke
- Delete confirmation dialog before removing a saved device
- Locale-ready string system (`get_strings(locale)`) with `delete_title`, `delete_body`, `confirm`, `cancel` keys
- Empty MAC guard in `send_wol` — returns `(False, ...)` immediately
- Port range validation in `_parse_port` (1–65535) with leading-zero support
- `save_devices` lockout guard — raises `PermissionError` when decryption is locked, preventing data loss

### Changed
- `_edit_device` and `_delete_device` now identify devices by MAC string instead of list index
- `build_device_card` passes `dev.mac` and `(dev.mac, dev.name)` to edit/delete callbacks instead of integer index
- `VERSION` in `config.py` is now read from `pyproject.toml` at runtime

### Fixed
- `_parse_port` no longer rejects valid ports with leading zeros (e.g. `"09"`)
- `test_e2e.py` — `on_delete` lambda now accepts two arguments `(mac, name)`

## [0.2.0] — 2026-06-17

### Added
- `wol_app/crypto.py` — AES-256-GCM encryption with device-bound key derivation (HWID + random salt via PBKDF2)
- `tests/test_crypto.py` — 17 tests for salt, key derivation, encrypt/decrypt roundtrip, wrong key, tampered data
- Button flash feedback — Save and Wake buttons flash `GREY_400` on press
- `requirements.txt` / `requirements-dev.txt` — added `cryptography>=44.0`

### Changed
- `wol_app/storage.py` — devices encrypted with AES-256-GCM before writing to disk
- `tests/test_storage.py` — module docstring and corrupted-data test updated for encrypted format
- `README.md` — project structure and security section updated for encryption
- Version bumped to 0.2.0 (minor — breaking change to storage format)

## [0.1.2] — 2026-06-17

### Added
- App screenshots (empty state, device list, saved device)
- Crash log viewer — long-press app icon to view crash history
- Docstrings for all methods in `WolApp`
- Screenshots directory in README project structure

### Changed
- Dark theme as default (previously SYSTEM)
- Save button restyled to match Wake button (`FilledButton`, accent `#073B7E`)
- Empty state container centered with `alignment.center`
- `LICENSE`: full bilingual License Agreement (EN/RU) compliant with Russian law (ГК РФ ст. 1286, 437)
- Documentation: merged bilingual Privacy Policy and User Agreement into single files; USER_AGREEMENT.md points to LICENSE
- `README.md` updated: version, theme, accent, crash handler, screenshots, legal docs section
- `CHANGELOG.md` rewritten for current simplified app

### Removed
- Separate `_RU.md` files (merged into bilingual docs)

***REMOVED***

## [0.1.1] — 2026-06-17

### Added
- In-app crash log viewer (no USB/ADB required)

***REMOVED***

## [0.1.0] — 2026-06-17

### Added
- Initial minimal Wake-on-LAN app
- MAC auto-formatting and validation
- Device save, edit, delete with JSON persistence
- UDP broadcast WOL magic packet sending
- Material 3 Flet UI
- Async send with 10s timeout
- Progress ring and snackbar feedback
- Flet APK build workflow
- GitHub Actions CI (tests, lint, type-check)
- English UI strings
- GPL v3 license
