# WakeOnLAN

Мобильное приложение для отправки Wake-on-LAN magic-пакетов через UDP broadcast.
Сохранение устройств в JSON, Material 3, тёмная тема.

[![Test](https://github.com/IntelOut/Wol_apk/actions/workflows/test.yml/badge.svg)](https://github.com/IntelOut/Wol_apk/actions/workflows/test.yml)

***REMOVED***

## Функции

- Отправка WOL magic packet по UDP broadcast
- Сохранение нескольких устройств с именем и per-device IP/порт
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
  models.py              # Device dataclass
  protocol.py            # MAC-валидация, magic packet, отправка
  storage.py             # JSON-сохранение устройств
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
  test_protocol.py        # MAC, normalize, send
  test_storage.py         # Device model + JSON I/O
  test_ui.py              # WolApp controller
  test_integration.py     # Межслойные тесты
  test_e2e.py             # Smoke-тесты виджетов
***REMOVED***

***REMOVED***

***REMOVED*** APK

***REMOVED***
pip install flet
flet build apk --project-name WakeOnLAN \
  --build-version 0.1.2 \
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
git tag v0.1.2
git push origin v0.1.2
***REMOVED***

***REMOVED***

## Тестирование

***REMOVED***
pip install -r requirements-dev.txt
PYTHONPATH=. pytest tests/ --cov=wol_app -v
***REMOVED***

***REMOVED***

## Google Play

### Размещение в Google Play Console

| Поле | Значение |
|***REMOVED***|***REMOVED***|
| **App name / Title** | `WakeOnLAN` (≤30 символов) |
| **Short description** (≤80) | `Wake devices on your local network with one tap` |
| **Full description** | См. ниже |
| **Category** | `Tools` |
| **Tags** | `Wake-on-LAN`, `WOL`, `Network Tools` |

### Full description (English)

> WakeOnLAN is a simple utility to wake up devices on your local network
> using the Wake-on-LAN protocol.
>
> Features:
> - Send WOL magic packets with one tap
> - Save your devices with custom names, IP addresses and ports
> - MAC address auto-formatting and validation
> - Material 3 dark theme
> - Edit or delete saved devices
>
> WakeOnLAN works by sending UDP broadcast packets on your local network.
> The target device must support Wake-on-LAN and be connected to the same
> local network.

### Legal Documents

- [LICENSE](LICENSE) — Лицензионное соглашение / License Agreement (bilingual EN/RU)
- [PRIVACY_POLICY.md](PRIVACY_POLICY.md) — Политика конфиденциальности / Privacy Policy (bilingual EN/RU)
- [USER_AGREEMENT.md](USER_AGREEMENT.md) — Link to License Agreement

### Data Safety (Google Play Console)

При заполнении раздела **Data Safety** укажите:

| Вопрос | Ответ |
|***REMOVED***|***REMOVED***|
| Does your app collect or share any personal data? | **No** |
| Is all data encrypted in transit? | **Not applicable** — UDP broadcast, local network only |
| Can users request data deletion? | **Yes** — data is stored locally, user can delete devices or clear app data |

### Permissions

- `INTERNET` — требуется для UDP-сокетов (WOL magic packet)
- `ACCESS_NETWORK_STATE` — добавляется Flet автоматически, не используется

Permissions добавляются автоматически Flet при сборке APK.

### Content Rating

- **Rating**: Everyone (Для всех)
- **Category**: Utility / Tools

### Screenshots

- Формат: 9:16 portrait
- Количество: 2–8 штук
- Актуальные скриншоты: `screenshots/`

### Feature Graphic

`assets/feature_graphic.png` (1024×500)

### App Icon

`assets/icon.png` (1024×1024) — автоматически используется Flet как adaptive icon foreground.

***REMOVED***

## Безопасность

- **Локальное хранение**: MAC-адреса и имена устройств хранятся в plain JSON
  в private-директории приложения. Это соответствует стандартной практике для
  WOL-утилит — MAC-адреса не являются секретами (они видны в сети).
- **Сеть**: Пакеты отправляются только в локальную сеть (UDP broadcast),
  не передаются через интернет.
- **MAC-валидация**: Все вводимые MAC-адреса проверяются регулярным выражением
  перед отправкой.
- **Обработка ошибок**: Все сетевые ошибки обрабатываются с выводом сообщения
  пользователю.
