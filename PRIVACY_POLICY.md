# Политика конфиденциальности / Privacy Policy

**Обновлено / Last updated: 4 декабря 2026 г.**

***REMOVED***

## Русский

**WakeOnLAN** — утилита для локальной сети. Оператор не собирает, не получает и не передаёт персональные данные пользователей. Все данные пользователя остаются на его устройстве.

### Оператор

Оператор — **IntelOut**, разработчик WakeOnLAN. Контактные данные указаны в карточке приложения в магазине.

### Данные, хранящиеся на устройстве

Приложение может хранить локально:

- имена устройств, MAC-адреса и порты, введённые пользователем;
- зашифрованный файл `devices.json`;
- случайную соль (`.salt`) и аппаратный идентификатор устройства (`.hwid`), включая резервные копии;
- счётчики rate-limit для расшифровки и отправки Wake-on-LAN;
- локальный crash-лог (`crash.log`).

Аппаратный идентификатор — это SHA-256 хеш, производный от технических идентификаторов платформы, которые могут включать Android ID, machine ID, hostname, название платформы и нерандомизированный MAC-адрес, если он доступен. Он используется только для вывода локального ключа шифрования AES-256 и не передаётся за пределы устройства.

### Сеть и разрешения

- Приложение отправляет только Wake-on-LAN magic-пакеты через UDP broadcast в локальной сети (`255.255.255.255`).
- Приложение не передаёт данные на внешние серверы, в аналитические сервисы, рекламные сети или сервисы краш-репортинга.
- Разрешения Android: `INTERNET` для UDP broadcast и `VIBRATE` для тактильного отклика. Разрешение `ACCESS_NETWORK_STATE` не запрашивается.

### Резервное копирование и хранение

Android Auto Backup отключён в манифесте приложения (`android:allowBackup="false"`), поэтому данные приложения не копируются в Google Drive. Данные хранятся на устройстве до удаления отдельных устройств, выполнения **«Сброс всех данных»** или удаления приложения. **«Сброс всех данных»** удаляет сохранённые устройства, соль, идентификатор устройства, crash-лог и счётчики; восстановить устройства после сброса нельзя.

### Трансграничная передача

Оператор не осуществляет трансграничную передачу персональных данных. Размещение исходного кода и настоящей Политики на GitHub является публикацией документов проекта и не связано с обработкой персональных данных пользователей.

### Правовые основания и согласие

Настоящая Политика носит информационный характер. Если Оператор введёт обработку, требующую согласия по применимому законодательству, согласие будет запрошено отдельно. Сам по себе факт использования приложения не считается согласием на обработку, не описанную в настоящей Политике. Если Оператор начнёт использовать внешние каналы поддержки или сервисы, обрабатывающие персональные данные, Политика будет обновлена, а при необходимости будет подано уведомление в Роскомнадзор.

### Права пользователя

Пользователь может удалить все локальные данные через **«Сброс всех данных»** или удалив приложение. Вопросы по настоящей Политике и запросы, касающиеся персональных данных, можно направить по контактным данным в карточке приложения в магазине. Оператор отвечает в сроки, установленные законодательством.

См. также: [Лицензионное соглашение](LICENSE) | [Пользовательское соглашение](USER_AGREEMENT.md)

***REMOVED***

## English

**WakeOnLAN** is a local-network utility. The Operator does not collect, receive, or transmit users' personal data. All user data stays on the user's device.

### Operator

The Operator is **IntelOut**, the developer of WakeOnLAN. Contact details are specified in the app store listing.

### Data stored on the device

The app may store the following data locally:

- device names, MAC addresses and ports entered by the user;
- an encrypted `devices.json` file;
- a random salt (`.salt`) and a device-bound hardware identifier (`.hwid`), including backup copies;
- decryption and Wake-on-LAN rate-limit counters;
- a local crash log (`crash.log`).

The device-bound identifier is a SHA-256 hash derived from platform technical identifiers, which may include the Android ID, machine ID, hostname, platform name and a non-randomized MAC address when available. It is used only to derive the local AES-256 encryption key. It is not transmitted off the device.

### Network and permissions

- The app sends only Wake-on-LAN magic packets via UDP broadcast on the local network (`255.255.255.255`).
- The app does not send data to external servers, analytics services, advertising networks or crash-reporting services.
- Android permissions: `INTERNET` for UDP broadcast and `VIBRATE` for optional haptic feedback. The app does not request `ACCESS_NETWORK_STATE`.

### Backup and retention

Android Auto Backup is disabled in the app manifest (`android:allowBackup="false"`), so app data is not copied to Google Drive. Data is kept on the device until the user deletes individual devices, performs **Reset all data**, or uninstalls the app. **Reset all data** deletes saved devices, the salt, the device identifier, the crash log and rate-limit counters; saved devices cannot be recovered after the reset.

### Cross-border transfer

The Operator does not carry out cross-border transfer of personal data. Hosting the source code and this Policy on GitHub is publication of project documents and does not involve users' personal data.

### Legal basis and consent

This Policy is informational. If the Operator introduces processing that requires consent under applicable law, separate consent will be requested. Merely using the app is not treated as consent to processing not described in this Policy. If the Operator starts using external support channels or services that process personal data, this Policy will be updated and, where required, a notification will be submitted to Roskomnadzor.

### User rights

The user can delete all local data using **Reset all data** or by uninstalling the app. Questions about this Policy and requests concerning personal data can be sent using the contact details in the app store listing. The Operator responds within the time limits established by law.

See also: [License Agreement](LICENSE) | [User Agreement](USER_AGREEMENT.md)
