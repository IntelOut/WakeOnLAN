# Changelog

All notable changes to this project will be documented in this file.

## [0.8.2] — 2026-12-28

### Changed
- Make the first-launch consent dialog scrollable and keep it inside mobile screen margins.
- Keep the app title on one line and truncate it cleanly when horizontal space is limited.
- Use a full-size Android launcher icon with a dark adaptive-icon background.

## [0.8.1] — 2026-12-27

### Changed
- Require separate, unchecked confirmations for the User/License Agreements and local data processing before app startup.
- Declining or dismissing first-run consent exits without recording consent; failure to persist consent keeps the app blocked.
- Initialize optional passphrase protection only after consent is accepted.
- Keep the app on the consent screen after incomplete data cleanup and report the partial failure accurately.

## [0.8.0] — 2026-12-27

### Fixed
- Prevent corrupted or undecryptable device data from being treated as an empty list and overwritten.
- Fix Android AES-GCM tag handling, harden keystore storage, and use the iOS Security/CoreFoundation API.
- Clean up persisted application data and rate-limit counters when consent is revoked.
- Make WOL packet rate limiting atomic and validate MAC addresses before sending.
- Align build workflows, dependency versions, and documentation with the supported Flet CLI.

## [0.7.4] — 2026-12-10

### Changed
- Версия синхронизирована до 0.7.4 во всех источниках: `pyproject.toml`,
  `wol_app/_version.py`, `wol_app/config.py`, `AndroidManifest.xml` и README.
- Добавлены docstrings для всего продакшн-кода (`main.py`, `wol_app/`).
- Документация приведена в соответствие с кодом: статус Keystore (Android
  KeyStore / iOS Keychain с file fallback), единый активный бэкенд
  персистентности rate-limit, структура проекта и счётчики тестов.

## [0.6.1] — 2026-12-05

### Fixed
- **KeyStore больше не теряет ключевой материал**: бэкенды `_AndroidKeystore` и
  `_IosKeychain` хранили данные только в памяти, из-за чего соль и HWID терялись
  при перезапуске и сохранённые устройства становились нерасшифровываемыми.
  Теперь все бэкенды персистентны (app-private storage).
- `is_hardware_backed()` больше не возвращает `True` при отсутствии аппаратной
  интеграции — теперь честно `False`.
- Удалён небезопасный хак `setClipboard` из Android-бэкенда KeyStore.
- Копирование MAC в буфер обмена приведено к API Flet 1.x (`ft.Clipboard` service
  вместо несуществующего `page.set_clipboard`).
- `revoke_and_clean_data()` теперь удаляет также соль (`salt`, `salt.backup`).
- `lottie.py` больше не использует удалённые `ft.UserControl`/`ft.WebView` и
  устаревший `update_async()`.
- `sys.excepthook` сохраняет исходный хук (стандартный вывод не теряется).
- `validate_mac()` использует `re.fullmatch` (строгий разбор без trailing `\n`).

### Changed
- Циклическая зависимость UI→entrypoint устранена: `WolApp` принимает
  `on_restart`-callback вместо `from main import ...`.
- Версия приведена к единому источнику (`pyproject.toml` = 0.6.1; синхронизированы
  fallback в `config.py`, `AndroidManifest.xml`, README). Добавлена константа
  `config._FALLBACK_VERSION`.
- `pyproject.toml` дополнен `[build-system]`, `[project.dependencies]`,
  `optional-dependencies` и конфигом coverage.
- `load_devices(raise_on_lockout=True)` позволяет отличить «нет данных» от локаута
  дешифрования (новое исключение `DecryptionLockedError`).
- Удалены неиспользуемые строки локализации.

### Added
- Тесты персистентности KeyStore, удаления соли при отзыве согласия и явного
  локаута дешифрования.

## [0.5.0] — 2026-06-25

### Added
- WOL packet rate-limiting (`wol_app/ratelimit.py`) — max 10 sends per 60s rolling window, file + pluggable `client_storage` persistence
- Haptic/vibration feedback on send (`_haptic_feedback` in UI controller, platform-aware)
- Async device loading — `_refresh_async` runs `load_devices()` in thread executor, non-blocking PBKDF2 on first launch
- Loading indicator (`_list_loading` ProgressRing) shown during async device list refresh
- Lottie/Bodymovin animation support (`wol_app/lottie.py`) — WebView-based dotlottie-player with Flet-native fallback (pulse/shake animations)
- Built-in Lottie animations for empty state (pulse), sending (spinner), error (shake)
- `decryption_locked`, `wol_rate_limited`, `loading_devices` locale keys (EN/RU)
- `SCHEMA_VERSION` constant in `crypto.py` — embedded as AAD in AES-GCM (downgrade protection)
- `threading.Lock` for `_key_cache` in `crypto.py` — concurrent access safety
- `tests/test_ratelimit.py` — 7 unit tests for WOL rate-limiting

### Changed
- `Device.to_dict()` no longer serialises deprecated `ip` field (backward-compatible `from_dict` keeps reading it)
- `load_devices()` docstring now explicitly warns about rate-limit silent empty-list return
- `WolApp.__init__` sets initial `_device_list.content` to empty state immediately (async refresh follows)
- `main.py` injects `client_storage` backend into both `security` and `ratelimit`
- `encrypt()` output format: `nonce (12B) || SCHEMA_VERSION (1B) || AESGCM_output`
- `decrypt()` tries AAD verification with `SCHEMA_VERSION` first, falls back to `None` for v0.2–v0.4 data

### Fixed
- `crypto` AAD `None` → `SCHEMA_VERSION` for downgrade-attack protection
- `_key_cache` global dict wrapped with `threading.Lock`
- test `test_different_nonce_each_time` — clears salt between encryptions to force different keys
- test `test_roundtrip` — no longer expects `ip` in round-trip (field dropped from serialisation)

## [0.4.1] — 2026-06-18

### Added
- Version number displayed in header below subtitle (`v0.4.1`)

### Changed
- Version bumped to 0.4.1

## [0.4.0] — 2026-06-18

### Changed
- Version bumped to 0.4.0 (minor — layout changes, removed legacy migration, pinned deps)

## [0.3.2] — 2026-06-18

### Added
- Manual locale switch (EN/RU TextButton) and theme toggle (DARK/LIGHT IconButton) in header
- `py.typed` marker (PEP 561)
- `tests/test_hwid.py` — 10 HWID caching + 3 platform-specific mock tests
- `tests/test_crash.py` — 6 crash log read/write/clear tests
- `tests/test_bench.py` — PBKDF2 benchmark (0.068s avg)
- `tests/test_strings.py` — `_detect_locale()` coverage (5 mock tests)
- `requirements-dev.lock.txt` — pinned dev dependency versions
- Desktop window icon (`assets/icon.ico` via `page.window.window_icon`)

### Changed
- Pylint config migrated from `pyproject.toml` to `.pylintrc`
- `test_e2e.py` renamed to `test_widgets.py` (smoke tests, not e2e)
- `IP` field (mask) removed from UI — packets always use `255.255.255.255`
- `Device.ip` marked as deprecated in models.py docstring
- `s` global variable → instance-level `self.s` property in `WolApp`
- `_mac_debounce_task` cleanup fix (cancel on destroy)
- Key derivation cache now has 1-hour TTL (`crypto.py`)
- Button colours follow Material Design 3 (`on-primary` instead of hardcoded grey)
- `_flash_button` uses `overlay_color` instead of `bgcolor` for theme-aware feedback
- All hardcoded strings moved to `strings.py` (subtitle, crash dialog, tooltips, etc.)
- App subtitle kept as untranslated slogan (`Just another Wake-on-LAN utility`)

### Removed
- Legacy v0.2.x migration code (`_legacy_collect_seed`, `_derive_legacy_key`, `decrypt_legacy`, `_migrate_if_needed`)
- Dead `broadcast_checkbox` widget (was `visible=False`)
- `ip`, `ip_hint`, `copy_ip` string keys (no longer used in UI)
- `[tool.pylint.*]` section from `pyproject.toml`

## [0.3.1] — 2026-06-17

### Changed
- App icon updated: 512×512 1:1, rounded corners (Material 3), transparent background
- `assets/project.png` is now the primary icon source (replaces `icon.png`)
- `assets/icon.ico` regenerated with 6 sizes (256→16 px)
- `assets/feature_graphic.png` regenerated 1024×500 (Google Play)
- `assets/future_graphic.png` removed (typo filename)
- Version bumped to 0.3.1
- `README.md` build commands, git tag, and icon listing updated
- CI workflow default versions updated to 0.3.1

## [0.3.0] — 2026-06-17

### Added
- `wol_app/hwid.py` — stable platform-specific HWID (Windows MachineGUID, macOS IOPlatformUUID, Linux machine-id, Android ID, iOS identifierForVendor) with disk caching
- `tests/test_strings.py` — 7 tests for locale detection and string tables
- `tests/test_paths.py` — 4 tests for data directory resolution
- `tests/test_crash.py` — 6 tests for crash log read/write/clear
- `tests/test_config.py` — 2 tests for version constant
- `tests/test_property.py` — 5 property-based tests (hypothesis) for crypto roundtrip, MAC validation, device serialisation
- `.github/workflows/build-ios.yml` — manual iOS IPA build workflow (`workflow_dispatch`)
- Russian locale (`ru`) with auto-detection fallback in `strings.py`
- Undo for device deletion — SnackBar with "Undo" action restores the deleted device
- Long-press on device card copies MAC address to clipboard
- Subnet-directed broadcast checkbox (hidden by default, toggleable in code)
- Pluggable persistent storage backend for rate-limiting (`set_storage_backend`)
- Structured logging via `logging` module throughout the codebase
- Material 3 Dynamic Colors support — button accent colours derived from theme
- `paths.clear_cache()` for test isolation
- `security.set_storage_backend()` for Flet `client_storage` integration

### Changed
- Key derivation now uses `get_stable_hwid()` instead of `uuid.getnode()` — HWID is cached on disk, platform-specific, and survives Android MAC randomisation
- Rate-limiting counter persists to file by default; UI can inject Flet `client_storage`
- All bare `except:` clauses replaced with specific exception types
- `load_devices()` consolidates error handling into two except blocks (was four)
- `pyproject.toml` version bumped to 0.3.0
- `config.py` fallback version updated to 0.3.0
- `VERSION` in `README.md` build commands updated to 0.3.0

### Fixed
- `page.client_storage` crash on Flet 0.85.3 — guarded with `hasattr`
- `page.set_clipboard` crash on Flet 0.85.3 — guarded with `hasattr`
- HWID instability on Android where `uuid.getnode()` returns `02:00:00:00:00:00`
- Deprecated `locale.getdefaultlocale()` replaced with Windows API + `setlocale`
- SnackBar `action_color` parameter removed (not supported in Flet 0.85.3)
- Deletion confirmation dialog — user confirms before device is removed
- `crypto.decrypt()` now validates ciphertext length before slicing nonce
- `storage.load_devices()` catches `ValueError` for corrupted ciphertext (short nonce)
- SnackBar with explicit `duration=4000` — auto-dismisses
- `logger.error` format includes exception type (`type(exc).__name__`) for empty-message exceptions like `InvalidTag`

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

## [0.1.1] — 2026-06-17

### Added
- In-app crash log viewer (no USB/ADB required)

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
