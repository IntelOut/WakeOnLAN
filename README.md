# WakeOnLAN

Мобильное приложение для отправки Wake-on-LAN magic-пакетов через UDP broadcast.
Сохранение устройств в AES-256-GCM зашифрованном JSON, Material 3, тёмная тема.

[![Test](https://github.com/IntelOut/Wol_apk/actions/workflows/test.yml/badge.svg)](https://github.com/IntelOut/Wol_apk/actions/workflows/test.yml)

***REMOVED***

## Функции

- Отправка WOL magic packet по UDP broadcast
- Сохранение нескольких устройств с именем и per-device IP/порт
- Шифрование данных устройств AES-256-GCM (ключ от HWID + random salt)
- Автоформатирование и валидация MAC-адреса
- Редактирование и удаление сохранённых устройств
- Material 3, тёмная тема, accent #073B7E
- ProgressRing при отправке, SnackBar с результатом
- Асинхронная отправка с таймаутом 10с
- Crash-log: перехват и просмотр ошибок через long-press на иконке

***REMOVED***

## Структура проекта

***REMOVED***
main.py                  # Точка входа
wol_app/
  __init__.py
  config.py              # Версия
  crash.py               # Crash-log: перехват и просмотр
  crypto.py              # AES-256-GCM шифрование (ключ от HWID + соль)
  models.py              # Device dataclass
  protocol.py            # MAC-валидация, magic packet, отправка
  storage.py             # Зашифрованное JSON-сохранение устройств
  strings.py             # EN-строки
  ui/
    __init__.py           # Re-export WolApp
    app.py                # WolApp — основной класс UI (с докстрингами)
    widgets.py            # Виджеты (карточка устройства)
assets/
  icon.png               # Иконка 1024×1024
  icon256.png             # Иконка 256×256
  icon.ico                # ICO (для desktop, если нужно)
  feature_graphic.png     # Графика для Google Play (1024×500)
screenshots/
  Screenshot1.png         # Скриншоты приложения
  Screenshot2.png
  Screenshot3.png
tests/
  conftest.py             # Фикстура patched_storage
  test_crypto.py          # AES-256-GCM шифрование и дешифрование
  test_protocol.py        # MAC, normalize, send
  test_storage.py         # Device model + encrypted I/O
  test_ui.py              # WolApp controller
  test_integration.py     # Межслойные тесты
  test_e2e.py             # Smoke-тесты виджетов
***REMOVED***

***REMOVED***

***REMOVED*** APK

***REMOVED***
pip install -r requirements.txt
flet build apk --project-name WakeOnLAN \
  --build-version 0.2.0 \
***REMOVED***
***REMOVED***
***REMOVED***

APK появится в `build/apk/`.

> **Примечание**: WOL использует UDP broadcast. На Android 9+ может потребоваться
> `--android-manifest-changes` для добавления `android:usesCleartextTraffic="true"`
> в `AndroidManifest.xml`:
> ***REMOVED***
> flet build apk --android-manifest-changes '<?xml version="1.0" encoding="utf-8"?><manifest xmlns:android="http://schemas.android.com/apk/res/android"><application android:usesCleartextTraffic="true"/></manifest>'
> ***REMOVED***

***REMOVED***

***REMOVED***

***REMOVED***
***REMOVED***

***REMOVED***
git tag v0.2.0
git push origin v0.2.0
***REMOVED***

***REMOVED***

## Тестирование

***REMOVED***
pip install -r requirements-dev.txt
PYTHONPATH=. pytest tests/ --cov=wol_app -v
***REMOVED***

***REMOVED***

## Безопасность

- **Шифрование данных**: MAC-адреса и имена устройств шифруются AES-256-GCM
  перед записью на диск. Ключ выводится из HWID устройства (MAC, hostname,
  platform, machine, processor) + случайной 32-байтовой соли через
  PBKDF2-HMAC-SHA256 (100k итераций). Без физического доступа к устройству
  прочитать сохранённые данные невозможно.
- **Сеть**: Пакеты отправляются только в локальную сеть (UDP broadcast),
  не передаются через интернет.
- **MAC-валидация**: Все вводимые MAC-адреса проверяются регулярным выражением
  перед отправкой.
- **Обработка ошибок**: Все сетевые ошибки обрабатываются с выводом сообщения
  пользователю.
