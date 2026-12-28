# WakeOnLAN

Мобильное приложение для отправки Wake-on-LAN magic-пакетов через UDP broadcast.
Сохранение устройств в AES-256-GCM зашифрованном JSON, Material 3, тёмная тема.

[![Test](https://github.com/IntelOut/WakeOnLAN/actions/workflows/test.yml/badge.svg)](https://github.com/IntelOut/WakeOnLAN/actions/workflows/test.yml)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue?logo=python)](https://python.org)
[![Flet](https://img.shields.io/badge/flet-%E2%89%A51.1.4-2ea44f)](https://flet.dev)

## Сайт проекта

Лендинг и юридические документы публикуются через GitHub Pages:
[intelout.github.io/WakeOnLAN](https://intelout.github.io/WakeOnLAN/).
Workflow `.github/workflows/pages.yml` обновляет сайт при изменениях его файлов
в `main` или запускается вручную из GitHub Actions. Перед первым запуском в
настройках репозитория выберите `Settings → Pages → Source: GitHub Actions`.

## Функции

- Отправка WOL magic packet по UDP broadcast
- Сохранение нескольких устройств с именем и per-device портом (1–65535)
- Шифрование данных устройств AES-256-GCM (ключ от стабильного HWID + random salt, PBKDF2 100k)
- Хранение ключевого материала через Android Keystore / iOS Keychain с файловым fallback (`<data_dir>/.keystore/`); аппаратная защита не подтверждается автоматически.
- Индикатор выполнения при отправке
- Асинхронная загрузка списка устройств (PBKDF2 в thread executor, не блокирует UI)
- Rate-limiting WOL: не более 10 UDP-пакетов за скользящие 60 секунд; один вызов резервирует 3 пакета.
- Rate-limiting дешифрования (5 ошибок → 60s блокировка) с персистентностью в файл или Flet client_storage (один активный бэкенд)
- Опциональное шифрование соли/HWID пользовательским паролем (`WOL_PASSPHRASE`, PBKDF2 100k) на любой платформе
- Автоформатирование и debounced-валидация MAC-адреса
- Редактирование и удаление сохранённых устройств (с диалогом подтверждения)
- Долгое нажатие на карточке — копирование MAC в буфер обмена
- Пробуждение устройства из списка одним нажатием
- Тактильный отклик (vibration) на мобильных платформах при отправке
- Material 3, тёмная тема, переключатель темы DARK/LIGHT
- ProgressRing при отправке, SnackBar с результатом всех операций
- Асинхронная отправка с таймаутом 10с
- Crash-log: перехват и просмотр ошибок через long-press на иконке, очистка из диалога
- Первый запуск требует отдельных, изначально пустых подтверждений соглашений и локальной обработки данных; отказ не сохраняется как согласие
- Диалог первого запуска адаптируется к высоте экрана и прокручивается, если текст не помещается
- Заголовок приложения остаётся в одну строку на узких экранах
- Отзыв согласия на обработку ПД с удалением принадлежащих приложению данных и сообщением о частичной ошибке очистки
- Отображение версии приложения в хэдере под подзаголовком
- Локализация: английский + русский (автоопределение + ручной переключатель)
- Десктопная иконка окна, адаптивные иконки для Android
- SCHEMA_VERSION как AAD в AES-GCM (защита от downgrade-атак)

## Структура проекта

```
main.py                  # Точка входа — инициализация Flet, тема, storage backend, consent flow
wol_app/
├── __init__.py           # Re-export VERSION
├── _version.py           # Build-time штамп версии (генерируется tools/write_version.py)
├── config.py             # Версия: 3-tier (_version.py → importlib.metadata → fallback)
├── consent.py            # Согласие на обработку ПД: хранение, проверка, отзыв
├── crash.py              # Crash-log: перехват (sys.excepthook) и просмотр
├── crypto.py             # AES-256-GCM шифрование (ключ от HWID + соль, PBKDF2 100k)
├── hwid.py               # Стабильный HWID (платформозависимый сбор, SHA-256, кэш в Keystore)
├── keystore.py           # Абстракция KeyStore: Android Keystore / iOS Keychain + file fallback
├── lottie.py             # Вспомогательные анимации (не подключены к основному UI)
├── models.py             # Device dataclass (ip deprecated, port default 9)
├── paths.py              # Централизованное разрешение data_dir (3-tier, с кэшем)
├── protocol.py           # MAC-валидация, normalize, magic packet, async отправка
├── ratelimit.py          # Rate-limiting WOL-пакетов (rolling window, единый активный бэкенд)
├── security.py           # Rate-limiting дешифрования (файл или pluggable storage)
├── storage.py            # Зашифрованное AES-256-GCM JSON-сохранение устройств
├── strings.py            # EN + RU локализация с автоопределением и ручным переключателем
├── py.typed              # PEP 561 маркер типов
└── ui/
    ├── __init__.py       # Re-export WolApp
    ├── app.py            # WolApp — контроллер UI (форма + список устройств)
    └── widgets.py        # Виджеты (карточка устройства)
pyproject.toml             # Метаданные проекта, ruff, mypy, pytest конфиг
requirements.txt           # Runtime-зависимости (flet, cryptography)
requirements-dev.txt       # Dev-зависимости (pytest, ruff, mypy, pylint, hypothesis)
CHANGELOG.md               # История изменений
.pylintrc                  # Pylint конфиг
.pre-commit-config.yaml    # Pre-commit хуки (ruff, mypy, pylint, pytest)
COPYING                    # Полный текст GNU GPL v3
LICENSE                    # Лицензионное соглашение (EULA + GPL v3 reference)
PRIVACY_POLICY.md          # Политика конфиденциальности (двуязычная, 152-ФЗ)
USER_AGREEMENT.md          # Пользовательское соглашение
assets/
├── project.png            # Иконка приложения 512×512
├── icon.png               # Копия project.png
├── icon_android.png       # Android adaptive foreground без дополнительного уменьшения
├── feature_graphic.png    # Промо-графика (1344×768)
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
├── deploy-legal.yml       # FTP-публикация юридических HTML при изменении
├── validate-legal.yml     # Проверка HTML и ключевых формулировок
├── build-ios.yml          # Сборка iOS (manual dispatch)
└── release-android.yml    # Сборка APK + GitHub Release
docs/legal/
└── ROSKOMNADZOR.md        # Обоснование уведомления РКН (ст. 22 152-ФЗ)
tests/
├── conftest.py            # Фикстура patched_storage (tempdir + env var)
├── test_bench.py          # Бенчмарк derive_key() (PBKDF2, <5s)
├── test_config.py         # Версия приложения (формат X.Y.Z)
├── test_consent.py        # Хранение и отзыв согласия
├── test_consent_flow.py   # Первый запуск: отказ/принятие/ошибки записи
├── test_crash.py          # Crash-log read/clear (15)
├── test_crypto.py         # AES-256-GCM шифрование, salt, key derivation (20)
├── test_hwid.py           # HWID кэширование, seed, платформенные mock-тесты (39)
├── test_integration.py    # Межслойные тесты (storage + protocol) (3)
├── test_keystore.py       # KeyStore abstraction (file fallback, platform backends) (49)
├── test_paths.py          # Разрешение data_dir (env, создание, кэш) (7)
├── test_property.py       # Property-based тесты (hypothesis: crypto, MAC, Device) (5)
├── test_protocol.py       # MAC-валидация, normalize, send_wol (19)
├── test_ratelimit.py      # Rate-limiting WOL-пакетов (13)
├── test_screenshots.py    # Smoke-тесты генерации скриншотов (8)
├── test_security.py       # Rate-limiting дешифрования (21)
├── test_storage.py        # Device model + encrypted I/O (включая rate-limiting) (24)
├── test_strings.py        # Локализация + _detect_locale (26)
├── test_ui.py             # WolApp controller (29 тестов с mocked Flet page)
└── test_widgets.py        # Smoke-тесты виджетов (2)
tools/
├── make_screenshots.py    # Генерация скриншотов для сторов
└── write_version.py       # Запись версии в wol_app/_version.py
```

## Установка и сборка

Текущая версия приложения: **0.8.2**. Краткая история изменений приведена в
[CHANGELOG.md](CHANGELOG.md).

# Установка зависимостей
pip install -r requirements.txt

# Android APK
flet build apk --project WakeOnLAN \
  --build-version 0.8.2 \
  --bundle-id com.intelout.wakeonlan

# Android AAB
flet build aab --project WakeOnLAN \
  --build-version 0.8.2 \
  --bundle-id com.intelout.wakeonlan

# Windows desktop
flet build windows --project WakeOnLAN \
  --build-version 0.8.2

APK появится в `build/apk/`, AAB в `build/aab/`, Windows exe в `build/windows/`.

Скриншоты интерфейса находятся в [`screenshots/`](screenshots/); пересоздать их
можно командой `python tools/make_screenshots.py`.

### GitHub Actions

Сборка через CI (требуются секреты репозитория):

- `ANDROID_KEYSTORE_BASE64` — keystore в base64
- `ANDROID_KEYSTORE_PASSWORD` — пароль keystore
- `ANDROID_KEY_ALIAS` — псевдоним ключа
- `ANDROID_KEY_PASSWORD` — пароль ключа
- `FTP_SERVER` — hostname FTP/FTPS сервера сайта (без схемы и пути)
- `FTP_USERNAME` — FTP user
- `FTP_PASSWORD` — FTP password
- `FTP_REMOTE_DIR` — удалённый каталог сайта, например `/public_html/legal/`

# AAB (manual dispatch)
gh workflow run build-aab.yml -f version=0.8.2 -f build_number=1

# APK + GitHub Release (по тегу)
git tag v0.8.2-android
git push origin v0.8.2-android

# Legal pages are deployed from main when their HTML files change.
# Configure the four FTP_* GitHub Actions secrets listed above.

### First-launch consent

Before the main UI starts, the user must separately check two unchecked boxes:
acceptance of the User and License Agreements, and consent to local data
processing. The app records acceptance only after both checks and a successful
durable write of the consent marker. Decline, dialog dismissal, or a marker-write
failure does not start the app or configure the optional passphrase. Withdrawal
removes the consent marker and attempts to clear app-owned local data; a cleanup
failure is reported and the app returns to the consent screen rather than
continuing with consent revoked.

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

### Согласие при первом запуске

До запуска основного интерфейса пользователь отдельно отмечает два пустых по
умолчанию пункта: принятие пользовательского и лицензионного соглашений и
согласие на локальную обработку данных по политике конфиденциальности.
Маркетинговое согласие не запрашивается, так как маркетинга в приложении нет.
Кнопка «Принять» не продолжает без обеих отметок. Отказ, системное закрытие
диалога и ошибка сохранения маркера не запускают приложение; парольная защита
ключей также не инициализируется до принятия. Отзыв согласия удаляет маркер и
запускает очистку принадлежащих приложению данных; при частичной ошибке
пользователь уведомляется и возвращается к экрану согласия.

- **Шифрование данных**: MAC-адреса и имена устройств шифруются AES-256-GCM
  перед записью на диск. Ключ выводится из стабильного HWID (зависит от платформы:
  Windows MachineGUID, macOS IOPlatformUUID, Linux machine-id, Android ID,
  iOS identifierForVendor) + случайной 32-байтовой соли через
  PBKDF2-HMAC-SHA256 (100k итераций). Производный ключ кэшируется в памяти
  на 1 час (см. «Кэш ключа»).
- **Keystore**: Ключевой материал (соль, HWID) хранится через платформенный
  бэкенд: Android KeyStore (pyjnius, AES/GCM) и iOS Keychain (Security API) на
  соответствующих платформах. На desktop и при недоступности платформенного
  модуля используется app-private каталог `<data_dir>/.keystore/` (base64 JSON)
  с предупреждением о downgrade. `KeyStore.is_hardware_backed()` возвращает
  `True` только при подтвержденной аппаратной защите; сейчас она не проверяется,
  поэтому метод возвращает `False`.
- **Downgrade-защита (AAD)**: Начиная с v0.5.0 схема (`SCHEMA_VERSION = b"\x01"`)
  встраивается как Additional Authenticated Data (AAD) в AES-GCM. Старые
  ciphertext-ы (v0.2–v0.4) автоматически читаются через fallback без AAD.
- **Резервная копия соли**: Помимо основной записи соли (`salt`) в Keystore
  создаётся резервная копия (`salt.backup`). Если основная запись отсутствует
  или повреждена, используется резервная.
- **Резервная копия HWID**: Аналогично соли — HWID кэшируется в Keystore
  с резервной копией (`hwid` / `hwid.backup`). Если обе записи удалены, HWID
  перевычисляется заново (существующие данные становятся недешифруемыми).
- **Кэш ключа**: Производный AES-256 ключ кэшируется в памяти на 1 час
  (TTL) с `threading.Lock` для потокобезопасности. LRU-эвикция (max 32 записи).
- **Rate-limiting дешифрования**: После 5 последовательных неудачных попыток
  дешифрования (например, из-за смены HWID) дальнейшие попытки блокируются
  на 60 секунд. Счётчик сохраняется в файл или в Flet `client_storage`
  (один активный бэкенд; сохранность после переустановки зависит от платформы).
  Сохранение новых устройств также блокируется, чтобы
  предотвратить случайную потерю существующих данных.
- **Rate-limiting отправки**: Не более 10 попыток отправки UDP-пакетов за скользящие 60 секунд. Один вызов отправляет 3 пакета и атомарно резервирует 3 места до отправки. Ошибки и отмена не возвращают резерв, поскольку часть пакетов уже могла уйти. Поэтому в пустом окне разрешены 3 вызова; оставшегося одного места недостаточно для следующего вызова. Синхронизация действует в пределах процесса.
  Счётчик сохраняется в один активный бэкенд — файл на диске или Flet
  `client_storage` (при заданном backend файл не используется).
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

### Публикация юридических страниц

Изменения в `assets/PRIVACY_POLICY.html`, `assets/USER_AGREEMENT.html` или
`assets/LICENSE.html`, попавшие в `main`, автоматически запускают workflow
`.github/workflows/deploy-legal.yml`. Он загружает только эти три HTML-файла
по FTPS в каталог, заданный секретом `FTP_REMOTE_DIR`. Workflow можно запустить
вручную через GitHub Actions. Не задавайте FTP-пароли в файлах репозитория.

### Модель угроз

Приложение ориентировано на защиту от **случайного** доступа к данным, а не от
целенаправленного злоумышленника с доступом к файловой системе устройства:

- Ключ шифрования выводится из HWID (SHA-256 от MachineGUID / machine-id /
  hostname) и соли. HWID **не является секретом** и в ряде случаев восстановим.
- На desktop и при недоступности платформенного модуля (pyjnius/rubicon-objc)
  и соль, и HWID хранятся в открытом виде рядом с зашифрованным файлом
  устройств, поэтому шифрование не защищает данные от того, кто читает каталог
  приложения.
- Android Keystore / iOS Keychain не гарантируют аппаратную защиту.
  При недоступности платформенного API используется файловый
  fallback. Дополнительный слой от пользовательского пароля (`WOL_PASSPHRASE`)
  доступен на любой платформе.

## Лицензия

- **Исходный код**: GNU General Public License v3.0 (см. `COPYING`)
- **Бинарный дистрибутив**: Лицензионное соглашение (см. `LICENSE`)

## Юридическая информация

- [Политика конфиденциальности](https://intelout.ru/legal/PRIVACY_POLICY.html)
- [Лицензионное соглашение](https://intelout.ru/legal/LICENSE.html)
- [Пользовательское соглашение](https://intelout.ru/legal/USER_AGREEMENT.html)
- [Уведомление РКН](docs/legal/ROSKOMNADZOR.md)
- Контакт по ПД: [privacy@intelout.ru](mailto:privacy@intelout.ru)
