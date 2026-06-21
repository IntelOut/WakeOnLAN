# WakeOnLAN

Мобильное приложение для отправки Wake-on-LAN magic-пакетов через UDP broadcast.
Сохранение устройств в AES-256-GCM зашифрованном JSON, Material 3, тёмная тема.

[![Test](https://github.com/IntelOut/WakeOnLAN/actions/workflows/test.yml/badge.svg)](https://github.com/IntelOut/WakeOnLAN/actions/workflows/test.yml)
[![Build Android](https://github.com/IntelOut/WakeOnLAN/actions/workflows/release-android.yml/badge.svg)](https://github.com/IntelOut/WakeOnLAN/actions/workflows/release-android.yml)
[![Python](https://img.shields.io/badge/python-3.12%2B-blue?logo=python)](https://python.org)
[![Flet](https://img.shields.io/badge/flet-%E2%89%A50.85.2-2ea44f)](https://flet.dev)

---

## Функции

- Отправка WOL magic packet по UDP broadcast
- Сохранение нескольких устройств с именем и per-device портом
- Шифрование данных устройств AES-256-GCM (ключ от стабильного HWID + random salt)
- Автоформатирование и валидация MAC-адреса
- Редактирование и удаление сохранённых устройств
- Долгое нажатие на карточке — копирование MAC в буфер обмена
- Материал 3, тёмная тема, переключатель темы DARK/LIGHT
- ProgressRing при отправке, SnackBar с результатом
- Асинхронная отправка с таймаутом 10с
- Crash-log: перехват и просмотр ошибок через long-press на иконке
- Отображение версии приложения в хэдере под подзаголовком
- Rate-limiting дешифрования (5 ошибок → 60s блокировка)
- Локализация: английский + русский (автоопределение + ручной переключатель)
- Иконка окна для desktop-сборок

---

## Структура проекта

```
main.py                  # Точка входа
wol_app/
  __init__.py
  config.py              # Версия (читается из pyproject.toml)
  crash.py               # Crash-log: перехват и просмотр
  crypto.py              # AES-256-GCM шифрование (ключ от HWID + соль)
  hwid.py                # Стабильный HWID (платформозависимый, кэшируется)
  models.py              # Device dataclass (ip deprecated)
  paths.py               # Централизованное разрешение data_dir (с кэшем)
  protocol.py            # MAC-валидация, magic packet, отправка
  security.py            # Rate-limiting дешифрования (с pluggable storage)
  storage.py             # Зашифрованное JSON-сохранение устройств
  strings.py             # EN + RU строки с автоопределением и переключателем локали
  py.typed               # PEP 561 маркер типов
  ui/
    __init__.py           # Re-export WolApp
    app.py                # WolApp — основной класс UI (MAC + Port)
    widgets.py            # Виджеты (карточка устройства)
.pylintrc                # Pylint конфиг
assets/
  project.png            # Иконка приложения 512×512 (скруглённые углы, прозрачный фон)
  icon.png               # Копия project.png
  icon.ico               # Иконка окна для Windows desktop
  feature_graphic.png     # Графика для Google Play (1024×500)
  icon256.png            # Иконка 256×256
tests/
  conftest.py             # Фикстура patched_storage
  test_bench.py           # Бенчмарк derive_key()
  test_config.py          # Версия приложения
  test_crash.py           # Crash-log read/clear
  test_crypto.py          # AES-256-GCM шифрование и дешифрование, HWID
  test_hwid.py            # HWID кэширование, seed, mock-тесты платформ
  test_integration.py     # Межслойные тесты
  test_paths.py           # Разрешение data_dir
  test_property.py        # Property-based тесты (hypothesis)
  test_protocol.py        # MAC, normalize, send
  test_storage.py         # Device model + encrypted I/O (включая rate-limiting)
  test_strings.py         # Локализация + _detect_locale
  test_ui.py              # WolApp controller
  test_widgets.py         # Smoke-тесты виджетов
```

---

## Сборка

```bash
pip install -r requirements.txt

# Android APK
flet build apk --project-name WakeOnLAN \
  --build-version 0.4.1 \
  --build-number 1 \
  --org com.intelout.wol

# Windows desktop (exe)
flet build windows --project-name WakeOnLAN \
  --build-version 0.4.1 \
  --build-number 1 \
  --company com.intelout.wol \
  --icon assets/icon.ico
```

APK появится в `build/apk/`, Windows exe в `build/windows/`.

---

## Автоматические сборки и релизы

При пуше тега `v<version>` GitHub Actions собирает APK
и создаёт GitHub Release.

```bash
git tag v0.4.1
git push origin v0.4.1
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
- **Резервная копия соли**: Помимо основного файла `.salt` создаётся резервная
  копия `.salt.backup`. Если основной файл удалён, резервная копия
  восстанавливается автоматически.
- **Rate-limiting дешифрования**: После 5 последовательных неудачных попыток
  дешифрования (например, из-за смены HWID) дальнейшие попытки блокируются
  на 60 секунд. Счётчик сохраняется на диск (или в Flet `client_storage`).
  Сохранение новых устройств также блокируется, чтобы
  предотвратить случайную потерю существующих данных.
- **Сеть**: Пакеты отправляются только в локальную сеть (UDP broadcast),
  не передаются через интернет.
- **MAC-валидация**: Все вводимые MAC-адреса проверяются регулярным выражением
  перед отправкой. Пустые MAC-адреса отклоняются на уровне протокола.
- **Обработка ошибок**: Все сетевые ошибки обрабатываются с выводом сообщения
  пользователю. Unhandled exceptions записываются в crash.log.
- **Логирование**: Структурированное логирование через `logging` модуль.
