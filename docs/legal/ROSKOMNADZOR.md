# Уведомление РКН: обоснование / Roskomnadzor Notification: Rationale

**Последнее обновление / Last updated: 5 декабря 2026 г.**

---

## Русский

### Решение: Уведомление не подаётся

На основании анализа требований Федерального закона от 27.07.2006 № 152-ФЗ
«О персональных данных» (статья 22) принято решение **не подавать уведомление**
об обработке персональных данных в уполномоченный орган (Роскомнадзор).

### Правовое обоснование

Статья 22, часть 2 152-ФЗ устанавливает перечень случаев, когда оператор вправе
осуществлять обработку персональных данных без уведомления уполномоченного органа.
Приложение WakeOnLAN соответствует следующим основаниям:

1. **Пункт 2, часть 2, статья 22 152-ФЗ:**
   Персональные данные получены оператором в связи с заключением договора,
   стороной которого является субъект персональных данных (лицензионный договор,
   ст. 1286 ГК РФ), и обрабатываются исключительно для исполнения указанного
   договора. Приложение не распространяет персональные данные и не предоставляет
   их третьим лицам без согласия субъекта.

2. **Пункт 5, часть 2, статья 22 152-ФЗ:**
   Персональные данные включают только фамилию, имя и отчество (не обрабатываются),
   а также сведения, необходимые в связи с оказанием услуг — в данном контексте
   технические идентификаторы (MAC-адреса), необходимые для функционирования
   Приложения.

3. **Пункт 2, часть 1, статья 6 152-ФЗ:**
   Обработка персональных данных необходима для достижения целей,
   предусмотренных законом, и для исполнения договора.

### Дополнительные факторы

- Приложение не использует автоматизированную обработку персональных данных
  в целях, требующих уведомления (нет профилирования, скоринга, мониторинга).
- Все данные обрабатываются исключительно на устройстве пользователя.
- Трансграничная передача не осуществляется.
- Сбор биометрических данных не производится.

### Рекомендация

Несмотря на освобождение от подачи уведомления, рекомендуется:

1. Опубликовать настоящий документ в составе документации проекта.
2. При изменении архитектуры Приложения (появление серверной части,
   сбора аналитики, передачи данных на внешние серверы) — пересмотреть
   необходимость подачи уведомления.
3. **Подтверждение факта обработки:** юридически значимое подтверждение
   согласия пользователя реализовано через экран принятия Пользовательского
   соглашения и Политики конфиденциальности при первом запуске (Click-wrap).

---

## English

### Decision: Notification Not Filed

Based on the analysis of the requirements of Federal Law No. 152-FZ of 27.07.2006
"On Personal Data" (Article 22), it has been decided **not to file a notification**
of personal data processing with the authorized body (Roskomnadzor).

### Legal Rationale

Article 22, part 2 of 152-FZ establishes cases where the operator may process
personal data without notifying the authorized body. The WakeOnLAN App meets
the following grounds:

1. **Clause 2, part 2, article 22 of 152-FZ:**
   Personal data is obtained by the operator in connection with the conclusion
   of a contract to which the personal data subject is a party (license agreement,
   Art. 1286 of the Civil Code) and is processed solely for the performance of
   that contract. The App does not disseminate personal data or provide it to
   third parties without the subject's consent.

2. **Clause 5, part 2, article 22 of 152-FZ:**
   Personal data includes only the surname, first name and patronymic (not processed),
   as well as information necessary in connection with the provision of services —
   in this context, technical identifiers (MAC addresses) required for the App
   to function.

3. **Clause 2, part 1, article 6 of 152-FZ:**
   Personal data processing is necessary to achieve the goals provided by law
   and to perform the contract.

### Additional Factors

- The App does not use automated personal data processing for purposes that require
  notification (no profiling, scoring, or monitoring).
- All data is processed exclusively on the user's device.
- No cross-border data transfer is performed.
- No biometric data is collected.

### Recommendation

Despite the exemption from notification, it is recommended:

1. Publish this document as part of the project documentation.
2. If the App architecture changes (introduction of server-side, analytics collection,
   or data transfer to external servers), reconsider the need to file a notification.
3. **Proof of processing consent:** legally significant confirmation of user consent
   is implemented through the User Agreement and Privacy Policy acceptance screen
   on first launch (Click-wrap).