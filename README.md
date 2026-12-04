# WakeOnLAN

Мобильное приложение для отправки Wake-on-LAN magic-пакетов через UDP broadcast.
Сохранение устройств в AES-256-GCM зашифрованном JSON, Material 3, тёмная тема.

[![Test](https://github.com/IntelOut/WakeOnLAN/actions/workflows/test.yml/badge.svg)](https://github.com/IntelOut/WakeOnLAN/actions/workflows/test.yml)
[![Build Android](https://github.com/IntelOut/WakeOnLAN/actions/workflows/release-android.yml/badge.svg)](https://github.com/IntelOut/WakeOnLAN/actions/workflows/release-android.yml)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue?logo=python)](https://python.org)
[![Flet](https://img.shields.io/badge/flet-%E2%89%A51.1.4-2ea44f)](https://flet.dev)

---

## Функции

- Отправка WOL magic packet по UDP broadcast
- Сохранение нескольких устройств с именем и per-device портом (1–65535)
- Шифрование данных устройств AES-256-GCM (ключ от стабильного HWID + random salt, PBKDF2 100k)
- Flet-native анимации (без WebView и внешних CDN) для пустого списка, отправки, ошибок
- Асинхронная загрузка списка устройств (PBKDF2 в thread executor, не блокирует UI)
- Rate-limiting WOL-пакетов (max 10 sends / 60s rolling window, file + SharedPreferences)
- Rate-limiting дешифрования (5 ошибок → 60s блокировка) с dual persistence (файл + Flet SharedPreferences)
- Автоформатирование и debounced-валидация MAC-адреса
- Редактирование и удаление сохранённых устройств (с диалогом подтверждения)
- Долгое нажатие на карточке — копирование MAC в буфер обмена
- Пробуждение устройства из списка одним нажатием
- Тактильный отклик (vibration) на мобильных платформах при отправке
- Material 3, тёмная тема, переключатель темы DARK/LIGHT
- ProgressRing при отправке, SnackBar с результатом всех операций
- Асинхронная отправка с таймаутом 10с
- Crash-log: перехват и просмотр ошибок через long-press на иконке, очистка из диалога
- Отображение версии приложения в хэдере под подзаголовком
- Локализация: английский + русский (автоопределение + ручной переключатель)
- Десктопная иконка окна, адаптивные иконки для Android
- SCHEMA_VERSION как AAD в AES-GCM (защита от downgrade-атак)

---

## Структура проекта

```
main.py                  # Точка входа — инициализация Flet, тема, storage backend
wol_app/
  __init__.py             # Re-export VERSION
  config.py               # Версия (читается из pyproject.toml)
  crash.py                # Crash-log: перехват (sys.excepthook) и просмотр
  crypto.py               # AES-256-GCM шифрование (ключ от HWID + соль, PBKDF2 100k)
  hwid.py                 # Стабильный HWID (платформозависимый сбор, SHA-256, кэш с backup)
  lottie.py               # Flet-native анимации без WebView и внешних запросов
  models.py               # Device dataclass (ip deprecated, port default 9)
  paths.py                # Централизованное разрешение data_dir (3-tier, с кэшем)
  preferences.py          # Синхронный адаптер над Flet SharedPreferences
  protocol.py             # MAC-валидация, normalize, magic packet, async отправка
  ratelimit.py            # Rate-limiting WOL-пакетов (rolling window, file + SharedPreferences)
  security.py             # Rate-limiting дешифрования (файл + pluggable storage)
  storage.py              # Зашифрованное AES-256-GCM JSON-сохранение устройств
  storage_keys.py         # Общие ключи rate-limit хранилища
  strings.py              # EN + RU локализация с автоопределением и ручным переключателем
  py.typed                # PEP 561 маркер типов
  ui/
    __init__.py            # Re-export WolApp
    app.py                 # WolApp — контроллер UI (форма + список устройств)
    widgets.py             # Виджеты (карточка устройства)
pyproject.toml             # Метаданные проекта, ruff, mypy, pytest конфиг
.pylintrc                  # Pylint конфиг
.pre-commit-config.yaml    # Pre-commit хуки (ruff, mypy, pylint, pytest)
assets/
  project.png              # Иконка приложения 512×512 (прозрачный фон, для Google Play)
  icon_rustore.png         # Непрозрачная иконка 512×512 для RuStore
  icon.png                 # Копия project.png
  icon.ico                 # Иконка окна для Windows desktop (6 размеров)
  feature_graphic.png      # Графика для Google Play (1024×500, без альфа-канала)
  icon256.png              # Иконка 256×256
.github/workflows/
  test.yml                 # CI: ruff → mypy → pylint → pytest + coverage
  build-aab.yml            # Сборка Android AAB (workflow_dispatch)
  build-ios.yml            # Сборка iOS IPA (workflow_dispatch, macOS runner)
  release-android.yml      # Релиз APK (тег v*android* или workflow_dispatch)
tests/
  conftest.py              # Фикстура patched_storage (tempdir + env var)
  test_bench.py            # Бенчмарк derive_key() (PBKDF2, <5s)
  test_config.py           # Версия приложения (формат X.Y.Z)
  test_crash.py            # Crash-log read/clear (6 тестов)
  test_crypto.py           # AES-256-GCM шифрование, salt, key derivation (17 тестов)
  test_hwid.py             # HWID кэширование, seed, платформенные mock-тесты
  test_integration.py      # Межслойные тесты (storage + protocol)
  test_lottie.py           # LottieContainer: сборка и fallback для Flet 1.x
  test_paths.py            # Разрешение data_dir (env, создание, кэш)
  test_preferences.py      # Адаптер SharedPreferences (кэш, load, store)
  test_property.py         # Property-based тесты (hypothesis: crypto, MAC, Device)
  test_protocol.py         # MAC-валидация, normalize, send_wol
  test_ratelimit.py        # Rate-limiting WOL-пакетов (7 тестов)
  test_storage.py          # Device model + encrypted I/O (включая rate-limiting)
  test_strings.py          # Локализация + _detect_locale (12 тестов)
  test_ui.py               # WolApp controller (mocked Flet page)
  test_widgets.py          # Smoke-тесты виджетов
```

---

## Сборка

```bash
pip install -r requirements.txt "flet-cli==1.1.4"

# Android AAB для Google Play и APK для RuStore
# Подпись задаётся через FLET_ANDROID_SIGNING_* (см. ниже), иначе сборка
# будет подписана debug-ключом и не пройдёт модерацию магазинов.
flet build aab --project WakeOnLAN \
  --build-version 0.7.0 \
  --build-number 1 \
  --org com.intelout.wol

flet build apk --project WakeOnLAN \
  --build-version 0.7.0 \
  --build-number 1 \
  --org com.intelout.wol

# Windows desktop (exe)
flet build windows --project WakeOnLAN \
  --build-version 0.7.0 \
  --build-number 1 \
  --company com.intelout.wol
```

AAB появится в `build/aab/`, APK в `build/apk/`, Windows exe в `build/windows/`.

Для CI-сборок задайте secrets:

- `ANDROID_KEYSTORE_BASE64` — upload-keystore в base64;
- `ANDROID_KEYSTORE_PASSWORD` — пароль keystore;
- `ANDROID_KEY_ALIAS` — alias ключа;
- `ANDROID_KEY_PASSWORD` — пароль ключа.

Для RuStore используйте отдельную подпись, если она отличается от подписи Google Play.

---

## Автоматические сборки и релизы

При пуше тега `v<version>` GitHub Actions собирает APK
и создаёт GitHub Release.

```bash
git tag v0.7.0
git push origin v0.7.0
```

---

## Тестирование

```bash
pip install -r requirements-dev.txt
PYTHONPATH=. pytest tests/ --cov=wol_app -v
```

---

## Безопасность

- **Шифрование данных**: MAC-адреса и имена устройств шифруются AES-256-GCM
  перед записью на диск. Ключ выводится из стабильного HWID (зависит от платформы:
  Windows MachineGUID, macOS IOPlatformUUID, Linux machine-id, Android ID,
  iOS identifierForVendor) + случайной 32-байтовой соли через
  PBKDF2-HMAC-SHA256 (100k итераций). Результат кэшируется на диск.
- **Downgrade-защита (AAD)**: Начиная с v0.5.0 схема (`SCHEMA_VERSION = b"\x01"`)
  встраивается как Additional Authenticated Data (AAD) в AES-GCM. Старые
  ciphertext-ы (v0.2–v0.4) автоматически читаются через fallback без AAD.
- **Резервная копия соли**: Помимо основного файла `.salt` создаётся резервная
  копия `.salt.backup`. Если основной файл удалён, резервная копия
  восстанавливается автоматически.
- **Резервная копия HWID**: Аналогично соли — HWID кэшируется в `.hwid`
  с резервной копией `.hwid.backup`. Если оба файла удалены, HWID
  перевычисляется заново (существующие данные становятся недешифруемыми).
- **Кэш ключа**: Производный AES-256 ключ кэшируется в памяти на 1 час
  (TTL) с `threading.Lock` для потокобезопасности.
- **Rate-limiting дешифрования**: После 5 последовательных неудачных попыток
  дешифрования (например, из-за смены HWID) дальнейшие попытки блокируются
  на 60 секунд. Счётчик сохраняется на диск и опционально в Flet
  `SharedPreferences` (переживает переустановку приложения).
  Сохранение новых устройств также блокируется, чтобы
  предотвратить случайную потерю существующих данных.
- **Rate-limiting отправки**: Не более 10 WOL-пакетов в минуту (rolling window).
  Счётчик сохраняется на диск и в Flet SharedPreferences.
- **Сеть**: Пакеты отправляются только в локальную сеть (UDP broadcast,
  адрес `255.255.255.255`), не передаются через интернет. Таймаут сокета 10s.
- **Без внешних CDN**: анимации и ресурсы не загружаются из интернета,
  WebView и сторонние скрипты не используются.
- **Без Android Auto Backup**: в манифесте задано `android:allowBackup="false"`,
  поэтому зашифрованные устройства, соль, HWID и crash-лог не копируются
  в Google Drive.
- **Полный сброс**: кнопка «Сброс всех данных» удаляет устройства, `.salt`,
  `.hwid`, crash-лог и счётчики rate-limit. После сброса данные не восстановить.
- **MAC-валидация**: Все вводимые MAC-адреса проверяются регулярным выражением
  перед отправкой. Валидация debounced (100ms после последнего ввода).
  Пустые MAC-адреса отклоняются на уровне протокола.
- **Валидация порта**: Порт проверяется на диапазон 1–65535 (пустое поле → 9).
- **Обработка ошибок**: Все сетевые ошибки обрабатываются с выводом сообщения
  пользователю через SnackBar. Unhandled exceptions записываются в crash.log
  через `sys.excepthook`.
