# Changelog

All notable changes to this project will be documented in this file.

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
