# WakeOnLAN

Мобильное приложение для отправки Wake-on-LAN magic-пакетов через UDP broadcast.
Сохранение устройств в AES-256-GCM зашифрованном JSON, Material 3, тёмная тема.

[![Test](https://github.com/IntelOut/WakeOnLAN/actions/workflows/test.yml/badge.svg)](https://github.com/IntelOut/WakeOnLAN/actions/workflows/test.yml)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue?logo=python)](https://python.org)
[![Flet](https://img.shields.io/badge/flet-%E2%89%A51.1.4-2ea44f)](https://flet.dev)

## Функции

- Отправка WOL magic packet по UDP broadcast
- Сохранение нескольких устройств с именем и per-device портом (1–65535)
- Шифрование данных устройств AES-256-GCM (ключ от стабильного HWID + random salt, PBKDF2 100k)
- Хранение ключевого материала в app-private каталоге (`<data_dir>/.keystore/`) с честным флагом `is_hardware_backed()` (аппаратная интеграция Android Keystore / iOS Keychain — см. «Модель угроз»)
- Flet-native анимации-заглушки (пульсация/шейк) для пустого списка, отправки, ошибок
- Асинхронная загрузка списка устройств (PBKDF2 в thread executor, не блокирует UI)
- Rate-limiting WOL-пакетов (max 10 sends / 60s rolling window) — защита от случайного флуда
- Rate-limiting дешифрования (5 ошибок → 60s блокировка) с dual persistence (файл + Flet client_storage)
- Автоформатирование и debounced-валидация MAC-адреса
- Редактирование и удаление сохранённых устройств (с диалогом подтверждения)
- Долгое нажатие на карточке — копирование MAC в буфер обмена
- Пробуждение устройства из списка одним нажатием
- Тактильный отклик (vibration) на мобильных платформах при отправке
- Material 3, тёмная тема, переключатель темы DARK/LIGHT
- ProgressRing при отправке, SnackBar с результатом всех операций
- Асинхронная отправка с таймаутом 10с
- Crash-log: перехват и просмотр ошибок через long-press на иконке, очистка из диалога
- Отзыв согласия на обработку ПД с удалением всех локальных данных
- Отображение версии приложения в хэдере под подзаголовком
- Локализация: английский + русский (автоопределение + ручной переключатель)
- Десктопная иконка окна, адаптивные иконки для Android
- SCHEMA_VERSION как AAD в AES-GCM (защита от downgrade-атак)

## Структура проекта

```
main.py                  # Точка входа — инициализация Flet, тема, storage backend, consent flow
wol_app/
├── __init__.py           # Re-export VERSION
├── config.py             # Версия (читается из pyproject.toml)
├── consent.py            # Согласие на обработку ПД: хранение, проверка, отзыв
├── crash.py              # Crash-log: перехват (sys.excepthook) и просмотр
├── crypto.py             # AES-256-GCM шифрование (ключ от HWID + соль, PBKDF2 100k)
├── hwid.py               # Стабильный HWID (платформозависимый сбор, SHA-256, кэш в Keystore)
├── keystore.py           # Абстракция KeyStore (app-private storage; hardware-backed TBD)
├── lottie.py             # Flet-native анимации-заглушки (pulse/shake)
├── models.py             # Device dataclass (ip deprecated, port default 9)
├── paths.py              # Централизованное разрешение data_dir (3-tier, с кэшем)
├── protocol.py           # MAC-валидация, normalize, magic packet, async отправка
├── ratelimit.py          # Rate-limiting WOL-пакетов (rolling window, file + client_storage)
├── security.py           # Rate-limiting дешифрования (файл + pluggable storage)
├── storage.py            # Зашифрованное AES-256-GCM JSON-сохранение устройств
├── strings.py            # EN + RU локализация с автоопределением и ручным переключателем
├── py.typed              # PEP 561 маркер типов
└── ui/
    ├── __init__.py       # Re-export WolApp
    ├── app.py            # WolApp — контроллер UI (форма + список устройств)
    └── widgets.py        # Виджеты (карточка устройства)
pyproject.toml             # Метаданные проекта, ruff, mypy, pytest конфиг
.pylintrc                  # Pylint конфиг
.pre-commit-config.yaml    # Pre-commit хуки (ruff, mypy, pylint, pytest)
COPYING                    # Полный текст GNU GPL v3
LICENSE                    # Лицензионное соглашение (EULA + GPL v3 reference)
PRIVACY_POLICY.md          # Политика конфиденциальности (двуязычная, 152-ФЗ)
USER_AGREEMENT.md          # Пользовательское соглашение
assets/
├── project.png            # Иконка приложения 512×512 (скруглённые углы, прозрачный фон)
├── icon.png               # Копия project.png
├── icon.ico               # Иконка окна для Windows desktop (6 размеров)
├── feature_graphic.png    # Графика для Google Play (1024×500)
├── icon256.png            # Иконка 256×256
├── PRIVACY_POLICY.html    # Политика конфиденциальности (HTML для сайта)
├── LICENSE.html           # Лицензионное соглашение (HTML для сайта)
└── USER_AGREEMENT.html    # Пользовательское соглашение (HTML для сайта)
app/src/main/
├── AndroidManifest.xml    # Кастомный AndroidManifest (allowBackup=false)
└── res/xml/
    └── data_extraction_rules.xml  # Правила исключения из бэкапа
.github/workflows/
├── test.yml               # CI: ruff → mypy → pylint → pytest + coverage
├── build-aab.yml          # Сборка AAB (manual dispatch)
└── release-android.yml    # Сборка APK + GitHub Release
docs/legal/
└── ROSKOMNADZOR.md        # Обоснование уведомления РКН (ст. 22 152-ФЗ)
tests/
├── conftest.py            # Фикстура patched_storage (tempdir + env var)
├── test_bench.py          # Бенчмарк derive_key() (PBKDF2, <5s)
├── test_config.py         # Версия приложения (формат X.Y.Z)
├── test_consent.py        # Согласие на обработку ПД
├── test_crash.py          # Crash-log read/clear (6 тестов)
├── test_crypto.py         # AES-256-GCM шифрование, salt, key derivation (17 тестов)
├── test_hwid.py           # HWID кэширование, seed, платформенные mock-тесты
├── test_integration.py    # Межслойные тесты (storage + protocol)
├── test_keystore.py       # KeyStore abstraction (file fallback, platform backends)
├── test_paths.py          # Разрешение data_dir (env, создание, кэш)
├── test_property.py       # Property-based тесты (hypothesis: crypto, MAC, Device)
├── test_protocol.py       # MAC-валидация, normalize, send_wol
├── test_ratelimit.py      # Rate-limiting WOL-пакетов (7 тестов)
├── test_security.py       # Rate-limiting дешифрования (12 тестов)
├── test_storage.py        # Device model + encrypted I/O (включая rate-limiting)
├── test_strings.py        # Локализация + _detect_locale (12 тестов)
├── test_ui.py             # WolApp controller (15 тестов с mocked Flet page)
└── test_widgets.py        # Smoke-тесты виджетов
```

## Установка и сборка

# Установка зависимостей
pip install -r requirements.txt

# Android APK
flet build apk --project-name WakeOnLAN \
  --build-version 0.6.1 \
  --org com.netwolf \
  --android-min-sdk 26 \
  --android-target-sdk 35

# Android AAB
flet build aab --project-name WakeOnLAN \
  --build-version 0.6.1 \
  --org com.netwolf \
  --android-min-sdk 26 \
  --android-target-sdk 35

# Windows desktop
flet build windows --project-name WakeOnLAN \
  --build-version 0.6.1 \
  --icon assets/icon.ico

APK появится в `build/apk/`, AAB в `build/aab/`, Windows exe в `build/windows/`.

### GitHub Actions

Сборка через CI (требуются секреты репозитория):

- `ANDROID_KEYSTORE_BASE64` — keystore в base64
- `ANDROID_KEYSTORE_PASSWORD` — пароль keystore
- `ANDROID_KEY_ALIAS` — псевдоним ключа
- `ANDROID_KEY_PASSWORD` — пароль ключа

# AAB (manual dispatch)
gh workflow run build-aab.yml -f version=0.6.1 -f build_number=1

# APK + GitHub Release (по тегу)
git tag v0.6.1-android
git push origin v0.6.1-android

## Тестирование

# Установка зависимостей разработки
pip install -r requirements-dev.txt

# Запуск тестов
PYTHONPATH=. pytest tests/ --cov=wol_app -v

# Линтеры
ruff check .
mypy main.py wol_app/
pylint main.py wol_app/ tests/

## Безопасность

- **Шифрование данных**: MAC-адреса и имена устройств шифруются AES-256-GCM
  перед записью на диск. Ключ выводится из стабильного HWID (зависит от платформы:
  Windows MachineGUID, macOS IOPlatformUUID, Linux machine-id, Android ID,
  iOS identifierForVendor) + случайной 32-байтовой соли через
  PBKDF2-HMAC-SHA256 (100k итераций). Результат кэшируется в Keystore.
- **Keystore**: Ключевой материал (соль, HWID) хранится в app-private каталоге
  `<data_dir>/.keystore/` (base64 JSON). Аппаратная интеграция с Android Keystore /
  iOS Keychain в текущей сборке **не реализована**, поэтому
  `KeyStore.is_hardware_backed()` возвращает `False` — это честный признак того,
  что материал не защищён оборудованием (см. «Модель угроз»).
- **Downgrade-защита (AAD)**: Начиная с v0.5.0 схема (`SCHEMA_VERSION = b"\x01"`)
  встраивается как Additional Authenticated Data (AAD) в AES-GCM. Старые
  ciphertext-ы (v0.2–v0.4) автоматически читаются через fallback без AAD.
- **Резервная копия соли**: Помимо основного файла `.salt` создаётся резервная
  копия `.salt.backup`. Если основной файл удалён, резервная копия
  восстанавливается автоматически.
- **Резервная копия HWID**: Аналогично соли — HWID кэшируется в Keystore
  с резервной копией. Если оба удалены, HWID перевычисляется заново
  (существующие данные становятся недешифруемыми).
- **Кэш ключа**: Производный AES-256 ключ кэшируется в памяти на 1 час
  (TTL) с `threading.Lock` для потокобезопасности. LRU-эвикция (max 32 записи).
- **Rate-limiting дешифрования**: После 5 последовательных неудачных попыток
  дешифрования (например, из-за смены HWID) дальнейшие попытки блокируются
  на 60 секунд. Счётчик сохраняется на диск и опционально в Flet
  `client_storage` (переживает переустановку приложения).
  Сохранение новых устройств также блокируется, чтобы
  предотвратить случайную потерю существующих данных.
- **Rate-limiting отправки**: Не более 10 WOL-пакетов в минуту (rolling window).
  Счётчик сохраняется на диск и в Flet client_storage.
- **Сеть**: Пакеты отправляются только в локальную сеть (UDP broadcast,
  адрес `255.255.255.255`), не передаются через интернет. Таймаут сокета 10s.
- **Android Auto Backup**: Отключён (`allowBackup=false`) для предотвращения
  несанкционированной выгрузки данных в облако. Добавлены правила
  `dataExtractionRules`, исключающие все данные приложения из бэкапа.
- **MAC-валидация**: Все вводимые MAC-адреса проверяются регулярным выражением
  перед отправкой. Валидация debounced (100ms после последнего ввода).
  Пустые MAC-адреса отклоняются на уровне протокола.
- **Валидация порта**: Порт проверяется на диапазон 1–65535 (пустое поле → 9).
- **Обработка ошибок**: Все сетевые ошибки обрабатываются с выводом сообщения
  пользователю через SnackBar. Unhandled exceptions записываются в crash.log
  через `sys.excepthook` (исходный хук сохраняется и вызывается после записи).

### Модель угроз

Приложение ориентировано на защиту от **случайного** доступа к данным, а не от
целенаправленного злоумышленника с доступом к файловой системе устройства:

- Ключ шифрования выводится из HWID (SHA-256 от MachineGUID / machine-id /
  hostname) и соли. HWID **не является секретом** и в ряде случаев восстановим.
- На desktop и в текущей Android/iOS-сборке и соль, и HWID хранятся в открытом
  виде рядом с зашифрованным файлом устройств. Поэтому шифрование не защищает
  данные от того, кто читает каталог приложения.
- Настоящая аппаратная защита (Android Keystore / iOS Keychain) и/или
  пользовательский пароль — предмет будущих версий.

## Лицензия

- **Исходный код**: GNU General Public License v3.0 (см. `COPYING`)
- **Бинарный дистрибутив**: Лицензионное соглашение (см. `LICENSE`)

## Юридическая информация

- [Политика конфиденциальности](https://intelout.ru/legal/PRIVACY_POLICY.html)
- [Лицензионное соглашение](https://intelout.ru/legal/LICENSE.html)
- [Пользовательское соглашение](https://intelout.ru/legal/USER_AGREEMENT.html)
- [Уведомление РКН](docs/legal/ROSKOMNADZOR.md)
- Контакт по ПД: [privacy@intelout.ru](mailto:privacy@intelout.ru)