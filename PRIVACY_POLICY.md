# Политика конфиденциальности / Privacy Policy

**Последнее обновление / Last updated: 27 декабря 2026 г.**

---

## Русский

### 1. Общие положения

Настоящая Политика конфиденциальности (далее — «Политика») определяет порядок обработки персональных данных (далее — «ПД») пользователей мобильного приложения **WakeOnLAN** (далее — «Приложение») и действует в отношении всей информации, которую оператор может получить о Пользователе.

Использование Приложения означает безоговорочное согласие Пользователя с настоящей Политикой (п. 1 ч. 1 ст. 6 Федерального закона от 27.07.2006 № 152-ФЗ «О персональных данных»). В случае несогласия с условиями Политики Пользователь должен прекратить использование Приложения.

### 2. Сведения об операторе

| Поле | Значение |
|---|---|
| **Наименование / ФИО** | IntelOut |
| **Юридический адрес** | Российская Федерация (публичная оферта, ст. 437 ГК РФ) |
| **ИНН / ОГРН** | Не применяется (физическое лицо — автор проекта) |
| **Контактный email для вопросов по ПД** | [privacy@intelout.ru](mailto:privacy@intelout.ru) |
| **Репозиторий исходного кода** | [github.com/IntelOut/WakeOnLAN](https://github.com/IntelOut/WakeOnLAN) |
| **GitHub Issues (альтернативный контакт)** | [github.com/IntelOut/WakeOnLAN/issues](https://github.com/IntelOut/WakeOnLAN/issues) |

### 3. Цели обработки персональных данных

Приложение обрабатывает ПД исключительно в следующих целях:

1. **Обеспечение функциональности Приложения** — отправка Wake-on-LAN magic-пакетов по UDP broadcast в локальной сети. Для этого Пользователь может вводить MAC-адреса, имена устройств и номера портов.
2. **Шифрование локальных данных** — для защиты вводимых данных на устройстве используется производный идентификатор устройства (HWID). HWID не передаётся оператору или третьим лицам и не позволяет идентифицировать Пользователя за пределами Приложения.
3. **Предотвращение случайного флуда** — rate-limiting дешифрования и отправки WOL-пакетов (данные исключительно локальные).

**Обработка ПД для иных целей (включая маркетинг, аналитику, рекламу, профилирование) НЕ осуществляется.**

### 4. Правовые основания обработки

Обработка ПД осуществляется на основании:

- п. 1 ч. 1 ст. 6 152-ФЗ — согласие субъекта ПД на обработку его ПД;
- ст. 1286 ГК РФ — лицензионный договор (исполнение договора, стороной которого является субъект ПД);
- п. 2 ч. 1 ст. 6 152-ФЗ — обработка необходима для достижения целей, предусмотренных международным договором Российской Федерации или законом.

### 4.1. Получение согласия в приложении

До запуска основного интерфейса пользователь отдельно подтверждает принятие
пользовательского и лицензионного соглашений и согласие на описанную в этой
Политике локальную обработку данных. Оба пункта изначально не отмечены.
Без обеих отметок приложение не запускает основной интерфейс и не сохраняет
согласие. Маркетинговое согласие не запрашивается: приложение не выполняет
маркетинговую обработку. Отказ или закрытие диалога не считаются согласием.

### 5. Категории субъектов и состав персональных данных

**Категории субъектов:** Пользователи мобильного приложения WakeOnLAN (дееспособные физические лица).

**Категории и состав обрабатываемых данных:**

| Категория | Данные | Характер |
|---|---|---|
| Идентификаторы устройств | MAC-адреса сетевых устройств Пользователя | Вводятся Пользователем добровольно |
| Произвольные имена | Имена для сохранённых устройств | Вводятся Пользователем добровольно |
| Номера портов | UDP порты для отправки WOL-пакетов | Вводятся Пользователем добровольно (по умолчанию 9) |
| Производный идентификатор устройства (HWID) | SHA-256 хеш от комбинации системных идентификаторов | Генерируется автоматически на устройстве, кэшируется локально |
| Случайная соль шифрования | 32 байта | Генерируется автоматически, хранится в Keystore |

**Приложение НЕ обрабатывает:**
- ФИО, дату рождения, паспортные данные;
- Адреса, телефонные номера (кроме произвольных имён устройств);
- Биометрические данные;
- Данные о состоянии здоровья;
- Политические, религиозные и философские убеждения;
- Сведения о судимости;
- Данные платёжных средств;
- Геолокацию;
- Фото-, видео- и аудиоматериалы.

### 6. Порядок и способы обработки

Обработка ПД осуществляется следующими способами:

1. **Локальное хранение в зашифрованном виде** — все данные устройств (MAC-адреса, имена, порты) шифруются алгоритмом AES-256-GCM (ключ = PBKDF2-HMAC-SHA256 от HWID + случайная соль, 100k итераций) перед записью на диск.
2. **Хранение ключевого материала**: используется Android Keystore или iOS Keychain при доступности API. Иначе используется файловое хранилище. Аппаратная защита не гарантируется; без парольного слоя файловое хранилище доступно тому, кто имеет доступ к каталогу.
3. **Сетевое взаимодействие** — Приложение отправляет только UDP broadcast-пакеты в локальную сеть. Данные не передаются на внешние серверы.
4. **Логирование ошибок**: crash-log записывается локально в `crash.log`. Трассировка и текст исключения могут содержать введенные данные или пути; перед передачей проверьте содержимое лога. Лог не отправляется автоматически.

**Автоматизированная обработка** — все ПД обрабатываются исключительно автоматически, без участия человека.

**Трансграничная передача не осуществляется.** Приложение не передаёт ПД на территории иностранных государств, не использует зарубежные серверы или облачные сервисы для обработки или хранения ПД.

### 7. Сроки хранения и порядок уничтожения

| Тип данных | Срок хранения | Порядок уничтожения |
|---|---|---|
| Данные устройств (MAC, имя, порт) | До удаления Пользователем или деинсталляции | Удаляются при удалении устройства из списка или при удалении Приложения; резервные копии зависят от платформы |
| HWID (кэш) | До удаления пользователем или Приложения | Удаляется при отзыве согласия; деинсталляция зависит от платформы |
| Соль шифрования | До удаления пользователем или Приложения | Удаляется при отзыве согласия; деинсталляция зависит от платформы |
| Crash-log | До очистки Пользователем из диалога Приложения или отзыва согласия | Пользователь может очистить лог через UI или отзыв согласия |
| Rate-limit счётчики | До удаления пользователем или Приложения | Удаляются при отзыве согласия |

Фактическое удаление при деинсталляции зависит от платформы: Keychain, резервные копии и desktop-каталоги могут сохраняться. Для очистки используйте отзыв согласия до удаления приложения.

### 8. Права субъекта персональных данных

В соответствии со ст. 14–22 152-ФЗ Пользователь имеет право:

1. **На получение информации** об обработке его ПД (ст. 14 152-ФЗ).
2. **На отзыв согласия** на обработку ПД в любое время (ч. 2 ст. 9 152-ФЗ).
3. **На удаление/уничтожение** своих ПД (ст. 21 152-ФЗ).
4. **На требование уточнения** ПД (ст. 21 152-ФЗ).
5. **На обжалование действий** оператора в уполномоченном органе (ст. 17 152-ФЗ).

**Механизм реализации прав:**

- **Отзыв согласия и удаление данных:** Пользователь может отозвать согласие через встроенную функцию «Отозвать согласие». Приложение удаляет маркер согласия и пытается очистить принадлежащие ему локальные файлы, ключевой материал, счётчики и кэш. Если очистка завершается частично, приложение сообщает об этом, остаётся заблокированным экраном согласия и не продолжает работу без нового согласия. Деинсталляция не гарантирует удаление Keychain/резервных копий на каждой платформе.
- **Удаление отдельных записей:** Пользователь может удалить отдельное устройство из списка через интерфейс Приложения (с подтверждением).
- **Запрос информации:** Для получения информации об обработке ПД Пользователь может обратиться по контактному email [privacy@intelout.ru](mailto:privacy@intelout.ru). Ответ предоставляется в течение 30 дней.

### 9. Производный идентификатор устройства (HWID)

HWID (SHA-256 хеш от комбинации системных идентификаторов) используется **исключительно** для локального шифрования данных устройств. HWID:

- Не передаётся оператору или третьим лицам;
- Не позволяет идентифицировать конкретного пользователя за пределами Приложения;
- Является производным и необратимым (хеш);
- Хранится в платформенном или файловом хранилище; аппаратная защита не гарантируется.

### 10. Трансграничная передача персональных данных

Трансграничная передача ПД **не осуществляется**. Приложение:
- Не использует зарубежные серверы для хранения или обработки ПД;
- Не передаёт ПД на территории иностранных государств;
- Не использует облачные сервисы, расположенные за пределами РФ.

В случае изменения архитектуры Приложения и начала передачи ПД за рубеж, Пользователь будет уведомлен не менее чем за 30 дней до изменений.

### 11. Обработка данных несовершеннолетних

Приложение не предназначено для использования лицами младше 14 лет. Оператор не собирает сознательно ПД несовершеннолетних. Если Оператору станет известно, что ПД несовершеннолетнего были переданы, такие данные будут безвозвратно удалены.

### 12. Crash-лог

При возникновении необработанного исключения Приложение записывает crash-лог в локальный файл `crash.log` (в директории данных Приложения). Лог содержит:

- Время и дату исключения;
- Трассировку стека (имена модулей, строки кода, типы ошибок).

Crash-лог может содержать данные из сообщений исключений. Лог доступен для просмотра и очистки через интерфейс Приложения (долгое нажатие на иконку). Crash-лог не передаётся Оператору автоматически.

### 13. Разрешения Android

| Разрешение | Назначение | Статус |
|---|---|---|
| `INTERNET` | Отправка UDP Wake-on-LAN пакетов | Обязательное |
| `ACCESS_NETWORK_STATE` | Управление сетевым состоянием (добавляется Flet) | Автоматическое |
| `VIBRATE` | Тактильная обратная связь при отправке | Normal (автоматическое) |

### 14. Заключительные положения

Настоящая Политика регулируется законодательством Российской Федерации. Оператор вправе вносить изменения в Политику в одностороннем порядке. Изменения вступают в силу с момента публикации новой версии Политики в репозитории Приложения.

**Актуальная версия Политики всегда доступна по адресу:** [https://intelout.ru/legal/PRIVACY_POLICY.html](https://intelout.ru/legal/PRIVACY_POLICY.html)

**Контакты для вопросов по персональным данным:** [privacy@intelout.ru](mailto:privacy@intelout.ru)

См. также: [Лицензионное соглашение](https://intelout.ru/legal/LICENSE.html) | [Пользовательское соглашение](https://intelout.ru/legal/USER_AGREEMENT.html)

---

## English

### 1. General Provisions

This Privacy Policy (the "Policy") defines the procedures for processing personal data (personal data, "PD") of users of the **WakeOnLAN** mobile application (the "App") and applies to all information that the operator may obtain about the User.

By using the App, the User unconditionally agrees to this Policy (clause 1, part 1, article 6 of Federal Law No. 152-FZ of 27.07.2006 "On Personal Data"). If the User does not agree with the terms of the Policy, the User must stop using the App.

### 2. Operator Information

| Field | Value |
|---|---|
| **Name** | IntelOut |
| **Legal Address** | Russian Federation (public offer, Art. 437 of the Civil Code) |
| **INN / OGRN** | Not applicable (individual — project author) |
| **PD contact email** | [privacy@intelout.ru](mailto:privacy@intelout.ru) |
| **Source code repository** | [github.com/IntelOut/WakeOnLAN](https://github.com/IntelOut/WakeOnLAN) |
| **GitHub Issues (alternative contact)** | [github.com/IntelOut/WakeOnLAN/issues](https://github.com/IntelOut/WakeOnLAN/issues) |

### 3. Purposes of PD Processing

The App processes PD solely for the following purposes:

1. **Providing App functionality** — sending Wake-on-LAN magic packets via UDP broadcast on the local network. The User may voluntarily enter MAC addresses, device names, and port numbers.
2. **Local data encryption** — to protect entered data on the device, a derived device identifier (HWID) is used. HWID is not transmitted to the operator or third parties and cannot identify the User outside the App.
3. **Accidental flood prevention** — decryption and WOL send rate-limiting (data remains purely local).

**No processing for other purposes (including marketing, analytics, advertising, profiling) is performed.**

### 4. Legal Basis for Processing

PD processing is based on:

- Clause 1, part 1, article 6 of 152-FZ — PD subject consent to PD processing;
- Article 1286 of the Civil Code — license agreement (performance of a contract to which the PD subject is a party);
- Clause 2, part 1, article 6 of 152-FZ — processing necessary to achieve goals provided by an international treaty or law.

### 5. Categories of Subjects and Composition of PD

**Categories of subjects:** Users of the WakeOnLAN mobile app (capable individuals).

**Categories and composition of processed data:**

| Category | Data | Nature |
|---|---|---|
| Device identifiers | User's network device MAC addresses | Entered voluntarily |
| Arbitrary names | Names for saved devices | Entered voluntarily |
| Port numbers | UDP ports for WOL packets | Entered voluntarily (default 9) |
| Derived device identifier (HWID) | SHA-256 hash of system identifier combination | Auto-generated on device, cached locally |
| Random encryption salt | 32 bytes | Auto-generated, stored in Keystore |

**The App does NOT process:**
- Full name, date of birth, passport data;
- Addresses, phone numbers;
- Biometric data;
- Health data;
- Political, religious, or philosophical beliefs;
- Criminal record;
- Payment instrument data;
- Geolocation;
- Photo, video, or audio materials.

### 6. Methods and Procedures of Processing

PD is processed by the following methods:

1. **Local encrypted storage** — all device data (MAC addresses, names, ports) is encrypted with AES-256-GCM (key = PBKDF2-HMAC-SHA256 from HWID + random salt, 100k iterations) before writing to disk.
2. **Key material storage**: Android Keystore or iOS Keychain is used when available, otherwise file storage is used. Hardware backing is not guaranteed. Without a passphrase, anyone with access to the directory can read the file-stored material.
3. **Network communication** — the App only sends UDP broadcast packets on the local network. No data is transmitted to external servers.
4. **Error logging**: crash logs are written locally to `crash.log`. Tracebacks and exception messages may contain entered data or paths; review logs before sharing.

**Automated processing** — all PD is processed solely by automated means, without human intervention.

### 4.1. In-app consent

Before the main interface starts, the user separately confirms acceptance of the
User and License Agreements and consents to the local processing described in
this Policy. Both checkboxes are unchecked by default. Without both choices, the
app does not start its main interface or record consent. No marketing consent is
requested because the app does not perform marketing processing. Declining or
dismissing the dialog is not treated as consent.

**No cross-border data transfer.** The App does not transfer PD to foreign countries, does not use foreign servers or cloud services for PD processing or storage.

### 7. Retention Periods and Deletion Procedures

| Data Type | Retention Period | Deletion Procedure |
|---|---|---|
| Device data (MAC, name, port) | Until deleted by User or app uninstall | Deleted when device is removed or consent is withdrawn; platform backups may persist |
| HWID (cache) | Until deleted by User or app uninstall | Deleted on consent withdrawal; uninstall retention depends on platform |
| Encryption salt | Until deleted by User or app uninstall | Deleted on consent withdrawal; uninstall retention depends on platform |
| Crash log | Until cleared by User or consent withdrawal | User can clear it via UI or withdraw consent |
| Rate-limit counters | Until deleted by User or app uninstall | Deleted on consent withdrawal |

Uninstall behavior depends on the platform: Keychain items, backups and desktop directories may persist. Use consent withdrawal before uninstalling to remove app data.

### 8. Rights of the PD Subject

Under Articles 14–22 of 152-FZ, the User has the right:

1. **To obtain information** about PD processing (Art. 14 152-FZ).
2. **To withdraw consent** to PD processing at any time (part 2, art. 9 152-FZ).
3. **To delete/destroy** their PD (Art. 21 152-FZ).
4. **To request rectification** of PD (Art. 21 152-FZ).
5. **To appeal** the operator's actions to the authorized body (Art. 17 152-FZ).

**Mechanism for exercising rights:**

- **Consent withdrawal and data deletion:** The User can withdraw consent via the built-in "Revoke Consent" function. The App removes the consent marker and attempts to delete its local files, key material, counters, and cache. If cleanup is partial, the App reports it, remains blocked at the consent screen, and does not continue without renewed consent. Uninstall does not guarantee deletion of Keychain items or backups on every platform.
- **Deleting individual records:** The User can delete individual devices from the list through the App interface (with confirmation).
- **Information request:** To obtain information about PD processing, the User may contact [privacy@intelout.ru](mailto:privacy@intelout.ru). A response is provided within 30 days.

### 9. Derived Device Identifier (HWID)

HWID (SHA-256 hash of system identifier combination) is used **exclusively** for local device data encryption. HWID:

- Is not transmitted to the operator or third parties;
- Cannot identify a specific user outside the App;
- Is derived and irreversible (hash);
- Is stored in the platform or file backend; hardware backing is not guaranteed.

### 10. Cross-Border Data Transfer

Cross-border PD transfer **is not performed**. The App:
- Does not use foreign servers for PD storage or processing;
- Does not transfer PD to foreign countries;
- Does not use cloud services located outside the Russian Federation.

If the App architecture changes and cross-border PD transfer begins, the User will be notified at least 30 days before the change.

### 11. Data of Minors

The App is not intended for use by persons under 14 years of age. The operator does not knowingly collect PD of minors. If the operator becomes aware that a minor's PD has been provided, such data will be permanently deleted.

### 12. Crash Log

When an unhandled exception occurs, the App writes a crash log to the local `crash.log` file (in the App's data directory). The log contains:

- Exception date and time;
- Stack trace (module names, code lines, error types).

The crash log may contain data from exception messages. The log is viewable and clearable through the App interface (long-press on the icon). It is not automatically transmitted to the Operator.

### 13. Android Permissions

| Permission | Purpose | Status |
|---|---|---|
| `INTERNET` | Sending UDP Wake-on-LAN packets | Required |
| `ACCESS_NETWORK_STATE` | Network state management (added by Flet) | Automatic |
| `VIBRATE` | Haptic feedback on WOL send | Normal (automatic) |

### 14. Final Provisions

This Policy is governed by the laws of the Russian Federation. The operator may unilaterally amend the Policy. Changes take effect upon publication of the new Policy version in the App repository.

**The current version of the Policy is always available at:** [https://intelout.ru/legal/PRIVACY_POLICY.html](https://intelout.ru/legal/PRIVACY_POLICY.html)

**Contact for PD matters:** [privacy@intelout.ru](mailto:privacy@intelout.ru)

See also: [License Agreement](https://intelout.ru/legal/LICENSE.html) | [User Agreement](https://intelout.ru/legal/USER_AGREEMENT.html)
