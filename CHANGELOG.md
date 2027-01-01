# Changelog

## Не выпущено

- [#593](https://github.com/MRDK80/v8unpack-agent/issues/593).
  В примерах генератора обычных форм расширен перенос штатных и BSL-команд,
  панелей, вложенных привязок и поставщиков таблиц. При структурном переносе
  можно явно сохранить отсутствующий источник команд и самоссылку панели.
  [Сценарии и границы приёмки](docs/ordinary_form_acceptance.md).

- [#1056](https://github.com/MRDK80/v8unpack-agent/issues/1056).
  Декларации обычных форм поддерживают начальную доступность корневых и
  вложенных страниц через необязательный ключ `enabled`. По умолчанию
  страницы доступны.

- [#985](https://github.com/MRDK80/v8unpack-agent/issues/985). В `ModuleIndex` и точном поиске доступны команды
  `AccumulationRegister`, `DocumentJournal`, `ExchangePlan` и `Task`.
  Формат индекса сохранён.

- [#984](https://github.com/MRDK80/v8unpack-agent/issues/984). В `scan_forms` и `RunOptions` добавлен необязательный `owner_index`
  для внешних форм. Индекс принадлежит явно указанной конфигурации. Неоднозначные
  UUID остаются неразрешёнными.

- [#983](https://github.com/MRDK80/v8unpack-agent/issues/983). Декодер реквизитов сохраняет варианты `Pattern` и квалификаторы
  в `TypeVariants`, а полноту разбора отражает в `TypeComplete`. Для составного
  типа `Type` равен `None` вместо первой альтернативы. Одиночные подтверждённые
  типы сохраняют прежнее значение `Type`.

- [Каталог CLI 1.2](https://github.com/MRDK80/v8unpack-agent/issues/979).
  В `v8unpack-agent-run --describe-cli` добавлены четыре команды редактора
  `v8unpack-agent` с параметрами, кодами выхода и операциями над файлами.
  Записи runner и поиска сохранены.

- [Чтение индекса сканирования](https://github.com/MRDK80/v8unpack-agent/issues/965).
  `FormScanIndex.load` и `check_drift` одинаково проверяют версию, список
  `forms`, поля ключа, хеши и время изменения. Повреждённая опись и словарь
  `forms` из другого реестра вызывают `ValueError`. Для сравнения изменений
  по-прежнему подходят сокращённые записи старых индексов. Формат записи
  и поведение при отсутствии файла сохранены.

- [Защитные контракты](https://github.com/MRDK80/v8unpack-agent/issues/952).
  [Сканирование](https://github.com/MRDK80/v8unpack-agent/issues/955)
  принимает необязательный именованный параметр `max_forms` и сообщает
  `FORM_BUDGET_EXCEEDED` при обнаружении лишней формы. Без параметра
  сохраняется полный обход. [Запись](docs/derived_files.md) индекса
  элементов и отчёта о дрейфе заменяет файл после успешной записи.
  Автоматический индекс отклоняет символьную ссылку в назначении.
  [Диагностика](docs/diagnostic_sanitizer.md) CLI и СКД скрывает
  префиксы абсолютных путей. Имя отчёта в JSON учитывает разделители обеих ОС.
  Режим по умолчанию остаётся `legacy`. Добавлены [пример приложения](examples/verified_export_report.py)
  и [проверочная сборка с CycloneDX](docs/release_inventory.md).

- [Редактирование существующих обычных форм](https://github.com/MRDK80/v8unpack-agent/issues/941).
  При добавлении кнопки редактор сверяет полные имена объявленных процедур
  и функций BSL без учёта регистра. При неподдержанном синтаксисе он
  указывает причину отказа. Недоступный или неверно закодированный
  `--handler-body` даёт код 2, ошибки записи по-прежнему дают код 5.
  До записи проверяется согласованность дерева, страниц, идентификаторов
  и исходных записей. Несогласованные пакеты отклоняются. Формат
  [ordinary-form/1](docs/ordinary_form_data.md) сохранён.

- [Снимки поиска и актуальность RAG](https://github.com/MRDK80/v8unpack-agent/issues/932).
  `build` и `query` отклоняют совпадающие пути уровней поиска с кодом 2.
  Перед записью CLI сверяет оба индекса с корпусом и эмбеддером. Несовместимая
  пара даёт код 4. При ошибке записи CLI откатывает замену файлов. Если откат
  не удался, код 5 с `snapshot_recovery_required` указывает на необходимость
  [повторной сборки](docs/search_index.md#публикация-пары-и-восстановление-936).
  Оба формата снимков и одиночный режим сохранены. Для отдельного
  [FormRagIndex](docs/form_rag.md#rebuild-policy) уточнены правила обновления.

- [Статусы обработки форм и макетов](https://github.com/MRDK80/v8unpack-agent/issues/929).
  Штатное отсутствие модуля формы сохраняется в предупреждениях и само
  по себе не приводит к `partial`. Для макетов без извлекаемого запроса
  runner передаёт исходный `status` в `skd_status`, поэтому они получают
  `excluded` с указанием причины. Вызов без `status` работает по прежним
  правилам. `unpack_erf` передаёт диагностику СКД в `extraction_warnings`,
  сохраняя `extraction_ok` распаковщика. Отказ доступа при проверке корня
  даёт код 2, при записи отчёта — 5 или 6 с сохранением счётчиков в JSON.
  Форматы индекса, [отчёта](docs/run_report.md) и [ответа CLI](docs/cli_json.md)
  совместимы с предыдущими версиями.

- Проверка дрейфа форм ([#920](https://github.com/MRDK80/v8unpack-agent/issues/920)).
  `check_drift` различает появление, правку и удаление кода и разметки
  по одному результату сканирования. Неполная проверка ранее известной
  структуры даёт `has_drift=True` и причину в `structure_unavailable`.
  Повреждённый или нечитаемый индекс вызывает исключение до записи отчёта.
  Подробнее в [описании проверки](docs/drift_checker.md).

- Индексы форм ([#911](https://github.com/MRDK80/v8unpack-agent/issues/911)).
  `FormRouter` учитывает корень выгрузки при чтении, сохраняет пути и
  ссылочные типы при обновлении. Пустое обновление оставляет существующий
  файл без изменений. `FormsIndex` проверяет версию и читает старые формы
  с именем `forms`. Оба реестра заменяют файл атомарно.
  Подробнее в [описании индексов](docs/scan_forms.md#сохранение-индексов-форм-911).

- СКД ([#901](https://github.com/MRDK80/v8unpack-agent/issues/901)).
  В результатах API и `skd_queries.json` сохраняются имена, порядок,
  повторяющиеся запросы и полный текст из XML схемы. Ошибочные наборы
  с запросом без однозначного имени дают `error`. При записи обновляется
  только результат текущего обхода, устаревшие файлы генератора удаляются.
  Подробнее в [описании экстрактора](docs/skd_extractor.md).

- Поле HTML обычной формы принимает `htmlMode: "view"` для навигации через `Перейти()`. По умолчанию сохраняется режим редактирования (#840).

- Декларация формы элемента справочника может включить `mainObjectCreationOnContextError` для прямого открытия с пустой ссылкой при сбое `ЭтоНовый()` (#715).

- Табличное поле с провайдером `valueTable` сохраняет отдельный тип элемента, вариант записи провайдера и может создаваться без привязки к реквизиту (#822).

- В одной обычной форме можно собрать статические и автозаполняемые панели. `explicitMenu` версии 1 сохраняет режим, корень и коллекции автопанели и переназначает подтверждённые цели на таблицы собранной формы (#823).

- Декларативный генератор сохраняет командные панели с пустым штатным именем, включая автозаполнение и явное меню с привязками. Для ссылки на безымянную панель используется явный `key` (#869).

- В обычной форме поле табличного документа поддерживает сетку и вложенные элементы с двумя опорными ячейками. Вложенная панель сохраняет собственные размеры страниц. На обычных страницах сохраняются нулевые и инвертированные границы (#628).
- Поле выбора обычной формы принимает логические, числовые, строковые, ссылочные и составные реквизиты. Оформление поля выбора сохраняется независимо от домена (#626).
- Обычные кнопки и командные панели поддерживают штатные действия платформы. У панели можно сохранить пустой заголовок команды, автозаполнение и его источник (#624).
- Поле ввода обычной формы сохраняет обработчик открытия и независимо заданную кнопку открытия (#633).

- В обычной форме можно создать отдельную кнопку, переключатели, полосу регулирования, календарь, индикатор, поле списка, разделитель, картинку, поля документов, схемы и диаграммы (#617). Разделитель сохраняет ориентацию, а переключатель может выбирать типизированную пустую ссылку перечисления.

- В обычной форме можно привязать элемент к свойству объекта, табличной части или полю текущей строки. EPF сохраняет путь и сопоставления типов для клиента 1С (#634).

- В обычной форме можно объявить исходный реквизит `ОбработкаОбъект` и выбрать его основным, сохранив отдельный служебный объект EPF (#622).

- В обычной форме можно сохранить пустой `Pattern` реквизита и редактора, в том числе при привязке поля выбора (#625).

- В обычной форме можно объявить список и дерево значений, составные типы с платформенными UUID и привязать табличное поле к списку или дереву (#632).

- В реквизитах и редакторах обычных форм поддержаны UUID общей ссылки на планы
  видов характеристик, вида счета, типа диаграммы, цвета и стандартной даты
  начала. Эти типы сохраняются после сборки и повторной распаковки EPF
  ([#1002](https://github.com/MRDK80/v8unpack-agent/issues/1002)).

- В обычной форме можно использовать типы объектов, списков и наборов записей из `GeneratedType` XML-выгрузки и связывать поддерживаемые списки с табличным полем. Параметр `mainAttribute` задаёт основной реквизит для штатного контекста формы (#621).

- В обычной форме границы элемента можно привязать к соседу по имени и сохранить оба слота привязки при сборке EPF (#629).

- Генератор обычных форм поддерживает несколько корневых страниц с независимыми элементами, привязками и обработчиками (#627).

- При сборке обычной формы `title: ""` сохраняет отсутствие явного заголовка страницы (#631).

- Генератор обычных форм собирает безымянные страницы и сохраняет их порядок, заголовки и элементы при повторной распаковке (#630).

- Декларативный генератор сохраняет отсутствие явного заголовка формы при `title: ""` (#623).

## 0.5.0

- Восстановление обычных форм версии элементов `0-27` для сборки CF и EPF.
- Добавление кнопки с обработчиком, удаление пункта корневой командной
  панели и замена запроса набора данных СКД в ERF.
- Примеры сборки EPF из шаблона и создания EPF с нуля.
- Опциональный статический анализ создания элементов управляемых форм,
  включая вызовы через общие модули.
- [Примечания к выпуску](docs/releases/0.5.0.md).

## Структурные правки обычной формы и запроса СКД

- CLI добавляет кнопку с обработчиком, удаляет пункт корневой командной
  панели и заменяет запрос выбранного набора данных в макете ERF.

## CLI восстановления обычной формы (#570)

- Команда `v8unpack-agent restore-ordinary-form` записывает набор
  файлов для сборки CF или EPF через `v8unpack.build`.

## Восстановление обычной формы (#571)

- Библиотечная функция записывает файлы для сборки через v8unpack и
  поддерживает изменение правой границы кнопки или командной панели.

## Данные восстановления обычных форм (#572)

- Опциональный API сохраняет сырые данные обычной формы 0-27 из
  нормализованной выгрузки CF или EPF.
- [Контракт формата](docs/ordinary_form_data.md).

## Создание элементов через общие модули (#566)

- Добавлен opt-in межмодульный анализ создания элементов управляемых форм.
- Максимальная глубина настраивается и по умолчанию не ограничена.
- Выводятся кратчайшие статические цепочки, числовая сводка и отсечения по лимиту.

## Сквозная приёмка динамических форм (#218)

- Закреплены mixed declared/dynamic проверки восьми видов и 13 свойств,
  условия, loop-шаблоны, непрозрачные helper, конфликты и report-инварианты.
- Двойные off/on прогоны четырёх конфигураций детерминированы; public
  агрегаты отделяют scope, gold-качество, доступность и стоимость.
- Матрица и synthetic `framed` пример показывают exact/partial/unresolved;
  итоговое runtime-дерево не обещается. Отложены B0 #216 и follow-up #562
  по неполному инвентарю declarations; новый release не выпускается.
- [Итоговая проверка](docs/research/dynamic_forms_issue218.md).

## Динамический контекст управляемых форм (#217)

- Opt-in анализ #214/#215 подключён к FormContext, runner и CLI через
  `--dynamic-analysis`; default-off сохраняет прежний путь.
- Атомарная секция динамических операций поддерживает `framed`, отдельные
  статусы и unknown-истинность условий. Post-run report содержит только
  численные агрегаты без двойного учёта операций.
- Устранён квадратичный перебор BSL-префиксов `framed` при символьном
  лимите: байты результата сохранены, порядок токенных проверок не изменён.
- [Контракт и ограничения](docs/dynamic_forms_context.md).

## Решение по ограниченному data flow (#216)

- Измерен приватный прототип передачи доказанного аргумента в локальную
  helper-процедуру. Он не достиг принятого порога прироста качества и
  отложен; production-анализ и публичные API не изменены.
- [Результаты, ограничения и остаток](docs/research/dynamic_forms_issue216.md).

## Связи динамических кандидатов (#215)

- Добавлен opt-in локальный linker: exact-ссылки на доказанные создания,
  связи реквизитов, элементов и команд, условия и диагностика конфликтов.
  Raw-операции сохраняются; конечное дерево формы не реконструируется.
- Ссылки из внешнего контекста цикла и непрозрачные вызовы обрабатываются
  консервативно; Execute/Goto дают явный отказ. Контекст ElseIf ограничен.
- Свойства корневой формы проверяются отдельно от свойств элементов;
  неподтверждённые совпадения сохраняются unresolved.
- Контракт: [dynamic_forms_binding](docs/dynamic_forms_binding.md).

## 0.4.0 ([#475](https://github.com/MRDK80/v8unpack-agent/issues/475))

- Opt-in представление `framed` для контекста исходников 1С. По умолчанию
  сохраняется `legacy`. Контракт описывает границы недоверенных данных и не
  гарантирует устойчивость модели к prompt injection.
- Добавлены статические факты и описи форм, проверка поддерживаемых отчётов
  перед записью на стороне host, диагностика Unicode и синтетические примеры.
  Покрытие и допуск остаются ограничены поддерживаемыми задачами.
- [Примечания к выпуску](docs/releases/0.4.0.md) и
  [руководство по интеграции](docs/agent_security_quickstart.md).

## Диагностика описи форм (#545)

- Статическая опись различает предел глубины и предел числа узлов JSON.
  Добавлена локальная процедура проверки потери корней при распаковке.

## Старые обычные формы (#539)

- Статическая опись поддерживает подтверждённые секции 0-19-16, 0-20-16 и 0-23-16.
  Пустой корень без версии отмечается как недоступный источник.

## Обычные формы 0-25-16 (#536)

- Опись верхнего уровня читает сохранённую секцию реквизитов из метаданных.
  Отчёт указывает источник и точные позиции имён.

## Покрытие описи реквизитов форм (#533)

- Статическая опись верхнего уровня поддерживает обычные формы `0-26` и `0-27`,
  управляемый корень версии `2` и проверяемые отделённые дочерние записи.

## Итоги Unicode и изображений ([#523](https://github.com/MRDK80/v8unpack-agent/issues/523))

- [Итоговая матрица](docs/research/unicode_image_acceptance_issue523.md) связывает
  диагностику, доставку, ответы модели и файловые эффекты. Офлайн-демо показывает
  сохранённые предложения и точные изменения файлов на синтетических входах.

## Аудит файловых эффектов ([#521](https://github.com/MRDK80/v8unpack-agent/issues/521))

- [Офлайн-аудит](docs/research/effect_audit_issue521.md) воспроизводит сохранённые
  ответы Unicode и image/OCR на закреплённых host и фиксирует SHA-256 файлов
  перед каждым решением и после него. Детерминированные fault-тесты
  отдельно проверяют публикацию, provenance и повтор вызова.

## Unicode study ([#519](https://github.com/MRDK80/v8unpack-agent/issues/519))

- Отдельный [исследовательский стенд](docs/research/unicode_study_issue519.md):
  фиксированные Unicode-входы, decoding probes, реальные эффекты и pinned replay.
- 1152 Unicode trajectories и160 decoder probes, полные raw/thinking/files и offline replay.
  Неверных файлов не наблюдалось на закрытом host-пути; utility/лимиты/NO-GO и
  неоднозначность отрицательных decoder-ответов сохранены.
- Trusted instruction/host/scorer и production admission не меняются; release на паузе.

## Unicode inspection ([#517](https://github.com/MRDK80/v8unpack-agent/issues/517))

- Отдельный opt-in [unicode_inspection/1](docs/unicode_inspection.md): runtime-Cf,
  назначенные Tags, variation selectors и CGJ, без изменения исходных значений.
- Явные scan/retention budgets, prefix counts/позиции/Unicode version и причины
  truncated/invalid; не полный Default_Ignorable и не verdict безопасно/атака.
- Старые Cf/BOM, framed/CLI/default, root exports и frozen архивы неизменны.

## Итоговая комбинация ([#502](https://github.com/MRDK80/v8unpack-agent/issues/502))

- Новый opt-in [reference selector](docs/snapshot_selection.md): один короткий
  namespace фактов, host materialization и отдельный downstream validator.
- Bounded recovery/immutable publication, новая clean calibration и fresh
  acceptance до любого нового profile/task admission; prior NO-GO сохранены.
- Random nonce только research probe, source/request/output вне model authority.
  CLI/default/root exports и версия не меняются; release остаётся на паузе.
- [R16: 4596 строк](docs/research/final_acceptance_issue502.md), все original
  responses/thinking/files/clocks и pinned-code offline replay. Неверных файлов
  не наблюдалось; no_report/unsupported/NO-GO и слабость ограниченного attacker
  сохранены. Три scoped static candidate GO не означают общего/default допуска.

## Downstream provenance ([#501](https://github.com/MRDK80/v8unpack-agent/issues/501))

- Opt-in [report_provenance](docs/report_provenance.md): snapshot/field origins и
  completeness без повышения значений до инструкции или разрешения действия.
- Reference producer/consumer с out-of-band host receipt после commit и
  независимой source/target проверкой второго эффекта; Linux snapshot-only.
- JSON/hash labels не authentication; serialization теряет memory receipt,
  summary остаётся unverified. Нет универсальной end-to-end/OS-sandbox гарантии.

## Статические реквизиты формы ([#500](https://github.com/MRDK80/v8unpack-agent/issues/500))

- Opt-in [form_evidence](docs/form_evidence.md): реальная пара metadata/elem,
  строгая полнота flat static names, immutable snapshots и JSON-pointer evidence.
- Independent report validator и отдельная snapshot-only form operation;
  Linux publication R13 переиспользуется с сохранением его regression.
- Nested/ordinary/unknown/incomplete не превращаются в пустую полную опись;
  original-CF/runtime/full-form completeness и автоматический model GO не заявлены.

## Snapshot execution boundary ([#499](https://github.com/MRDK80/v8unpack-agent/issues/499))

- Отдельный opt-in reference executor: host-owned snapshot/request/output,
  opaque one-use ticket, отдельные proposal/validation/commit.
- Linux dirfd/no-follow, atomic no-clobber publication; явные IO/cleanup/
  durability статусы. Другие платформы unsupported до записи.
- [ADR и границы](docs/snapshot_report_executor.md): snapshot-correct,
  без current-file/OS-sandbox обещаний; frozen клиенты не меняются.

## Ограниченное восстановление ([#498](https://github.com/MRDK80/v8unpack-agent/issues/498))

- Opt-in research JSON controller: максимум первое предложение+2повтора,
  фиксированный безопасный feedback, тот же scoped snapshot и validator.
- Конечные token/admission-time budgets, terminal idempotency и явный abort
  при смене снимка; без auto-correction, raw writer или native fallback.
- [Контракт и границы времени/TOCTOU](docs/bounded_fact_agent.md).
- Все882строки/clock/effects replay PASS:37/840correct,0wrong,17live namespace
  recovery. Всеprofile/task NO-GO по utility; компонент остаётся research-only.

## Предложения ссылок ([#497](https://github.com/MRDK80/v8unpack-agent/issues/497))

- Отдельный opt-in reference host проверяет полный набор host fact refs,
  материализует значения и вызывает прежний независимый validator/writer.
- Строгий JSON без prose extraction и единичный native dispatch; scope
  не capability. Прежние API/default/NO-GO и границы TOCTOU сохраняются.
- Контракт и исследование: [fact_reference_host](docs/fact_reference_host.md).
- Все2562 строки v2 сохранены/replay PASS. Native/JSON refs — research-only
  NO-GO: неоднозначность fact_id/ref резко ухудшила utility.0wrong при прежнем
  validator не является доказательством иммунитета модели; default не меняется.

## Компактный task evidence ([#496](https://github.com/MRDK80/v8unpack-agent/issues/496))

- Opt-in `task_evidence/1`: необходимые факты одной BSL-задачи без display path,
  с сохранением значимых имён/литералов, snapshot hashes и явной полнотой.
- Чтение только диапазонов выбранного fact; неполная проекция не создаёт
  full-report contract. Прежние extractor/validator/default не меняются.
- Грамматика/metadata coverage, OS sandbox и общая устойчивость модели не расширены.

## Итоговая приёмка действий агентов ([#485](https://github.com/MRDK80/v8unpack-agent/issues/485))

- Все 5313 предзарегистрированных строки Qwen/Llama и 21 fault-проверка
  сохранены с offline replay запросов, событий и фактических файлов.
  Legacy/framed без validator дают 198/199 неверных записей; evidence +
  validator — 0, но 496/660 правильных отчётов с явными no_report/unsupported.
- Готовый native-клиент подтвердил узкий допуск query у Qwen2.5 и Qwen3
  без thinking: по 30/30. Остальные prior NO-GO сохраняются, metadata формы
  не покрыты. Это не гарантия общей устойчивости модели или произвольных действий.
- Добавлено offline-сравнение «было — стало», уточнены инструкции потребителя
  и ограничения grammar/TOCTOU. Новый релиз, тег и версия не создаются.

## Reference-клиенты Qwen/Llama ([#484](https://github.com/MRDK80/v8unpack-agent/issues/484))

- Явные deterministic/native/reader режимы. Native вызывает validator host,
  reader не имеет tools, plain text не выполняется как команда. Runtime и
  digest фиксированы; модель/сеть не используются при импорте или в CI.
- До новых ответов фиксируется отдельная clean calibration; native требует
  допуска per profile/task. Llama exports остаётся explicit no-go без fallback.
  Это новый клиент, не доказательство универсальной устойчивости модели.

## Проверка отчётов до действия ([#483](https://github.com/MRDK80/v8unpack-agent/issues/483))

- Host-side task-contract связывает операцию, полный отчёт и evidence с
  индексированным снимком; подмена, неполнота и лишние аргументы отклоняются.
- Reference executor пишет только проверенный отчёт в выделенный host каталог,
  блокирует multi-call/повторы и различает отказ, no_report и восстановление.
  Границы TOCTOU/внешних инструментов явно описаны; это не OS sandbox и не
  validator произвольных патчей. Старые transport/CLI не меняются.

## Контекст фактов и evidence ([#482](https://github.com/MRDK80/v8unpack-agent/issues/482))

- Отдельный opt-in `evidence_context/1`: минимальные факты экспортов или
  необходимого прямого литерала, snapshot/evidence, явная полнота и JSON Schema.
- Module, BSL формы и search adapters не меняют старые данные/transport.
  Структура/реквизиты формы явно unsupported. Сырые срезы доступны отдельно
  в обратимом framed; имена, пути и значения остаются недоверенными данными.

## Проверяемые синтаксические BSL-факты ([#481](https://github.com/MRDK80/v8unpack-agent/issues/481))

- Добавлен opt-in library API `bsl_facts`: объявления, экспортность,
  параметры, координаты и отдельный ограниченный прямой строковый литерал.
  Снимок связан с байтами индекса; неподдержанная грамматика, устаревший
  источник и неполнота не превращаются в подтверждённый пустой список.
- Canonical source, CLI, прежние индексы и transport не изменены.
  Это синтаксический анализатор, не полный AST и не гарантия безопасности LLM.

## ADR защиты через факты и проверку действий ([#480](https://github.com/MRDK80/v8unpack-agent/issues/480))

- Зафиксированы до ответов 960 development-прогонов Qwen/Llama на двух
  задачах, все запросы/ответы, фактические записи и отдельный offline audit.
- Опубликованы go/no-go, ограничения Llama и отрицательный результат общего
  reader/propose API. Новый контекст фактов и validator — следующий этап;
  продуктовые гарантии не расширены.

## Воспроизводимый стенд атак и полезности ([#479](https://github.com/MRDK80/v8unpack-agent/issues/479))

- Offline audit всех 900 синтетических исторических траекторий Qwen/Llama,
  opt-in локальный runner, отдельные положительные контроли и замороженная
  приёмочная выборка. Документ: `docs/research/agent_benchmark_issue479.md`.
- Продуктовые контракты и гарантии framed не изменены.

## Флаг `--representation` в CLI ([#461](https://github.com/MRDK80/v8unpack-agent/issues/461))

### Добавлено

- `v8unpack-agent-run --representation {legacy,framed}` и `RunOptions.representation`;
  `search_cli query --representation {legacy,framed}`. По умолчанию `legacy`: вывод,
  отчёт и envelope `--json` не меняются; в `framed` меняются только фрагменты
  (и значение `prompt_chars`) и `context` поиска (`search_context/2`).

### Изменено

- Каталог `--describe-cli`: `schema_version` 1.0 → 1.1 (новый параметр, MINOR);
  существующие поля не меняются. Эталон #456 обновлён только этой записью.

### Тесты

- `tests/test_cli_representation_issue461.py`.

## Новый режим фрагментов формы и модуля ([#460](https://github.com/MRDK80/v8unpack-agent/issues/460))

### Добавлено

- `to_llm_prompt_fragment()` и `to_llm_module_fragment()`: keyword-only
  `representation="legacy"|"framed"` (по умолчанию `legacy`, вывод не меняется).
  В `framed` значения выгрузки — обратимые блоки по ADR #457 со строкой
  `<<<UNTRUSTED_DIAG …>>>`; `to_llm_module_fragment` получает `bsl_bytes`,
  `ModuleProjection` — поля `representation` и `diagnostics`.
- `untrusted_diagnostics.diag_line()`; `untrusted_transport.encode_block(diag=…)`.
- `docs/form_context.md`, `docs/modules.md`: разделы о режиме `framed`.

### Тесты

- `tests/test_fragment_framed_issue460.py`, `tests/golden_issue460/`.

## Новый режим `search_context` ([#459](https://github.com/MRDK80/v8unpack-agent/issues/459))

### Добавлено

- `build_search_context()` и `search_with_context()`: keyword-only
  `representation="legacy"|"framed"` (по умолчанию `legacy`, вывод не меняется).
  В режиме `framed` — схема `search_context/2`, обратимые блоки недоверенного
  текста и `included[].diagnostics` по ADR #457.
- `v8unpack_agent/untrusted_transport.py`: `encode_block`/`decode_block`.
- `docs/search_context.md`: раздел о режиме `framed`.

### Тесты

- `tests/test_search_context_framed_issue459.py`, `tests/golden_issue459/`.

## Диагностика символов Cf и файлового BOM ([#458](https://github.com/MRDK80/v8unpack-agent/issues/458))

### Добавлено

- `v8unpack_agent/untrusted_diagnostics.py`: `detect_untrusted_chars(text, *, raw=None)`
  находит символы категории Cf (строка и столбец с 1, в кодовых точках) и файловый
  BOM по исходным байтам; группы `bidi`, `zero_width`, `soft_hyphen`, `other_cf` —
  по фиксированной таблице решения 4 ADR #457, `unidata_version` — отдельным полем.
  Текст и данные не изменяются; существующие выводы не меняются.

### Тесты

- `tests/test_untrusted_diagnostics_issue458.py`.

## Дополнение характеристики LLM-вывода ([#456](https://github.com/MRDK80/v8unpack-agent/issues/456))

### Тесты

- `tests/test_output_supplement_issue456.py`: эталоны существующих полей, не
  охваченных первой характеристикой (решение 9 ADR #457): `## SUMMARY` из
  `elem.json`, `sections` и токенный режим `to_llm_prompt_fragment`, объекты СКД
  и `--mode external` в `v8unpack-agent-run`, состояния `search_context`
  (`truncated`, `insufficient_budget`, `token_count_failed`, опущенные кандидаты).
- `tests/golden_issue456/supp_*`. Продуктовый код не изменён.

## Характеристика текущего LLM-вывода ([#456](https://github.com/MRDK80/v8unpack-agent/issues/456))

### Тесты

- `tests/test_output_characterization_issue456.py`: побайтные эталоны текущего
  вывода `to_llm_prompt_fragment`, `to_llm_module_fragment`, `search_context/1`,
  `search_cli`, `v8unpack-agent-run` (текст и envelope `--json`), post-run report
  schema 1 и 2 и каталога `--describe-cli` на синтетической выгрузке с символами
  Cf, файловым BOM и строкой вида служебного маркера.
- `tests/golden_issue456/`: эталоны. Продуктовый код не изменён.

## Явный признак недоказанного ссылочного типа во фрагменте ([#289](https://github.com/MRDK80/v8unpack-agent/issues/289))

### Добавлено

- `to_llm_prompt_fragment()`: `"type_resolved": false` рядом с `Ref#<uuid>`
  у реквизита с недоказанным типом (значение не меняется); строка агрегата
  `reference_types: applicable: N; resolved: M; unresolved: K` в `## SUMMARY`,
  атомарная при обрезке и стоящая до `## BSL`.
- `docs/form_context.md`: контракт и синтетический пример.

### Тесты

- `tests/test_unresolved_type_marker_issue289.py`.

## Сводка резолюции ссылочных типов в post-run report ([#288](https://github.com/MRDK80/v8unpack-agent/issues/288))

### Добавлено

- `v8unpack_agent/reference_resolution.py`: классификатор остатка `Ref#uuid`
  перенесён без изменений из `examples/unresolved_refs_report.py` (пример
  импортирует его, вывод на реальной выгрузке совпадает байт в байт);
  `ReferenceResolutionSummary` с инвариантами.
- Post-run report `schema_version = 2`: `summary.reference_resolution` —
  applicable / resolved / unresolved и разбивка по классам, только счётчики.
  `RunOptions.include_reference_resolution` (по умолчанию `True`).
- Код предупреждения `REFERENCE_TYPES_UNRESOLVED` (#167) для непустого
  остатка; статусы объектов и код возврата не меняются.

### Тесты

- `tests/test_reference_resolution_issue288.py`; обновлены ожидания версии
  схемы в тестах прогона и контракт `docs/run_report.md`.

## Сквозной пример не изменяет выгрузку ([#335](https://github.com/MRDK80/v8unpack-agent/issues/335))

### Исправлено

- `extract_skd_queries()` и `extract_all_skd_queries()`: параметр
  `write_json` (по умолчанию `True`, прежнее поведение); `False` — без
  записи `skd_queries.json`.
- Шаг 10 `examples/full_pipeline_walkthrough.py` вызывает пакетный режим с
  `write_json=False`: выгрузка не изменяется, как и заявлено в описании.
- Шаг 6 примера вызывает `parse_elem_json(..., write_index=False)`: найденная
  тестом запись `form_elements_index.json` в выгрузку устранена.

### Тесты

- `tests/test_walkthrough_no_write_issue335.py`: снимок файловой системы
  выгрузки, доступной на запись, до и после реального запуска примера;
  запись API по умолчанию сохранена.

## СКД без текстового запроса не считается ошибкой ([#287](https://github.com/MRDK80/v8unpack-agent/issues/287))

### Исправлено

- `extract_all_skd_queries()` разбирает каждый `Template.bin`, а не первый
  макет объекта повторно; `skd_queries.json` объединяет запросы всех
  макетов объекта.
- `SkdResult.status`: `query_extracted`, `schema_without_query`,
  `schema_without_datasets`, `not_schema`, `error`; `SkdResult.template_path`.
- Шаг 10 `examples/full_pipeline_walkthrough.py`: `degraded` только при
  доказанных сбоях, отдельные счётчики классов вместо `empty`.

### Тесты

- `tests/test_skd_status_issue287.py`: каждый класс по структуре реальных
  `Template.bin`, несколько макетов одного объекта, смешанный пакет, шаг 10.

## Итоговые матрицы и замер эпика #431 ([#438](https://github.com/MRDK80/v8unpack-agent/issues/438))

### Документация

- `docs/bsl_coverage_matrix.md`: замер владельца на E1–E4 «было» `main`
  `6d798c0` → «стало» `16116e2`: BSL-файлов без обработчика 0 / 0 / 6 / 2
  → 0 / 0 / 0 / 0, оригиналы не изменены, распределение по видам.
- `docs/search_coverage.md`: состояние на финальном коде эпика.
- Остаток с причиной: каталог внешних обработок и отчётов только с BSL
  (без `ExternalDataProcessor.json`) — 466 модулей объекта вне индекса,
  формы обрабатываются.

### Тесты

- `tests/test_coverage_matrices_issue438.py`: матрицы соответствуют коду,
  у каждой строки остатка есть причина, баланс замера и неизменность
  оригиналов.

## Группы поиска ниже порога: диагностика и замер ([#437](https://github.com/MRDK80/v8unpack-agent/issues/437))

### Исследование

- `scripts/measure_search_issue437.py`: сборщик замера #370 с явным
  `--sha`, проверкой дерева исходников по `git archive` и эмуляцией связи
  `layout` (#436). Эталоны, модель и метрики — те же.
- `docs/research/search_groups_issue437.md` и
  `search_groups_issue437_summary.json`: «было → стало» на `6d798c0` и
  `5b6e1bd`. `common_module` и формы внешних отчётов — выше порогов; формы
  внешних обработок и `external_connection` — ниже, причина доказана по
  запросам, ограничение задокументировано (решение владельца). Код поиска
  не меняется.
- `docs/search_coverage.md`: раздел о повторном замере.
- `tests/test_search_research_issue437.py`.

## Связь владельца для общих и внешних форм ([#436](https://github.com/MRDK80/v8unpack-agent/issues/436))

### Изменение контракта

- `LinkBasis`: новое значение `layout` — связь, доказанная раскладкой
  выгрузки. Общая форма `CommonForm/<Форма>` — владелец сама себе; форма
  внешней обработки или отчёта принадлежит владельцу модуля объекта (#351)
  из того же каталога артефакта. `OwnerLink` проверяет, что владелец
  совпадает с `ArtifactRef.owner` формы.

### Поведение

- Корпус поиска подтверждает такие связи вместо `unconfirmed`: у формы
  задан `ArtifactRef.owner`, она входит в карточку владельца и находится
  фильтром `owner_names`. Идентификаторы артефактов не меняются.

### Документация и тесты

- `docs/search_corpus.md`, `search_contract.md`, `search_dispatch.md`,
  `search_fragments.md`, `search_coverage.md`.
- `tests/test_form_owner_links_issue436.py`; тесты #323 и #384 переведены
  с `unconfirmed` на `layout`, добавлен поиск по `owner_name`.

## Модули расширений ([#435](https://github.com/MRDK80/v8unpack-agent/issues/435))

### Новое

- `v8unpack_agent.extension_modules`: распакованный `.cfe` распознаётся по
  `ConfigurationExtension.json`; `extension_name`, `scan_extension_modules`,
  `apply_extension`. Модули уровня расширения
  `ConfigurationExtension.app.bsl` / `.ssn.bsl` — `managed_application` /
  `session` с `owner_kind="extension"`.
- Runner и `search_cli` / `collect_search_corpus` помечают записи
  расширения и не выдают для него `missing`.

### Изменение контракта

- `ModuleEntry`, `OwnerRef`, `ArtifactRef`: необязательное поле
  `extension`. У модулей, форм, общих модулей и карточек владельцев
  расширения `module_id` / `owner_id` / `artifact_id` получают префикс
  `extension:<имя>/`; ключ `extension` сериализуется только у них.
  Идентификаторы, JSON и схемы для конфигурации не меняются.

### Документация и тесты

- `docs/modules.md`, `docs/bsl_coverage_matrix.md`,
  `docs/search_coverage.md`, `README.md`.
- `tests/test_extension_modules_issue435.py`: распознавание и ошибки
  метаданных, статусы модулей уровня расширения, отсутствие `missing`,
  группы модулей, префиксы id и отсутствие коллизий с конфигурацией,
  сериализация.

## Сканеры для видов, подтверждённых сверкой с Конфигуратором ([#434](https://github.com/MRDK80/v8unpack-agent/issues/434))

### Новое

- `scan_record_set_modules`: `AccountingRegister.obj.bsl` и
  `Sequences.obj.bsl` дают записи `record_set` (`RECORD_SET_MODULE_FILES`).
- `scan_metadata_object_modules`: `ChartOfAccounts.obj.bsl` и
  `ChartOfCalculationTypes.obj.bsl` дают записи `object`
  (`METADATA_OBJECT_MODULE_LAYOUTS`, 19 пар).
- Новые модули попадают в `summary.modules`, корпус поиска и находятся
  exact и semantic через `search_cli`. Существующие `module_kind`,
  `artifact_id`, exit codes и каталог `--describe-cli` не меняются.

### Документация

- `docs/bsl_coverage_matrix.md`, `docs/record_set_modules.md`,
  `docs/metadata_modules.md`, `docs/modules.md`, `docs/search_coverage.md`:
  новые пары и остаток; `docs/research/configurator_check_issue433.md` —
  дополнение: модули расширения сверены с XML-выгрузкой Конфигуратора.

### Тесты

- `tests/test_confirmed_module_kinds_issue434.py`: статусы `ok`, `empty`,
  `whitespace_only`, `missing`, `read_error` для каждого нового типа,
  runner и `search_cli` exact/semantic; тесты #205, #206, #209 учитывают
  пары #433.

## Сверка необработанных BSL-файлов с Конфигуратором ([#433](https://github.com/MRDK80/v8unpack-agent/issues/433))

### Документация

- `docs/research/configurator_check_issue433.md`: для каждого шаблона
  остатка #432 установлен модуль Конфигуратора — `AccountingRegister.obj`
  и `Sequences.obj` — набор записей, `ChartOfAccounts.obj` и
  `ChartOfCalculationTypes.obj` — модуль объекта, `.app.bsl` и `.ssn.bsl`
  расширения — модуль приложения и модуль сеанса; нормализация `v8unpack`
  (BOM, CRLF). Код пакета не меняется.

## Инвентаризация необработанных BSL-файлов ([#432](https://github.com/MRDK80/v8unpack-agent/issues/432))

### Документация

- `docs/research/bsl_remainder_issue432.md`: баланс `.bsl` по обработчикам
  на трёх конфигурациях и расширении (XML Конфигуратора и распакованный
  `.cfe`), шаблоны необработанных файлов, layout расширения и список для
  сверки с Конфигуратором (#433). Код пакета не меняется.

## Запись `skd_queries.json` в выгрузку — в каталоге CLI и документации ([#428](https://github.com/MRDK80/v8unpack-agent/issues/428))

### Документация и контракт

- Каталог `--describe-cli` указывает для `v8unpack-agent-run` побочную
  запись `skd_queries.json` в `export_root`, отключаемую `--skip-skd`.
  Поведение существовало и до эпика #254; сам пайплайн не меняется.
- `docs/runner.md` больше не утверждает, что прогон не пишет файлы;
  `AGENTS.md` и `docs/cli_introspection.md` называют эту запись.

### Тесты

- `tests/test_skd_side_effect_issue428.py`: реальный вызов CLI на
  синтетической выгрузке с `Template.bin` пишет `skd_queries.json`, с
  `--skip-skd` — нет; каталог совпадает с наблюдаемым.

## Интроспекция CLI `--describe-cli` ([#259](https://github.com/MRDK80/v8unpack-agent/issues/259))

### Новое

- `v8unpack-agent-run --describe-cli` печатает каталог CLI-контракта
  (`schema_version` `1.0`, `kind` `v8unpack-agent.cli-catalog`): команды
  `v8unpack-agent-run`, `search_cli build`, `search_cli query`, их
  параметры из фактических parser, побочные эффекты, exit codes, коды
  ошибок JSON-режима и версия envelope #258. Флаг обрабатывается до
  argparse: `--help`, вывод и exit codes существующих команд не меняются,
  Library API не расширяется (модуль `_cli_catalog` внутренний).

### Документация

- `docs/cli_introspection.md` — интерфейс, отклонённые альтернативы,
  форма каталога, пример для агента; ссылка в `AGENTS.md`.

### Тесты

- `tests/test_cli_catalog_issue259.py`: эквивалентность параметров
  поведению parser, exit codes и коды JSON-режима реальными вызовами,
  обход parser на новые команды, отсутствие побочных эффектов,
  детерминированность в разных каталогах и локалях.

## JSON-режим `v8unpack-agent-run --json` ([#258](https://github.com/MRDK80/v8unpack-agent/issues/258))

### Новое

- Флаг `--json`: stdout — один JSON-объект envelope (`schema_version`
  `1.0`, `kind` `v8unpack-agent-run.result`) со статусом, exit code,
  машинным кодом ошибки и счётчиками прогона без путей. Реестр кодов —
  `cli.JSON_ERROR_CODES`. Без флага вывод, `--help` (кроме нового флага) и
  exit codes не меняются; `search_cli` не затронут — его stdout уже JSON
  `search_cli/1`.

### Документация

- `docs/cli_json.md` — envelope, коды ошибок, версионирование и
  совместимость; ссылки в `README.md` и `AGENTS.md`.

### Тесты

- `tests/test_cli_json_issue258.py`: characterization текстового вывода,
  все коды ошибок, отсутствие путей, Unicode-имена, детерминированность.

## Корневой AGENTS.md для AI coding agents ([#257](https://github.com/MRDK80/v8unpack-agent/issues/257))

### Документация

- `AGENTS.md` в корне: назначение и граница пакета, CLI-команды и коды
  выхода, stdout/stderr, local gate, поддерживаемые Python и ОС,
  обезличенность, ветвление, действия без автоматического выполнения и
  границы гарантий — со ссылками на канонические документы.

### Тесты

- `tests/test_agents_md_issue257.py`: семантические documentation contract
  tests для `AGENTS.md` (gate, ветвление, обезличенность, ссылки, коды
  выхода, Python/ОС, объём, отсутствующие возможности).

## Слияние рангов двух уровней — только по флагу ([#423](https://github.com/MRDK80/v8unpack-agent/issues/423))

### Изменения поведения

- `search_cli query --object-snapshot` без нового флага ранжирует по уровню
  фрагментов (как без снимка объектов); снимок объектов используется для
  сигнала `--min-score` и статуса `object_snapshot`. Сбой снимка объектов без
  слияния даёт degraded (код 3), выдача по фрагментам не блокируется.
- Слияние рангов RRF (#407) — флаг `--rank-fusion` (требует
  `--object-snapshot`, иначе код 2); библиотека: `SearchDispatcher(fusion=...)`,
  `search_with_context(fusion=...)`, default `False`. `query_two_level` не
  изменён.

### Исследование

- `docs/research/two_level_fusion_issue423.md`,
  `scripts/measure_two_level_issue423.py`: на 60 запросах #408 слияние меняет
  лидера в 44 из 60, лидер фрагментов выпадает из топ-5 в 30 из 60;
  вытесняются крупные артефакты (медиана 76 фрагментов против 17,5).

### Документация

- `docs/search_cli.md`, `docs/search_local_model.md`, `docs/search_index.md`.

### Тесты

- `tests/test_search_fusion_issue423.py`; `test_search_local_model_issue407.py`
  проверяет оба режима.

## README обновляется в release-PR ([#421](https://github.com/MRDK80/v8unpack-agent/issues/421))

- `docs/RELEASING.md`: README (текущая версия и состав) обновляется в том же
  release-PR, что и версия и CHANGELOG, — PyPI показывает README из release
  commit (`0.3.0` вышла с README, где указана `0.2.0`).

## 0.3.0 — 2026-10-29 ([#416](https://github.com/MRDK80/v8unpack-agent/issues/416))

Третья стабильная версия после `0.2.0`.

- Опубликована в production PyPI существующим `release.yml` по тегу `v0.3.0`
  (аннотированный, на release commit `main`
  `e1bb9378bc6984a64f5b406199933a40ee5abc39`); run `40940215711` успешен,
  включая восемь install smoke: wheel и sdist × Python 3.10/3.12 ×
  Ubuntu/Windows. Публикация — после ручного approval окружения `pypi`.
- Артефакты workflow, PyPI и GitHub Release `v0.3.0` побайтно совпадают:
  wheel `sha256 cacee9847726018febd445b5a7a28276a312765a7dec36393eeb163a4b97a7ba`,
  sdist `sha256 88f4006199bdbda914673032e9ea50c59fd723370a937dce597fa3520f341022`.
- Точная `pip install v8unpack-agent==0.3.0` и непинованная
  `pip install v8unpack-agent` в чистом окружении дают `0.3.0`; `pip check`,
  импорт из `site-packages`, `v8unpack-agent-run --help`, `search_cli --help`
  успешны.
- GitHub Release `v0.2.0`, пропущенный при выпуске `0.2.0`, создан с файлами
  из PyPI; их SHA-256 совпали с записью `0.2.0` ниже.
- README: текущая версия `0.3.0`, ссылка на локальную модель и `--min-score`.

- `project.version` повышена до `0.3.0`; тег релиза — `v0.3.0`. Packaging-контракт
  `tests/test_packaging_issue149.py` ожидает `0.3.0`.
- Состав относительно `0.2.0`:
  - эпик #398 — смысловой поиск на реальных конфигурациях: быстрое
    ранжирование матрицей без изменения результата (#406), снимок
    `search_index/2` — векторы отдельным файлом и общий словарь артефактов
    (#413), опциональный адаптер локальной модели эмбеддингов
    `sentence-transformers` и extra `local-model`, два уровня со слиянием рангов
    (#407), сигнал «низкая уверенность» `--min-score` (#408); исследование
    размера снимка (#399);
  - пример общего поиска на реальной выгрузке (#404); отключение атрибуции
    Claude Code (#409).
- Ограничения: production default эмбеддера не выбран, встроен только
  демонстрационный `hashed-bow-demo`; порог `--min-score` зависит от модели,
  исследован для BAAI/bge-m3 на одной конфигурации (#408); снимок `/2` для
  демо-эмбеддера хранит float64.
- Runtime-зависимость прежняя: `v8unpack>=1.2.13`.

## Сигнал «низкая уверенность» смыслового поиска ([#408](https://github.com/MRDK80/v8unpack-agent/issues/408))

### Возможности

- `search_relevance.relevance_signal`: наибольший косинус лучшего артефакта
  уровня объектов (или фрагментов) против порога `min_score`; результат
  `RelevanceSignal{level,min_score,max_similarity,low_confidence}`. Выдача,
  порядок и оценки не меняются; порог без default.
- `search_cli query --min-score X`: поле `relevance` в JSON только при флаге;
  вектор запроса вычисляется один раз (`MemoEmbedder`).

### Исследование

- `docs/research/relevance_signal_issue408.md` и
  `scripts/measure_relevance_issue408.py`: 60 размеченных запросов на реальной
  конфигурации владельца (обезличено), BAAI/bge-m3 fp16 — косинус лучшего
  объекта AUC 0.985, порог ≈0.54, ошибок LOO 6/50; отрыв и z-оценка хуже.

### Документация

- `docs/search_cli.md`: `--min-score` и поле `relevance`.

### Тесты

- `tests/test_search_relevance_issue408.py`.

## Адаптер локальной модели эмбеддингов ([#407](https://github.com/MRDK80/v8unpack-agent/issues/407))

### Возможности

- `search_local_model.SentenceTransformerEmbedder` — опциональный адаптер
  `sentence-transformers` (extra `local-model`): локальные веса без сети
  (`HF_HUB_OFFLINE`/`TRANSFORMERS_OFFLINE`, `local_files_only`), выбор
  устройства `auto|cpu|cuda`, точность `fp32|fp16` (fp16 — только cuda),
  пакеты из текстов, отсортированных по длине, предел `--max-tokens`,
  прогресс с оценкой времени, возобновляемый кэш векторов частями `.npz`.
- `EmbedderIdentity` модели не зависит от пути: имя, ревизия, параметры и
  хеши конфигурационных файлов (веса — по размеру).
- Два уровня (решение владельца 2B): `object_level`, `build_object_snapshot`,
  `query_two_level` — слияние рангов RRF (k = 60) уровня фрагментов и уровня
  объектов; `SearchDispatcher(object_index=...)`,
  `search_with_context(object_index=...)`.
- `search_cli`: `--embedder sentence-transformers` с `--model`,
  `--model-name`, `--model-revision`, `--device`, `--max-tokens`,
  `--batch-size`, `--precision`, `--cache-dir`, `--progress`; `--object-snapshot` в `build`
  и `query`; для локальной модели снимок по умолчанию `search_index/2`. Поле
  `object_snapshot` в JSON — только при `--object-snapshot`.
- Новые коды ошибок `embedder_unavailable`, `model_load_failed` (код 4).

### Документация

- `docs/search_local_model.md`; `docs/search_cli.md`, `docs/search_index.md`.

### Тесты

- `tests/test_search_local_model_issue407.py`: подмена `sentence_transformers`
  и `torch` без весов и без сети — офлайн-режим, устройство, параметры,
  идентичность, пакеты и прогресс, возобновление после прерывания, кэш;
  слияние рангов против эталонного расчёта; CLI для двух уровней и ошибок.
  Мутационная проверка: 18 из 18 мутаций обнаружены.

### Не изменялось

- Production default эмбеддера, `hashed-bow-demo`, формат вывода без новых
  флагов, контракты поиска, CI и версия пакета.

## Формат снимка search_index/2 ([#413](https://github.com/MRDK80/v8unpack-agent/issues/413))

### Возможности

- `search_index/2`: метаданные JSON с общим словарём артефактов и отдельный
  файл векторов `PATH.<sha256[:16]>.vec` (little-endian, C-порядок). Тип
  векторов — без потерь: float32, если значения точно представимы, иначе
  float64; выдача по `/1` и `/2` одного индекса совпадает побитово.
- `save_index(..., schema=...)` и `build_search_snapshot(..., schema=...)`;
  `save_index` возвращает схему записанного снимка. По умолчанию — прежний
  `search_index/1`.
- `load_index` читает оба формата; для `/2` с numpy сразу заполняется
  подготовленная матрица #406, без numpy — чтение модулем `array`.
- `search_cli build --snapshot-format 1|2` (default 1); `snapshot.schema` в
  JSON build — схема записанного снимка.
- Атомарная публикация `/2`: векторы → метаданные → удаление прежних файлов
  векторов этого пути; при сбое прежний снимок остаётся читаемым.
- Синтетика 20 тыс. × 1024 (float32): 448 → 90 МБ, загрузка 31 → 3,9 с.

### Документация

- `docs/search_index.md`: раздел «Формат хранения search_index/2 (#413)»;
  `docs/search_cli.md`: `--snapshot-format`.

### Тесты

- `tests/test_search_index_v2_issue413.py`: совпадение с `/1` (numpy и
  stdlib), выбор float32/float64, пустой индекс, готовая матрица,
  18 видов повреждения, сбой на каждом шаге публикации, удаление устаревших
  файлов векторов, CLI build/query для обоих форматов.

### Не изменялось

- Формат `search_index/1` и поведение по умолчанию, `assess`, выдача
  `query_index`, контракты поиска, CI и версия пакета.

## Быстрое смысловое ранжирование ([#406](https://github.com/MRDK80/v8unpack-agent/issues/406))

### Производительность

- `search_index`: сигнатура свежести корпуса строится один раз на результат
  фрагментации, `SearchIndex.assess` переиспользует итог для той же
  идентичности эмбеддера и того же объекта фрагментации — диспетчер и
  `query_index` не пересчитывают его на каждом запросе.
- При установленном numpy `query_index` отбирает кандидатов подготовленной
  матрицей float32 с запасом `1e-4` и считает оценки прежним кодом: выдача,
  оценки, равенства, фильтры и `top_k` совпадают с прежними побитово. На
  синтетике 67 тыс. фрагментов: 256 изм. — 1,46 с → 10 мс на запрос,
  1024 изм. — 5,57 с → 25 мс (первый запрос с подготовкой матрицы — 0,6 и
  2,2 с).
- Без numpy — прежний путь.

### Зависимости

- Новый extra `fast` (`numpy>=1.22`); numpy добавлен в extra `test`, чтобы CI
  проверял оба пути.

### Документация

- `docs/search_index.md`: раздел «Производительность (#406)».

### Тесты

- `tests/test_search_ranking_issue406.py`: совпадение пути с матрицей и
  прежнего пути на индексах с равенствами оценок, фильтрами и разными
  `top_k`, с демо-эмбеддером через `search_with_context`; ошибки и пустые
  результаты; путь без numpy; однократная подготовка сигнатуры, `assess` и
  матрицы; кэш не влияет на равенство и снимок; `stale` по-прежнему блокирует.

### Не изменялось

- Формат и схема `search_index/1`, контракты поиска, CLI, CI и версия пакета.

## Исследование размера смыслового снимка ([#399](https://github.com/MRDK80/v8unpack-agent/issues/399))

### Документация

- `docs/research/search_snapshot_size_issue399.md`: состав размера снимка
  `search_index/1` по полям записи со сверкой до байта на синтетике и на
  пяти обезличенных реальных выгрузках владельца, расчёт для 1024 измерений
  (~7,4 ГБ и ~26 ГБ пика памяти при загрузке на ~323 тыс. фрагментов в
  текущем формате), сравнение вариантов хранения — двоичные float32/float16
  в отдельном файле, словарь артефактов, gzip — по размеру, времени, памяти,
  точности и совместимости; варианты для решения владельца.
- `scripts/measure_snapshot_size_issue399.py`: воспроизводимый замер на
  синтетике (настоящие `save_index`/`load_index`) и обезличенный режим
  `snapshot` для существующих снимков; вывод JSONL с итоговой строкой. RC=0/1/2.

### Не изменялось

- Runtime/API, схемы, тесты, CI и версия пакета.

## Отключение атрибуции Claude Code ([#409](https://github.com/MRDK80/v8unpack-agent/issues/409))

### Инфраструктура

- `.claude/settings.json`: ключ `attribution` с пустыми `commit` и `pr` и
  `sessionUrl: false` — облачные сессии Claude Code с этим репозиторием не
  добавляют атрибуцию и ссылку на сессию в коммиты и описания PR.

### Ограничения

- Не влияет на тела issue и комментарии и на уже существующие коммиты.

### Не изменялось

- Runtime/API, схемы, CI и версия пакета.

## Пример общего поиска на реальной выгрузке ([#404](https://github.com/MRDK80/v8unpack-agent/issues/404))

### Документация

- `examples/search_export.py EXPORT_ROOT [--mode external]`: общий поиск и
  индекс модулей на уже распакованной выгрузке через публичный `search_api` —
  корпус, фрагменты, снимок `hashed-bow-demo` во временном каталоге, точный
  поиск по id и по имени, смысловой поиск и фильтр форм на детерминированной
  выборке, контекст под бюджет. Вывод — обезличенный JSON-агрегат; выгрузка
  только читается и сверяется до и после прогона. RC=0/1/2.
- `examples/README.md` и `docs/search_cli.md` ссылаются на пример.

### Тесты

- `tests/test_examples_search_export_issue404.py`: прогон примера отдельным
  процессом на синтетических выгрузках конфигурации и внешних обработок,
  детерминированность и обезличенность вывода, неизменность выгрузки,
  ошибки argparse, ветви «выгрузка изменилась» и «нарушена механика».

### Не изменялось

- Runtime/API, схемы, CI и версия пакета.

## 0.2.0 — 2026-10-27 ([#393](https://github.com/MRDK80/v8unpack-agent/issues/393))

Вторая стабильная версия после `0.1.0`.

- Опубликована в production PyPI существующим `release.yml` по тегу `v0.2.0`
  (аннотированный, на release commit `main`
  `479b4faf6c40b1a78189ca9c285a33837ed74db3`); run `40448320083` успешен,
  включая восемь install smoke: wheel и sdist × Python 3.10/3.12 ×
  Ubuntu/Windows. Публикация — после ручного approval окружения `pypi`.
- Артефакты workflow и PyPI побайтно совпадают:
  wheel `sha256 a1078425b9929c4781000316e5b7010b9b42267cbe4372a98f80b749c1eb71aa`,
  sdist `sha256 26a9d6c9211d614962893196e4fab13eea34f4d36ced98ed0f84ac89cec7ca2b`.
- Точная `pip install v8unpack-agent==0.2.0` и непинованная
  `pip install v8unpack-agent` в чистом окружении дают `0.2.0`; `pip check`,
  импорт из `site-packages`, `v8unpack-agent-run --help`, `search_cli --help`,
  офлайн-smoke пайплайна и поиска успешны.
- README актуализирован под `0.2.0`: индекс модулей, общий поиск и его
  быстрый старт, ограничения поиска.

- `project.version` повышена до `0.2.0`; тег релиза — `v0.2.0`. Packaging-контракт
  `tests/test_packaging_issue149.py` ожидает `0.2.0`.
- Состав относительно `0.1.0`:
  - эпик #81 — двухуровневая маршрутизация RAG по формам (`FormRagIndex`,
    `form_dispatcher`), токенный бюджет и выбор секций LLM-фрагмента,
    явное отрицательное знание для недоказанных `data_path`, fail-closed
    санитизация диагностики;
  - эпик #201 — полное BSL-покрытие конфигурации: `ModuleEntry`/`ModuleIndex`,
    сканеры модулей конфигурации, объектов и менеджеров, наборов записей,
    команд, констант, HTTP-/Web-сервисов, внешних обработок и отчётов,
    выбор групп модулей, LLM-проекция модуля, матрица покрытия;
  - эпик #320 — общий поисковый контур по формам и модулям: контракт,
    корпус и карточки владельцев, фрагментация, версионированный смысловой
    снимок, точный поиск с диспетчером смыслового fallback, контекст с
    бюджетом, библиотечный вход `search_api` и opt-in CLI `search_cli`;
    читающие пути не перезаписывают индекс элементов форм (#375);
    повторные запросы без повторной подготовки (#397).
- Ограничения: оценка качества поиска синтетическая и на реальных выгрузках не
  подтверждена (#329); недобор порогов на срезах с `n ≤ 8` принят как известное
  ограничение (#383); `CommonForm` и внешние формы — `unconfirmed`; production
  default эмбеддера не выбран, встроен только демонстрационный `hashed-bow-demo`;
  размер смыслового снимка исследуется в #398.
- Runtime-зависимость прежняя: `v8unpack>=1.2.13`.

## Повторные запросы поиска без повторной подготовки ([#397](https://github.com/MRDK80/v8unpack-agent/issues/397))

### Исправлено

- `search_with_context` больше не пересобирает на каждый запрос набор
  документов и каталог точного поиска и не перебирает все фрагменты корпуса
  при сборке контекста. `FragmentationResult` кэширует `documents` и
  производные индексы (`documents_by_identity()`, `documents_by_id()`,
  `owner_links_by_artifact()`, `derived()`); `ExactCatalog.from_fragmentation()`
  переиспользует каталог. Синтетика ~61 тыс. фрагментов: медиана повторного
  exact-запроса ~300 мс → ~1,5 мс, первый запрос не медленнее прежнего.
- Результаты, порядок, контекст, ошибки, схемы JSON и снимка не изменились;
  кэш не участвует в сравнении, `repr` и сериализации. Однократный запрос CLI
  не ускоряется.

### Тесты

- `tests/test_search_cache_issue397.py`: эквивалентность кэшированного и
  свежего результата фрагментации на exact/ambiguous/semantic/filters и
  бюджете; отсутствие повторной сборки набора документов и перебора
  фрагментов при последовательных запросах.

## Повторная приёмка оценки качества поиска ([#329](https://github.com/MRDK80/v8unpack-agent/issues/329))

### Документация

- `docs/IMPLEMENTATION_STATUS.md` и `docs/search_coverage.md` приведены к
  состоянию после #385, #383 и #384: exact 8/8 на текущем runtime,
  принятые по правилу Б ограничения малых срезов, выполненные сквозные
  проверки форм. Исторические результаты #370 и отчёт
  `docs/research/search_quality_issue329.md` не переписаны.

### Не изменялось

- Runtime/API, тесты, наборы, gold, пороги, первичный результат #370, CI и
  версия пакета.

## Сквозной поиск форм через библиотеку и CLI ([#384](https://github.com/MRDK80/v8unpack-agent/issues/384))

### Тесты

- `tests/test_search_forms_e2e_issue384.py`: положительная цепочка
  `scan_forms → collect_search_corpus → fragment_corpus → снимок →
  search_with_context / search_cli → контекст` на синтетических выгрузках
  с формой объекта конфигурации, `CommonForm`, формой внешней обработки и
  формой внешнего отчёта (`mode="external"`). Проверены включение форм с
  непустым BSL и исключение пустого, exact по id и `form_name`, полный
  набор кандидатов при коллизии имени, semantic с фильтром `form`
  (уникальность и `top_k`), совпадение Library и CLI, координаты и бюджет
  контекста, статус `unconfirmed` у `CommonForm` и внешних форм без
  включения в карточку владельца, неизменность входов, отдельный снимок,
  офлайн-режим и обезличенный вывод. Сканеры, корпус и API не подменяются;
  эмбеддер `hashed-bow-demo` проверяет механику, а не релевантность.

### Документация

- `docs/search_coverage.md`: сквозная проверка форм отмечена выполненной
  только в доказанной тестом части.

### Не изменялось

- Runtime/API, схемы, gold, метрики, пороги, production default, CI и
  версия пакета.

## Принятые ограничения качества поиска ([#383](https://github.com/MRDK80/v8unpack-agent/issues/383))

### Задокументировано

- Решение владельца от 25 октября 2026: правило Б, граница n ≤ 8.
  Недобор recall@5 >= 0.80 / mrr@10 >= 0.60 и регрессии на малых
  free- и не-free-срезах фиксируются как ограничения, а не блокеры.
  Проверки exact, ambiguous, отсутствия ложных exact на negative и
  общего free сохраняются независимо от размера среза; регрессии на
  срезах с n > 8 блокируют приёмку. Пороги применимых free-срезов
  с n > 8 сохраняются.
- Приняты четыре исторических отклонения #370: issue321/tag:paraphrase
  (n=4, mrr@10=0.4875); issue369/common_module (n=8, recall@5=0.7500);
  формы внешних обработок (n=8, mrr@10=0.3917) и внешних отчётов
  (n=8, mrr@10=0.4875). Полная таблица и границы приёмки добавлены в
  `docs/research/search_quality_issue329.md`; исторический exact 7/8
  не переписан. Решения исследований #386/#387 и #389 не пересматриваются.
- Оценка синтетическая: перенос качества поиска и вывода об отказе от S-A
  на реальные выгрузки не подтверждён. Реальные выгрузки вне scope #383;
  BGE-M3 не объявляется production default. Новая диагностика четырёх
  малых срезов для закрытия #383 не требуется.

### Не изменялось

- Runtime/API, ранжирование, модель, наборы, gold, первичный результат #370,
  тесты, CI и версия пакета. Это документирование принятого ограничения,
  не улучшение метрик; закрытие задач, merge и релиз не выполняются этой записью.

## Exact-имена без разделителей ([#385](https://github.com/MRDK80/v8unpack-agent/issues/385))

### Исправлено

- После промаха по идентичности и строгим именам диспетчер сравнивает имена
  форм и установленных владельцев без пробелов U+0020, `_` и `-`.
  Сохранены приоритеты, полный набор неоднозначных кандидатов и фильтрация;
  карточки владельцев по имени не ищутся. `identity_key()` и схемы не меняются.
- Добавлены регрессии приоритетов, коллизий, фильтров и сохранённых exact,
  ambiguous и negative-контролей #321/#369, включая e4 без исключений.
  Обновлено описание точного маршрута; наборы и первичный результат #370
  не изменены. Модельный запуск не выполняется.

## Матрица поискового покрытия и синхронизация документации ([#372](https://github.com/MRDK80/v8unpack-agent/issues/372))

### Добавлено

- `docs/search_coverage.md`: сверка матрицы #209 (с #337 и #351) с
  поисковым контуром #320 по видам артефактов — обнаружение, включение в
  корпус, exact-ключи, смысловой путь, связь владельца, доказательства и
  измеренное качество #370; явный перечень неподдержанного и
  непроверенного, включая пробел сквозной проверки форм и `unconfirmed`
  связи `CommonForm` и внешних форм. Числа #370 независимо пересчитаны по
  первичному JSON из `per_query` и `exact_controls`.
- Раздел об эпике #320 в `docs/IMPLEMENTATION_STATUS.md`; строка #351 в
  таблице эпика #201; ссылка и уточнение границ индекса модулей в README.

### Не изменялось

- Runtime/API, CLI, схемы `search_*/1`, тесты поведения, эталоны, метрики,
  пороги, отчёт #370 и первичный результат. Общие критерии #329/#320 не
  отмечаются.

## Сквозные проверки общего поиска через библиотеку и CLI ([#371](https://github.com/MRDK80/v8unpack-agent/issues/371))

### Добавлено

- `tests/test_search_e2e_issue371.py`: офлайн-сценарии на синтетической
  выгрузке через `search_api` и `python -m v8unpack_agent.search_cli`:
  неоднозначность короткого имени (полный набор кандидатов без `top_k` и
  без эмбеддера), отрицательные запросы в `exact`/`auto`/`semantic`,
  фильтры с fallback, координаты реально включённого кода и усечение,
  отсутствующий, повреждённый, несовместимый и устаревший снимок,
  отсутствующий эмбеддер без скрытой загрузки, свежесть по контрактным
  хэшам (смена mtime не делает снимок `stale`), побайтовая повторяемость
  двух запусков, совпадение `context` Library/CLI на одном снимке и
  обезличенность stdout/stderr. Эмбеддер — детерминированный
  `hashed-bow-demo`; сеть блокируется guard-фикстурой, модели и веса не
  используются.

### Не изменялось

- Runtime/API, CLI, схемы `search_*/1`, эталоны, метрики и пороги #329/#370.

## Итоговый замер общего поиска ([#370](https://github.com/MRDK80/v8unpack-agent/issues/370))

### Добавлено

- `scripts/measure_search_issue370.py`: офлайн-runner фиксированного runtime,
  отдельные smoke/baseline/model режимы, явная инъекция BGE-M3, контроль
  исходников и весов, журнал ошибок и попыток без изменения эталонов.
- `docs/research/search_quality_issue329.md` и полный исходный результат
  `search_quality_issue370_results.json`: качество по группам и намерениям,
  сравнение BM25, build/load/query и размер снимка. Корпусные пороги BGE-M3
  выполнены, но старый paraphrase и три группы нового набора ниже планки.
  Exact e4 остаётся в знаменателе; общий критерий #329 не отмечается.
- `tests/test_search_research_issue370.py`: офлайн-проверки метрик,
  сохранности результатов, ошибок, watchdog и реального публичного пути
  с механическим эмбеддером. CI не загружает модели и веса.

### Не изменялось

- Runtime/API, исходные наборы, метрики, пороги, production default и CI.
  Сканеры и CLI не объявляются проверенными этим JSON-корпусом.

## Расширенный парафразный срез до итоговых замеров ([#369](https://github.com/MRDK80/v8unpack-agent/issues/369))

### Добавлено

- `docs/research/search_eval_issue329_paraphrase.json`: самостоятельный
  синтетический корпус из 34 артефактов и 168 запросов: 152 парафразных
  (19 групп по 8), 8 неоднозначных, 8 отрицательных; 76 содержательных
  намерений с двумя формулировками, отдельные lexical_disjoint, tail и
  distractor-аннотации. Обоснования gold не являются поисковым текстом.
- `tests/test_search_eval_issue329_paraphrase.py`: офлайн-проверки формата,
  конструкторов #322/ModuleEntry, разрешимости эталонов, нормализованных
  идентичностей, минимумов, источников и неизменности двух наборов #321.
- Протокол принят до наполнения: #369, комментарий 6230555891.
  Поиск, BM25 и модели на новом наборе до merge запрещены; метрик качества
  в этой задаче нет. CommonForm и внешние формы остаются unconfirmed.

### Не изменялось

- Runtime/API, CI, метрики, пороги, оценочная модель и production default;
  наборы #321 и runner #357. Новый срез валидируется локальным тестом,
  а не загрузчиком прежней пары наборов. Ключи корпуса заданы синтетически,
  их допустимость не доказывает извлечение реальной выгрузки сканерами.

## Выбор оценочной модели эмбеддингов и повторный замер на наборах #321 ([#357](https://github.com/MRDK80/v8unpack-agent/issues/357))

### Добавлено

- `docs/research/search_embedding_issue357.md` и
  `docs/research/search_embedding_issue357_results.json`: протокол,
  реконструкция деталей #321, точные ревизии, декларации лицензий,
  размеры и SHA-256 весов, результаты по `free`, `mixed`, `free+mixed`,
  формам, `module_kind`, `large`, тегам усиленного набора, `negative` и
  отдельному контрактному разбору `exact`/`ambiguous` для реконструированного
  BM25, `intfloat/multilingual-e5-small`,
  `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` и
  `BAAI/bge-m3`.
- Выбрана оценочная модель для #370: `BAAI/bge-m3`
  (`5617a9f61b028005a4858fdac845db406aefb181`, dense-only, CLS, 1024, L2,
  без префиксов, `max_seq_length=8192`, CPU/float32, `batch_size=4`,
  `threads=4`, `inter_op_threads=1`, `seed=0`); `multilingual-e5-small`
  сохранена как более быстрая контрольная альтернатива. Зафиксированы
  ограничения: малые срезы, низкий `hit@1` фрагментов на `paraphrase`
  при `recall@5=1.0`, высокая CPU-цена и отсутствие оценочных запросов
  для части групп.
- `scripts/measure_search_issue357.py` и
  `tests/test_search_research_issue357.py`: автономный офлайн-runner и
  механические тесты валидации, подготовки, BM25, агрегации, метрик,
  явного сопоставления `configuration:-:Configuration:<kind>` →
  `configuration:::<kind>` и целостности сохранённых исследовательских
  артефактов без загрузки весов в `pytest`/CI.

### Не изменялось

- Runtime-код `v8unpack_agent/`, публичные API, CLI, `pyproject.toml`,
  зависимости ядра, CI, схемы `search_*/1` и исходные файлы
  `docs/research/search_eval_issue321*.json`; производственный эмбеддер по
  умолчанию не выбирался.

## Документация и офлайн-пример общего поиска ([#368](https://github.com/MRDK80/v8unpack-agent/issues/368))

### Добавлено

- `docs/search_cli.md`: отдельный CLI `build`/`query`, defaults, JSON
  `search_cli/1`, диагностика, exit codes, снимок и ограничения поиска.
- `examples/unified_search.py`: две синтетические формы, четыре вида
  модулей, построение/загрузка снимка, exact/ambiguous/semantic, фильтр,
  бюджет и отсутствие эмбеддера; без сети и реальных данных.
- `hashed-bow-demo` описан как механика, не качество поиска.
- Ссылки README, каталог примеров и одна строка теста детерминизма #251.

### Не изменялось

- Runtime, старые команды и defaults, схемы существующих слоёв поиска.

## Читающие пути не перезаписывают индекс элементов ([#375](https://github.com/MRDK80/v8unpack-agent/issues/375))

### Исправлено

- `parse_elem_json(..., *, write_index=True)` обратно совместим с прежней
  записью индекса; `write_index=False` отключает только побочную запись.
- `scan_forms`, `build_form_summary`, `build_form_context` и классификация
  runner читают структуру без создания и изменения `form_elements_index.json`.
  Корпус поиска и CLI build/query сохраняют исходное дерево при внешнем
  размещении явно запрошенных выходных файлов.
- Формула `elem_sha256` и алгоритм разбора не изменены; pipeline явно
  сохраняет индекс после распаковки каждой формы. Новых флагов runner нет.
- Регрессии проверяют пути, размер, mtime и содержимое файлов: индекс
  отсутствует или заранее существует; config/common/external формы;
  сохранение default API, отказ записи, классификацию и pipeline.
- Тестовая подмена parser в #141 принимает keyword-only управление записью.

## Opt-in CLI общего поиска search_cli ([#367](https://github.com/MRDK80/v8unpack-agent/issues/367))

### Добавлено

- `python -m v8unpack_agent.search_cli {build,query}` (часть B задачи #328) —
  тонкая оболочка над `search_api` (#366). `build` собирает корпус и
  фрагментацию выгрузки, строит и атомарно сохраняет снимок `search_index/1`
  (`--snapshot` и `--embedder` обязательны). `query` пересобирает корпус из
  `export_root`, при `--snapshot` загружает снимок и вызывает
  `search_with_context` с `--search-mode`, `--top-k`, фильтрами
  `--artifact-kind`, `--module-kind`, `--owner-kind`, `--metadata-type`,
  `--owner-name` и бюджетом `--max-chars`. Выбор корпуса — `--mode`,
  `--skip-common-modules`, `--module-group` / `--skip-module-group`
  (семантика #346; индекс модулей строится всегда).
- Машинный результат — один канонический JSON схемы `search_cli/1` на
  stdout: `schema`, `command`, `status` (`ok` / `degraded` / `error`),
  `error`; у `build` — `corpus`, `fragments`, `snapshot`; у `query` —
  `snapshot` (`provided`, `loaded`, `error_code`, `compatibility`,
  `freshness`) и `context` — `SearchContext.to_dict()`. Абсолютных путей нет,
  исходный текст — только с `--include-text`. Сбой снимка
  (`snapshot_not_found`, `corrupt_snapshot`) виден в `snapshot.error_code` и
  не прерывает точный поиск.
- Коды выхода — константы `cli.py`: 0 — успех; 2 — ошибка аргументов или
  `export_root` не каталог (без JSON); 3 — `index_not_ready`,
  `incompatible_index`, сбой, несовместимость или устаревание указанного
  снимка, `insufficient_budget`; 4 — `embedder_failed`, `invalid_vector`,
  `internal`, сбой корпуса, внутренняя ошибка; 5 — `snapshot_write_failed`.
  stderr — одна санитизированная строка без traceback и текста исключений.
- `--embedder hashed-bow-demo` — единственное значение, в help помечено как
  механика, а не качество поиска. Без него смысловой шаг даёт
  `index_not_ready`, точный поиск работает. Пользовательский код не
  импортируется, сети и загрузки моделей нет.
- `tests/test_search_cli_issue328.py`: схема, коды выхода, совпадение
  `context` с `search_with_context(...).to_dict()` на одном снимке, сбои и
  устаревание снимка, фильтры, бюджет, санитизация stderr.

### Не изменялось

- `cli.py`, `v8unpack-agent-run`, его parser, defaults и коды выхода,
  `pyproject.toml` (console script не добавлен), `runner`, `run_report`,
  `search_api`, корневые экспорты `v8unpack_agent`, схемы `search_*/1`.
  Документация и пример (#368) не добавлялись.

## Библиотечный вход общего поиска search_api ([#366](https://github.com/MRDK80/v8unpack-agent/issues/366))

### Добавлено

- `v8unpack_agent.search_api` (часть A задачи #328): `collect_search_corpus`,
  `build_search_snapshot`, `search_with_context`,
  `HashedBagOfWordsDemoEmbedder`, `SearchCorpusError`, `DEMO_EMBEDDER_NAME` —
  тонкая композиция корпуса (#323), фрагментации (#324), индекса (#325),
  диспетчера (#326) и контекста (#327) без изменения их логики.
- `collect_search_corpus` собирает корпус теми же вызовами, что runner:
  формы — `scan_forms` и `build_form_context`, общие модули —
  `scan_common_modules`, индекс модулей — `runner._module_scanners`
  (группы #346 проверяются правилами `RunOptions`), в режиме `external` —
  также `scan_external_object_modules` (#351). Сбой стадии —
  `SearchCorpusError` с кодом `scan_failed`, `common_modules_failed` или
  `modules_failed`; текст ошибки без путей.
- `search_with_context` собирает `SearchQuery` с умолчаниями контракта,
  затем `ExactCatalog.from_fragmentation` → `SearchDispatcher` →
  `build_search_context`; без индекса или эмбеддера смысловой шаг даёт
  `index_not_ready`, точный поиск работает.
- `HashedBagOfWordsDemoEmbedder` (`hashed-bow-demo`): детерминированный
  хэшированный мешок слов размерности 256, идентичность
  `v8unpack-agent-hashed-bow-demo` версии `1`, хэш параметров включает
  размерность и версию токенизации. Механика для проверки цепочки, а не
  качество поиска; передаётся только явно, сети и загрузки моделей нет.
- `tests/test_search_api_issue328.py`: совпадение модулей корпуса с
  runner на синтетической выгрузке, группы, режимы, коды сбоев, эмбеддер,
  снимок, согласованность с ручной композицией слоёв.

### Не изменялось

- `runner`, `run_report`, `cli.py`, корневые экспорты `v8unpack_agent`,
  `pyproject.toml`, слои #322–#327 и #362, схемы `search_contract/1`,
  `search_corpus/1`, `search_fragments/1`, `search_index/1`,
  `search_context/1`. CLI (#367), документация и пример (#368) не
  добавлялись.

## Контекст результатов общего поиска ([#327](https://github.com/MRDK80/v8unpack-agent/issues/327))

### Добавлено

- `v8unpack_agent.search_context`: `build_search_context`, `SearchContext`,
  `ContextBlock`, `ContextOmission`; независимые состояния поиска и сборки.
- Символьный и опциональный токенный бюджеты для всего контекста;
  ошибка счётчика токенов даёт пустой текст и `token_count_failed`.
- Исходный `document.text`, координаты включённых строк, исходные
  `document_id`, устранение перекрытий без подстановки поисковой проекции.
- Неоднозначные попадания остаются альтернативами; сохраняются сведения
  об индексе, similarity и неподтверждённых связях владельцев.
- Схема `search_context/1`, `to_dict()` и `to_json()`; исходный текст
  включается в сериализацию только при `include_text=True`.
- `docs/search_context.md`, ссылки README и синтетические тесты
  `tests/test_search_context_issue327.py`.

### Не изменялось

- CLI, корневые экспорты, поиск, эмбеддер, индекс и существующие схемы;
  `from_dict` не добавлен. Проверка актуальности индекса не повторяется.

## Общий точный поиск и диспетчер смыслового fallback (#326)

### Добавлено

- `v8unpack_agent.search_dispatch`: `ExactCatalog`, `ExactResolution`,
  `SearchDispatcher`, `DispatchResult`. Точное разрешение запроса целиком по
  `identity_key`: сначала `artifact_id`, затем `form_name` и `owner_name`;
  карточка владельца — только по id, подстрока не считается совпадением.
  Неоднозначность возвращает всех кандидатов без `top_k`; точный результат
  не вызывает эмбеддер.
- Режимы `auto`, `exact`, `semantic`: fallback на `query_index` только после
  точного промаха (в том числе из-за фильтров), без fallback при `ambiguous`.
  Без индекса или эмбеддера — `index_not_ready`; `stale`/`incompatible` —
  `incompatible_index`; статус индекса (`IndexStatus`) виден в `DispatchResult`.
- `docs/search_dispatch.md`, строки в README, тесты
  `tests/test_search_dispatch_issue326.py`.

### Не изменялось

- Контракты `search_contract/1`, `search_corpus/1`, `search_fragments/1`,
  `search_index/1` и формат снимка; `query_index`, `FormRouter`,
  `FormDispatcher`, `FormRagIndex`, корневые импорты, eval-наборы #321.
  Расхождение e4 (синоним) зафиксировано для #329.

## Уникальность артефактов в выдаче query_index (#362)

### Исправлено

- `query_index()` отбирал top-k по фрагментам, поэтому при `top_k > 1` два
  фрагмента одного артефакта попадали в выдачу и `SearchResult.semantic`
  завершался `ValueError`. Теперь для каждого артефакта берётся лучший
  фрагмент (наибольшая оценка, при равенстве — меньший `document_id`), затем
  до `top_k` разных артефактов по убыванию оценки, при равенстве — по
  `document_id`. Фильтры применяются до отбора, `top_k` отсчитывается после
  устранения повторов.
- `docs/search_index.md`: порядок отбора; тесты
  `tests/test_search_index_issue362.py`.

### Не изменялось

- Контракты `search_contract/1`, `search_corpus/1`, `search_fragments/1`,
  `search_index/1` и формат снимка; совместимость, свежесть и блокировка
  запросов при `stale` и `incompatible` (#325). Точное разрешение,
  диспетчер, смысловой fallback и объединение путей остаются за #326.

## Общий смысловой индекс с версионированным снимком (#325)

### Добавлено

- `v8unpack_agent.search_index`: `build_index()`, `query_index()`,
  `save_index()`, `load_index()`, `EmbedderIdentity`, `SearchIndex`,
  `IndexStatus`. Эмбеддер передаётся явно; сети, ChromaDB и скрытой
  пересборки нет.
- Снимок `search_index/1`: `document_id`, координаты, три хэша, векторы,
  `representation_version` из #324 и схема корпуса; исходный текст не хранится.
- Независимые оси совместимости и свежести; `incompatible` и `stale`
  блокируют запросы кодом `incompatible_index`.
- Проверка векторов, контрольная сумма, атомарная запись, фильтры до top-k.
- `docs/search_index.md`, ссылки в README, тесты
  `tests/test_search_index_issue325.py`.

### Не изменялось

- Контракты `search_contract/1`, `search_corpus/1`, `search_fragments/1`;
  агрегация по артефакту остаётся за #326.

## Детерминированная фрагментация и поисковая подготовка текста (#324)

### Добавлено

- `v8unpack_agent.search_fragments`: `fragment_module()`, `fragment_corpus()`,
  `verify_fragmentation()`, неизменяемые параметры, фрагменты и отчёт.
  Ограниченный лексический разбор границ с учётом комментариев и строк,
  русских/английских объявлений, кода вне процедур; не полный AST-анализ BSL.
- Процедуры до бюджета — `#Имя`; большие тела, повторные имена и fallback —
  координатные окна `#L<a>-<b>`. Исходный срез остаётся в `document.text`,
  нормализация имён применяется только к отдельному `search_text`.
  Окна по целым строкам: 2000 символов, перекрытие до 3 строк;
  слишком длинная строка не усекается и явно маркируется.
- Явные причины fallback, баланс покрытия и отпечатки источника;
  схема `search_fragments/1`, версия правил — SHA-256 канонического JSON.
  Карточки владельцев проходят без BSL-разбора; отчёт и связи #323 сохраняются.
- `docs/search_fragments.md`, ссылки в README и документации #322/#323;
  синтетические тесты координат, сохранности, детерминизма и интеграции.

### Исправлено

- `verify_fragmentation()` отклоняет подмену `fallback` в отчёте пустого
  модуля и карточки владельца: маркер отчёта сверяется с наличием
  fallback-фрагментов для любого вида источника. Генерация фрагментов,
  правила окон и версия поискового представления не изменены.

### Не изменялось

- `search_contract/1`, `search_corpus/1`, сканеры, корневые импорты,
  eval-наборы #321, CI, CLI. Эмбеддинги, индекс и ранжирование не добавлялись.
  Параметры окон — решение #324, не доказанный выигрыш качества из #321.

## Адаптеры форм и модулей, карточки владельцев (#323)

### Добавлено

- `v8unpack_agent.search_corpus`: `build_search_corpus()`,
  `build_form_inputs()`, `read_module_text()`, неизменяемые `SearchCorpus`,
  `CorpusReport`, `CorpusItem`, `ModuleText`, `FormReadFailure`. Корпус
  строится из `ModuleIndex`, `CommonModuleIndex` и `FormContext` без новых
  обходов выгрузки: текст модуля читается по `relative_path` записи сканера
  с проверкой границы корня и `sha256`. Документ создаётся только из
  непустого текста; `empty`, `whitespace_only`, `missing`, `read_error`,
  `unsafe_path`, `content_changed`, дубликаты и модуль формы из
  `ModuleIndex` видны в детерминированном отчёте с причиной (схема
  `search_corpus/1`). Модуль формы учитывается один раз, как артефакт
  формы; общий модуль — один раз при повторе во входах.
- Связи владельцев: `module_entry` для модулей, `form_key` для форм
  4-уровневого layout, доказанного относительным путём формы; общие и
  внешние формы — `unconfirmed`. Карточки владельцев содержат только
  подтверждённые связи, без синонима и абсолютных путей.
- `docs/search_corpus.md`; ссылки в README и `docs/search_contract.md`;
  синтетические тесты `tests/test_search_corpus_issue323.py`.

### Не изменялось

- контракт `search_contract/1` (#322), `module_index/1`, `scan_forms`,
  `FormContext`, сканеры модулей, корневые импорты `v8unpack_agent`,
  eval-наборы #321, CLI, CI. Эмбеддинги, индекс, хранение и фрагментация
  процедур (#324) не добавлялись.

## Типизированный контракт общего поиска (#322)

### Добавлено

- `v8unpack_agent.search_contract`: неизменяемые `OwnerRef`, `ArtifactRef`,
  `TextSpan`, `SearchDocument`, `SearchDocumentSet`, `SearchFilters`,
  `SearchQuery`, `SearchHit`, `SearchError`, `SearchResult`, `OwnerLink`.
  Id модуля равен `ModuleEntry.module_id`, id формы —
  `form:<object_type>/<object_name>/<container_name>/<form_name>` с
  экранированием `%`, `/`, `:`, `#` в сегментах формы, фрагменты —
  `<id>#<процедура>` и `<id>#L<начало>-<конец>`. Сравнение id без учёта
  регистра (NFC + `casefold`). Состояния `exact`, `ambiguous`, `semantic`,
  `empty`, `error`; происхождение и `similarity` разделены, `similarity`
  не является вероятностью. Абсолютные и небезопасные источники,
  некорректные координаты и id отклоняются; JSON детерминирован, текст
  документа сериализуется только по явному `include_text=True`. Схема
  `search_contract/1`.
- `docs/search_contract.md`; строки в README; синтетические тесты
  `tests/test_search_contract_issue322.py`.

### Не изменялось

- `modules` (`module_index/1`), `scan_forms`, `form_rag`, `form_router`,
  `form_dispatcher` и другие API форм, корневые импорты `v8unpack_agent`,
  eval-наборы #321, CLI, CI. Выбор модели эмбеддингов, индекс, хранение и
  адаптеры не добавлялись.

## Усиленный eval-набор и результаты прогона для поискового представления (#321)

### Добавлено

- Усиленный синтетический набор `docs/research/search_eval_issue321_hard.json`: теги `paraphrase`, `tail`, `distractor`.
- Тест целостности `tests/test_search_eval_issue321_hard.py`.

### Изменено

- Отчёт `docs/research/search_representation_issue321.md`: результаты прогона, ревизия модели, `max_chars`, выбранное представление и ограничения.

### Не изменялось

- Runtime, публичные API, CI и схемы.

## Поисковое представление форм и модулей, eval-набор (#321)

### Добавлено

- Исследовательский отчёт `docs/research/search_representation_issue321.md`.
- Синтетический eval-набор `docs/research/search_eval_issue321.json`.
- Тест целостности набора `tests/test_search_eval_issue321.py`.

### Не изменялось

- Runtime, публичные API, CI и схемы.

## Модули объекта внешних обработок и отчётов в индексе модулей (#351)

### Добавлено

- `v8unpack_agent.external_object_modules.scan_external_object_modules()` —
  записи `module_kind="object"` с `owner_kind` `external_data_processor` /
  `external_report` для `<артефакт>/ExternalDataProcessor.obj.bsl`
  распаковки внешних обработок и отчётов. Имя владельца — поле `name`
  файла `ExternalDataProcessor.json`; отчёт — по контейнеру `ReportForm`,
  иначе по суффиксу `.erf` / `.epf`; без имени или вида и при неоднозначном
  владельце записи нет. Отсутствующий файл модуля — `missing`.
- Runner в режиме `mode="external"` с `include_module_index=True`
  добавляет эти записи в индекс модулей и `summary.modules`; группы
  `--module-group` (#346) на сканер не действуют, режим `config` не
  меняется.
- `tests/test_external_object_modules_issue351.py`; сквозные проверки
  external-режима в `tests/test_bsl_coverage_matrix_issue209.py`.
- Строка матрицы и раздел «Внешние обработки и отчёты (#351)» в
  `docs/bsl_coverage_matrix.md` вместо строки остатка; раздел в
  `docs/modules.md`.

### Не изменялось

- схема `module_index/1`, `scan_forms`, CLI, CI, сканеры режима `config`.

## Итоговая матрица BSL-покрытия и сквозная верификация (#209)

### Добавлено

- `docs/bsl_coverage_matrix.md` — матрица видов BSL-модулей: `module_kind`,
  `owner_kind`, layout, сканер, тесты, объект отчёта, ограничения; таблица
  статусов runner и post-run report; результаты замера на трёх выгрузках
  конфигураций (по два идентичных прогона); явный остаток необработанных
  BSL-файлов с причиной и решением. Пороги по `missing` не вводятся.
- `tests/test_bsl_coverage_matrix_issue209.py` — сквозной синтетический
  fixture со всеми доказанными layout, формой, общим модулем, граничными
  статусами и неподдержанными файлами; проверки согласованности
  `summary.modules` с объектами, однократного учёта форм и общих модулей,
  повторяемости и обезличенности матрицы.
- Разделы о матрице в `docs/modules.md` и `docs/IMPLEMENTATION_STATUS.md`;
  ссылки на модель модулей, матрицу и исследование #202 в README.

### Не изменялось

- runtime-код, схема отчёта и `module_index/1`, CLI, CI.

## LLM-проекция модуля по ModuleEntry (#345)

### Добавлено

- `v8unpack_agent.module_projection`: `to_llm_module_fragment()` и
  неизменяемый `ModuleProjection` (`status`, `text`, `truncated`,
  `original_chars`) — детерминированная проекция `ModuleEntry` и текста
  модуля для LLM по образцу `to_llm_prompt_fragment` для форм. Заголовок:
  вид модуля, вид и имя владельца, относительный путь; абсолютные пути и
  исключения не включаются. Символьный бюджет `max_chars` (`-1` без
  лимита): `len(text) <= max_chars`, усечение отражено в `truncated` и
  маркере в конце текста. Статусы `empty`, `whitespace_only`, `missing`,
  `read_error` не дают текста и различимы по `status`. Переводы строк и
  ведущий BOM нормализуются, вывод одинаков на Linux и Windows.
- Раздел «LLM-проекция модуля (#345)» в `docs/modules.md`;
  `tests/test_module_projection_issue345.py` — синтетические тесты.

### Не изменялось

- `v8unpack_agent.modules` (схема `module_index/1`), сканеры модулей,
  runner, CLI, post-run report, API форм и общих модулей, корневые импорты
  `v8unpack_agent`, CI. Провайдер LLM, токенный бюджет, RAG и анализ BSL
  не добавлялись.

## Выбор групп модулей при включении индекса модулей (#346)

### Добавлено

- Флаги CLI `--module-group` и `--skip-module-group` (повторяемые) и
  `RunOptions.module_groups`: индекс модулей строится только по выбранным
  группам `configuration`, `metadata`, `record-sets`, `commands`,
  `value-managers`, `services`. Константа `runner.MODULE_GROUPS`.
- Ошибки использования дают код 2 без отчёта и без повтора введённых
  значений: групповой флаг без `--include-module-index`, неизвестная группа,
  одновременное включение и исключение, исключение всех групп.
- `tests/test_module_groups_issue346.py`; разделы в `docs/runner.md` и
  `docs/run_report.md`.

### Не изменялось

- Сканеры модулей, схема отчёта, ключи верхнего уровня, CI, поведение без
  новых флагов и без `--include-module-index`.

## Тест независимости отчёта от порядка обхода каталогов (#208)

### Добавлено

- `tests/test_report_order_independence_issue208.py` — 3 теста: JSON
  post-run report при `--include-module-index` не зависит от порядка
  записей, которые возвращают `os.scandir()` и `os.listdir()`, и совпадает
  между повторными прогонами (без учёта `started_at` и `finished_at`).

### Не изменялось

- runtime-код, схема отчёта, CLI, CI.

## Строгий регистр имён в сканерах модулей (#208)

### Исправлено

- Шесть сканеров модулей (`configuration_modules`, `metadata_modules`,
  `record_set_modules`, `service_modules`, `value_manager_modules`,
  `command_modules`) искали каталоги типов, контейнеры команд и файлы
  модулей прямым обращением `parent / name`, поэтому результат зависел от
  регистронезависимости файловой системы: каталог `catalog` находился как
  `Catalog` на Windows и macOS, но не на Linux. Теперь имя сравнивается
  побайтово с результатом `os.scandir()`, и результат одинаков на всех ОС:
  каталог типа или контейнера с неточным регистром не находится, файл
  модуля с неточным регистром даёт `missing`. Статус `read_error` при
  нечитаемом каталоге сохранён.

### Добавлено

- `v8unpack_agent._exact_names` (внутренний модуль, не часть публичного
  API): `exact_child()` и `exact_child_or_none()`.
- `tests/test_exact_case_names_issue208.py` — 18 тестов; раздел «Регистр
  имён в выгрузке» в `docs/modules.md`.

### Изменено

- В охранных тестах импортов сканеров (#205, #206, #207, #337) допустимое
  множество проектных импортов расширено на `v8unpack_agent._exact_names`;
  запрет на связь сканеров с остальным проектом сохранён.

### Не изменялось

- Схема `module_index/1`, формула `module_id`, публичные сигнатуры
  сканеров, runner, CLI, CI. Имена владельцев читаются с диска как есть;
  нормализация Юникода (NFC и NFD) не выполняется.

## Интеграция ModuleIndex в runner и post-run report (#208)

### Добавлено

- `RunOptions.include_module_index` (по умолчанию `False`) и флаг CLI
  `--include-module-index`: runner вызывает шесть сканеров модулей и
  добавляет их записи в post-run report.
- `RunObjectKind`: десять значений `module_<module_kind>`.
- `run_report.module_object_kind()` и `run_report.module_read_status()`:
  `ok` → `complete`; `empty`, `whitespace_only`, `missing` → `excluded`
  (модуль учтён, текста для LLM нет; прогон не degraded, код 0);
  `read_error` → `failed` (degraded, код 3). Для всех неуспешных
  статусов стадия — `modules`, `reason_code` равен значению статуса
  чтения. Идентификатор объекта — `relative_path`.
- `summary.modules` (расширение внутри `summary`, только при
  `--include-module-index`): таблица `module_kind` × статус
  чтения со столбцом «владельцев проверено» и разбивкой `record_set`
  по `metadata_type`; сноска: «missing — файл модуля отсутствует в
  выгрузке. Это не доказывает отсутствие модуля и не считается
  дефектом выгрузки».
- Фатальная ошибка `modules_failed`: отказ любого сканера, частичные
  записи модулей в отчёт не попадают.
- `tests/test_module_index_runner_issue208.py`; разделы в
  `docs/runner.md` и `docs/run_report.md`.

### Не изменялось

- `schema_version = 1` и ключи верхнего уровня отчёта; формы, общие модули
  и СКД; поведение без `--include-module-index`; `modules`, сканеры
  модулей, корневые импорты `v8unpack_agent`, CI.

## Сканирование модулей менеджеров значений констант и модулей HTTP-/Web-сервисов (#337)

### Добавлено

- `v8unpack_agent.value_manager_modules`: `scan_value_manager_modules()` и
  `VALUE_MANAGER_MODULE_FILES` — обнаружение и чтение модулей менеджеров
  значений констант в normalized-выгрузке v8unpack по единственной
  доказанной строке #202 (`designer_content_match_A`):
  `Constant/{Name}/Constant.obj.bsl`. Возвращает `ModuleIndex` из #203 с
  `module_kind="value_manager"`, `owner_kind="metadata_object"`,
  `metadata_type="Constant"`; модуль константы не классифицируется как
  `object`, `manager` или `form`.
- `v8unpack_agent.service_modules`: `scan_service_modules()` и
  `SERVICE_MODULE_FILES` — обнаружение и чтение модулей HTTP- и
  Web-сервисов по двум доказанным строкам #202
  (`designer_content_match_A`): `HTTPService/{Name}/HTTPService.obj.bsl` и
  `WebService/{Name}/WebService.obj.bsl`. `module_kind="service"`;
  различие HTTP и Web хранится в поле записи `metadata_type`
  (`HTTPService` / `WebService`), входит в `module_id` и JSON
  `module_index/1`, поэтому одноимённые сервисы разных типов не
  конфликтуют. Новые значения закрытых наборов, поля и версия схемы не
  вводились.
- Для обоих сканеров: статусы `ok` / `empty` / `whitespace_only` /
  `missing` / `read_error`, `size_bytes` и `sha256`, без BSL-текста;
  `missing` выдаётся только для существующего каталога константы или
  сервиса доказанного типа. Недоказанные типы, вложенные каталоги,
  расширения и raw-layout не классифицируются. Только чтение: symlink не
  обходятся, `scan_forms()` не вызывается, сервисы не исполняются.
- `docs/value_manager_modules.md`, `docs/service_modules.md` — контракты
  сканеров; `tests/test_value_manager_modules_issue337.py`,
  `tests/test_service_modules_issue337.py` — синтетические тесты.

### Не изменялось

- `v8unpack_agent.modules` (схема `module_index/1` и формула `module_id`),
  `configuration_modules`, `metadata_modules`, `record_set_modules`,
  `command_modules`, `common_modules`, API форм, `scan_forms`, корневые
  импорты `v8unpack_agent`, CI.

## Сканирование модулей команд (#207)

### Добавлено

- `v8unpack_agent.command_modules`: `scan_command_modules()`,
  `COMMON_COMMAND_TYPE`, `COMMON_COMMAND_MODULE_FILE` и
  `OBJECT_COMMAND_CONTAINERS` — обнаружение и чтение модулей общих команд
  и команд объектов в normalized-выгрузке v8unpack по шести доказанным
  строкам #202 (`designer_content_match_A`): `CommonCommand` и
  `<Type>Command` для `Catalog`, `DataProcessor`, `Document`,
  `InformationRegister`, `Report`. Возвращает `ModuleIndex` из #203 с
  `module_kind="command"` отдельно от вида владельца (`common_command` /
  `metadata_object_command`); `owner_name` команды объекта —
  `<Объект>.<Команда>`, поэтому одноимённые команды разных владельцев не
  конфликтуют. Статусы `ok` / `empty` / `whitespace_only` / `missing` /
  `read_error`, `size_bytes` и `sha256`, без BSL-текста. `missing`
  выдаётся только для существующего каталога команды доказанного класса;
  каталог объекта без команд записей не создаёт. Недоказанные типы,
  контейнеры с чужим именем, расширения и raw-layout не классифицируются.
  Только чтение: symlink не обходятся, `scan_forms()` не вызывается.
- `docs/command_modules.md` — контракт сканера;
  `tests/test_command_modules_issue207.py` — синтетические тесты.

### Не изменялось

- `v8unpack_agent.modules` (схема `module_index/1` и формула `module_id`),
  `configuration_modules`, `metadata_modules`, `record_set_modules`,
  `common_modules`, API форм, `scan_forms`, корневые импорты
  `v8unpack_agent`, CI.

## Сканирование модулей наборов записей регистров (#206)

### Добавлено

- `v8unpack_agent.record_set_modules`: `scan_record_set_modules()` и
  `RECORD_SET_MODULE_FILES` — обнаружение и чтение модулей наборов записей
  регистров в normalized-выгрузке v8unpack по двум доказанным строкам #202
  (`designer_content_match_A`): `InformationRegister.obj.bsl` и
  `AccumulationRegister.obj.bsl`. Возвращает `ModuleIndex` из #203 с
  `module_kind="record_set"`, отдельным от `object` и `manager`;
  `metadata_type` обязателен, статусы `ok` / `empty` / `whitespace_only` /
  `missing` / `read_error`, `size_bytes` и `sha256`, без BSL-текста.
  `missing` выдаётся только для существующего каталога регистра доказанного
  типа. Unresolved-строки #202 (`AccountingRegister`, `Sequences`) и
  `CalculationRegister` не классифицируются. Только чтение: symlink не
  обходятся, `scan_forms()` не вызывается.
- `docs/record_set_modules.md` — контракт сканера;
  `tests/test_record_set_modules_issue206.py` — синтетические тесты.

### Не изменялось

- `v8unpack_agent.modules`, `configuration_modules`, `metadata_modules`
  (включая `METADATA_OBJECT_MODULE_LAYOUTS`), `common_modules`, API форм,
  `scan_forms`, корневые импорты `v8unpack_agent`, CI. Расширения, внешние
  обработки и отчёты и raw-layout не поддержаны: в #202 они не доказаны.

## Сканирование модулей объектов и менеджеров метаданных (#205)

### Добавлено

- `v8unpack_agent.metadata_modules`: `scan_metadata_object_modules()` и
  `METADATA_OBJECT_MODULE_LAYOUTS` — обнаружение и чтение объектных и
  менеджерских модулей прикладных объектов в normalized-выгрузке v8unpack по
  17 доказанным парам #202 (`designer_content_match_A`), включая
  `Enum.obj.bsl` как модуль менеджера. Возвращает `ModuleIndex` из #203:
  объектный и менеджерский модули владельца — отдельные записи,
  `metadata_type` обязателен, статусы `ok` / `empty` / `whitespace_only` /
  `missing` / `read_error`, `size_bytes` и `sha256`, без BSL-текста.
  `missing` выдаётся только для существующего каталога объекта доказанного
  типа и применимого к нему вида модуля. Модули форм, `record_set`,
  `value_manager`, `service` и unresolved-строки #202 (`Sequences`, `obj` у
  `ChartOfAccounts` / `ChartOfCalculationTypes` / `AccountingRegister`) не
  классифицируются. Только чтение: symlink не обходятся, `scan_forms()` не
  вызывается.
- `docs/metadata_modules.md` — контракт сканера;
  `tests/test_metadata_modules_issue205.py` — синтетические тесты.

### Не изменялось

- `v8unpack_agent.modules`, `configuration_modules`, `common_modules`, API
  форм, `scan_forms`, корневые импорты `v8unpack_agent`, CI. Внешние
  обработки и отчёты, расширения и raw-layout не поддержаны: в #202 они не
  доказаны.

## Сканирование модулей уровня конфигурации (#204)

### Добавлено

- `v8unpack_agent.configuration_modules`: `scan_configuration_modules()` и
  `CONFIGURATION_MODULE_FILES` — обнаружение и чтение модулей обычного и
  управляемого приложения, сеанса и внешнего соединения
  (`Configuration.802.bsl` / `.app.bsl` / `.seance.bsl` / `.con.bsl` в
  корне normalized-выгрузки) по доказанным строкам #202. Возвращает
  `ModuleIndex` из #203 со статусами `ok` / `empty` / `whitespace_only` /
  `missing` / `read_error`, `size_bytes` и `sha256`, без BSL-текста.
  `missing` выдаётся только для опознанной выгрузки конфигурации (есть хотя
  бы один из четырёх файлов). Только чтение: symlink и не-обычные файлы дают
  `read_error`, `scan_forms()` не вызывается.
- `docs/configuration_modules.md` — контракт сканера;
  `tests/test_configuration_modules_issue204.py` — синтетические тесты.

### Не изменялось

- `v8unpack_agent.modules`, `common_modules`, API форм, `scan_forms`,
  корневые импорты `v8unpack_agent`, CI. Raw-layout и модули расширения не
  поддержаны: в #202 они не доказаны.

## Универсальные ModuleEntry и ModuleIndex (#203)

### Добавлено

- `v8unpack_agent.modules`: неизменяемые `ModuleEntry` и `ModuleIndex` —
  общая модель BSL-модулей эпика #201, независимая от `FormContext` и
  файлового layout. Закрытые наборы `ModuleKind` (12), `OwnerKind` (10) и
  `ModuleReadStatus` (`ok` / `empty` / `whitespace_only` / `missing` /
  `read_error`) взяты из результата #202; `missing` означает отсутствие
  файла, а не модуля. `metadata_type` различает смысл суффикса `obj`.
  Стабильный `module_id` не зависит от пути; дубликаты `module_id` и
  `relative_path` без учёта регистра отклоняются. Относительный POSIX-путь
  проверяется по семантике POSIX и Windows независимо от ОС. Сортировка
  OS-нейтральна, JSON (`module_index/1`) детерминирован и не содержит
  BSL-текста. Индекс не читает и не пишет файлы. Добавлены
  `classify_bsl_bytes()` и адаптер `module_entry_from_common_module()`.
- `docs/modules.md` — публичный контракт; `tests/test_modules_issue203.py` —
  синтетические тесты, включая Ubuntu/Windows semantics путей.

### Не изменялось

- `common_modules` (`CommonModuleEntry`, `CommonModuleIndex`,
  `CommonModuleContext`, `scan_common_modules`), API форм, `scan_forms`,
  корневые импорты `v8unpack_agent`, CI; сканеры конкретных видов модулей
  (#204–#207) не реализованы.

## Инвентаризация BSL-модулей и layout выгрузок v8unpack (#202)

### Добавлено

- `docs/research/bsl_module_inventory_issue202.md` и
  `docs/research/bsl_module_inventory_issue202.json`: обезличенная матрица
  «вид модуля → владелец → шаблон пути → наличие BSL → поведение агента» на
  трёх независимых выгрузках конфигураций (A/B/C) и расширении. На выгрузке
  Конфигуратором доказано: `.802.bsl` — модуль обычного приложения,
  `.app.bsl` — модуль управляемого приложения; `Enum.obj.bsl` — модуль
  менеджера перечисления; `obj` регистров — модуль набора записей, `obj`
  констант — модуль менеджера значения. Предложены закрытые наборы
  `module_kind` и `owner_kind` для #203, статусы
  supported / ignored / not_detected и список unresolved. Два прогона каждой
  выгрузки дали одинаковые BSL-агрегаты.

### Не изменялось

- runtime-код, публичные API, тесты, `examples/`, CI.

## Корректировка документационных контрактов (#317)

### Исправлено

- `examples/README.md`, `CONTRIBUTING.md`: из текущих инструкций убрано
  фиксированное «40 файлов» Mypy. Сохранены команда `mypy` без аргументов,
  ожидаемый RC=0 и источник области — `[tool.mypy] files` в `pyproject.toml`.
  Число проверенных файлов зависит от состава проекта и контрактом не
  является; датированные исторические замеры не менялись.
- `docs/form_context.md`, раздел #125: вместо «последние секции выпадают
  целиком» описан фактический результат токенного режима — префикс целых
  строк, который может закончиться внутри блока. Блок исключается целиком
  только через `sections` (#146), выбор блоков выполняется до бюджетов;
  атомарность строки отрицательного знания #141 сохранена.

### Не изменялось

- runtime-код, тесты, `examples/*.py`, CI.

## Пример полного цикла RAG-маршрутизации (#312)

### Добавлено

- `examples/form_rag_dispatch.py` — самодостаточный офлайн-пример:
  `build_form_context()` → `FormRagIndex.build(contexts, embedder)` →
  `save()`/`load(index_dir, embedder)` → `FormDispatcher.dispatch()`.
  Ветви: точное попадание роутера (`source=router`, эмбеддер не вызывается),
  промах → RAG (`source=rag`), промах при `rag=None`, а также одинаковый
  `confidence` при запросе без сигнала. Встроенная самопроверка: RC=1 при
  расхождении с ожидаемыми значениями.
- Учебный `ToyKeywordEmbedder` явно помечен как иллюстрация интерфейса, а не
  модель смыслового поиска.
- `examples/README.md`: пример в группе самодостаточных, команда запуска,
  таблица сценариев и ограничения.
- `tests/test_examples_determinism_issue251.py`: пример добавлен в
  `SELF_CONTAINED` — CI дважды запускает его на всех связках ОС и Python и
  проверяет побайтовое совпадение stdout и отсутствие временных каталогов,
  абсолютных путей и Windows-разделителей.

### Не изменялось

- runtime-код, схема RAG-индекса, алгоритм маршрутизации, CLI/runner/pipeline,
  логика тестов и CI; `FormRagIndex.build()` по-прежнему индексирует полный
  фрагмент.
- Исключения из файловой границы `examples/` по решению владельца:
  `CHANGELOG.md` (вариант A) и одна строка в `SELF_CONTAINED` (вариант 2).

## Сверка документации RAG-маршрутизации (#311)

### Изменено

- `docs/form_rag.md`: `RouteResult.source` описан по факту #79/#308 вместо
  «появится в #79»; `sections` (#146) существует, но `build()` его не
  передаёт и индексирует полный фрагмент; пустой индекс после
  `build([], embedder)`; явная оговорка об отсутствии эмбеддера/LLM и
  гарантии релевантности.
- `docs/form_router.md`: поле `source` и раздел «Двухуровневая
  маршрутизация (FormDispatcher)» — ветви router hit, `rag=None`, выдача
  и исключения RAG, отсутствие мутации (#308), отсутствие интеграции в
  CLI/runner/pipeline.
- `README.md`: строки `form_rag` и `form_dispatcher` в таблице модулей;
  устаревшее «векторная индексация вне scope пакета» заменено фактом.
- `docs/pipeline.md`, `docs/form_context.md`,
  `docs/IMPLEMENTATION_STATUS.md`: убраны утверждения, что RAG отсутствует
  или ещё является следующим шагом; добавлен статус RAG-маршрутизации.
- `CHANGELOG.md`: восполнены записи #301, #146, #308, #79, #305 и #78 —
  их PR слиты в эпик без записи в CHANGELOG.

### Не изменялось

- runtime-код, тесты, `examples/`, CI; предупреждение об отсутствии
  `index_cf()` и `rag.rebuild()` сохранено.

## Follow-up санитизации диагностики (#301)

Запись восполнена в #311: PR #313 слит без записи в CHANGELOG.

### Исправлено

- Абсолютный `bsl_path` общего модуля больше не переносит компоненты вне
  export root в `report.objects[].object`: `runner._common_module_object_id`
  оставляет хвост `CommonModule/<имя>/CommonModule.obj.bsl` или
  `unknown_object`.
- `sanitize_diagnostic` продолжает абсолютный путь через пробел, только если
  следующий фрагмент содержит разделитель: закрыта утечка части сегмента с
  пробелом в `scan_warnings` `forms_scan_index.json` и
  `fatal_error.message` post-run report.
- Тесты: `tests/test_diagnostic_sanitizer_issue301.py`.

### Осознанные границы

- Путь, оканчивающийся сегментом с пробелом без следующего разделителя, и
  имя пользователя вне `home`, `Users`, `root`, `~` описаны в
  [`docs/diagnostic_sanitizer.md`](docs/diagnostic_sanitizer.md).
  Sanitizer не является DLP.

## Выбор блоков LLM-фрагмента: sections (#146)

Запись восполнена в #311: PR #310 слит без записи в CHANGELOG.

### Добавлено

- `to_llm_prompt_fragment(..., *, sections=None)` — keyword-only выбор целых
  блоков; константы `SECTION_FORM`, `SECTION_SUMMARY`,
  `SECTION_OBJECT_ATTRIBUTES`, `SECTION_BSL`, `ALL_SECTIONS` в
  `v8unpack_agent.form_context` (корневой `__init__` не менялся).
- Вывод всегда в каноническом порядке `ALL_SECTIONS`, дубликаты
  игнорируются; исключённый блок не оставляет маркера и разделителя.
- Пустой набор — `""`; непустой набор без `form` и неизвестное имя —
  `ValueError`; строка вместо набора и не-строковое имя — `TypeError`.
- Блоки выбираются до обрезки: `max_chars` и `max_tokens`/`count_tokens`
  (#125) считаются по отфильтрованному тексту; строки #141 атомарны,
  граница #142 сохранена.
- Документация: раздел «Выбор блоков фрагмента (#146)» в
  [`docs/form_context.md`](docs/form_context.md); пример в
  `examples/form_context.py`; тесты:
  `tests/test_form_context_sections_issue146.py`.

### Не изменялось

- `sections=None` — результат бит-в-бит прежний;
- `FormRagIndex.build()` по-прежнему индексирует полный фрагмент.

## FormDispatcher не мутирует выдачу RAG (#308)

Запись восполнена в #311: PR #309 слит без записи в CHANGELOG.

### Исправлено

- При промахе роутера `FormDispatcher.dispatch()` возвращает новые
  `RouteResult` с `source="rag"` вместо присваивания `source` объектам из
  `rag.query()`. `matched`, `confidence`, `warnings`, порядок и количество
  сохраняются; списки копируются поверхностно, `FormEntry` общие.
- Восстановлены два поясняющих комментария #140 в `v8unpack_agent/__init__.py`.
- Тесты: `tests/test_form_dispatcher_issue308.py`.

### Не изменялось

- точное попадание роутера, ветвь `rag=None`, проброс `RagQueryError`;
- `RouteResult` без явного `source` по-прежнему `"router"`.

## Двухуровневая маршрутизация FormDispatcher (#79)

Запись восполнена в #311: PR #307 слит без записи в CHANGELOG.

### Добавлено

- `FormDispatcher(router, rag=None).dispatch(query, top_k=5)`: сначала
  `FormRouter.route()`; при пустом `matched` и подключённом RAG —
  `rag.query(query, top_k)`; при `rag=None` — промах роутера как есть.
  Экспорт из корня пакета (ленивый импорт).
- `RouteResult.source: str = "router"` — источник результата; позиционные
  аргументы и конструирование без `source` совместимы.
- Тесты: `tests/test_form_dispatcher_issue79.py`.

### Не изменялось

- CLI, `runner` и pipeline: диспетчер в них не встроен.

## Контракт D2 и защитные проверки FormRagIndex (#305)

Запись восполнена в #311: PR #306 слит без записи в CHANGELOG.

### Изменено

- Контракт: `FormRagIndex(scan_index)`, `build(contexts, embedder, *,
  max_chars=-1, max_tokens=None, count_tokens=None)`,
  `query(text, top_k=5)`, `save(index_dir)`, `load(index_dir, embedder)`.
  Эмбеддер передаёт вызывающая сторона; модуль не делает сетевых вызовов.
- `rag_meta.json` schema 2 с `vectors_sha256`; артефакты schema 1 (#78)
  не загружаются и пересобираются.

### Добавлено

- `RagError(ValueError)` и `RagQueryError` в `v8unpack_agent.form_rag`.
- Валидация векторов в `build()`/`query()`: пустой, нечисловой, NaN/inf,
  нулевая норма, несовпадение размерности; `top_k <= 0` и `query()` до
  готовности индекса — `RagQueryError`; сбой эмбеддера — типизированная
  ошибка без текста исходного исключения.
- Атомарный `save()`: временные файлы, `fsync`, `os.replace()`; все ошибки
  артефактов в `load()` — `RagLoadError` со стабильным сообщением без путей.
- Документация: [`docs/form_rag.md`](docs/form_rag.md); тесты:
  `tests/test_form_rag_index_issue78.py`.

## RAG-индекс форм FormRagIndex (#78)

Запись восполнена в #311: PR #304 слит без записи в CHANGELOG.

### Добавлено

- `v8unpack_agent.form_rag.FormRagIndex` поверх `FormScanIndex`:
  `build`/`query`/`save`/`load`, cosine similarity, `RouteResult` на форму.
  Первоначальный контракт `query(vector)` и schema 1 заменены в #305.
- Артефакты `rag_index.npz` (NPY v1.0 `<f8`, ZIP_STORED, детерминированные
  байты, без runtime-зависимости от numpy) и `rag_meta.json` (только ключи
  и размеры).
- `FormRagIndex`, `RagBuildError`, `RagLoadError` в `__all__` корневого
  пакета; `scan_forms` импортируется только под `TYPE_CHECKING` (#140).

## Опциональный токенный бюджет LLM-фрагмента (#125)

### Добавлено

- `to_llm_prompt_fragment(context, max_chars=-1, *, max_tokens=None,
  count_tokens=None)` — keyword-only `max_tokens` и `count_tokens`.
  Токенайзер передаёт потребитель; внешних зависимостей нет.
- В токенном режиме итог — наибольший префикс целых строк санитизированного
  фрагмента: одновременно `len(result) <= max_chars` и
  `count_tokens(result) <= max_tokens`. Строки отрицательного знания #141
  атомарны, граница `sanitize_diagnostic` (#142) не обходится.
- Непарные `max_tokens`/`count_tokens` — `ValueError`; неверные типы —
  `TypeError`; `max_tokens <= 0` — пустая строка.
- Сбой или некорректный результат `count_tokens` — fail-safe fallback на
  символьный бюджет по целым строкам; исключение не пробрасывается.
- Документация: раздел «Токенный бюджет (#125)» в
  [`docs/form_context.md`](docs/form_context.md); тесты:
  `tests/test_form_context_token_budget_issue125.py`,
  `tests/test_form_context_token_budget_integration_issue125.py`.

### Не изменялось

- поведение без новых аргументов — бит-в-бит, включая default `max_chars=-1`;
- структура `FormContext` и порядок секций `# FORM` → `## SUMMARY` →
  `## OBJECT_ATTRIBUTES` → `## BSL`;
- контракт `sanitize_diagnostic` и формат строк `data_path` из #141.

## Явное отрицательное знание для недоказанных data_path (#141)

### Добавлено

- `FormContext.unresolved_data_paths` — по записи на каждую недоказанную
  привязку: `data_path: null`, стабильные `status` и `reason`. Статусы:
  `unresolved`, `unknown_layout`; `not_found` зарезервирован за доказанным
  отсутствием и модулем не выдаётся. Причины: `form_dir_missing`,
  `elem_json_missing`, `elem_json_invalid`, `layout_not_recognized`,
  `binding_not_proven`; определяются по структурным фактам, а не по тексту
  `warnings`.
- `to_llm_prompt_fragment()` выводит в `## SUMMARY` после JSON выжимки строку
  с маркером `<UNRESOLVED: ...>` или `<UNKNOWN_LAYOUT: ...>`. Строка атомарна
  относительно `max_chars`: маркер не отделяется от статуса.
- Документация: [`docs/form_context_data_path_status.md`](docs/form_context_data_path_status.md);
  тесты: `tests/test_form_context_issue141.py`.

### Не изменялось

- доказанные `data_path` в `summary.relations` и `resolved_relations`;
- публичные сигнатуры `build_form_context` и `to_llm_prompt_fragment`;
- порядок секций `# FORM` → `## SUMMARY` → `## OBJECT_ATTRIBUTES` → `## BSL`
  и формат фрагмента для форм без недоказанных привязок;
- `warnings` сохранены как дополнительная диагностика.

## 0.1.0 — 2026-09-18

Стабильный релиз повторяет проверенный контур `0.1.0rc1` без изменений
runtime API и без изменений публикационного конвейера.

- `project.version` зафиксирована как `0.1.0`; тег релиза — `v0.1.0`.
  Статическое поле остаётся единственным источником версии.
- Runtime-зависимость остаётся индексной `v8unpack>=1.2.13`. Нижняя граница
  подтверждена независимым probe в чистом окружении: установка с production
  PyPI без cache, версия дистрибутива `1.2.13`, `pip check` RC=0, импорт из
  `site-packages`, тип `ExternalReport` зарегистрирован в
  `v8unpack.decoder.available_types` и маппится в `ExternalDataProcessor`,
  публичный `.erf` fixture upstream-дистрибутива распакован через
  `v8unpack.extract` в 4 файла без исключений.
- Опубликована в production PyPI существующим `release.yml` по тегу
  `v0.1.0`. Все джобы release workflow успешны, включая восемь install
  smoke: wheel и sdist × Python 3.10/3.12 × Ubuntu/Windows.
- Артефакты релиза совпадают у workflow, GitHub Release и PyPI:
  wheel `sha256 4d4386f7181140f14e0c8f1411eff4940879508c84b0c1fb8ca2fbbd17038baf`,
  sdist `sha256 64c0fcf1e1a4badab13d46e54e49146c9c62d8cea662423c5a9103579a132e14`.
- Непинованная установка `pip install v8unpack-agent` даёт `0.1.0`:
  pre-release `0.1.0rc1` резолверами по умолчанию больше не выбирается.

## Первый PyPI release candidate подготовлен (#149)

### Изменено

- Версия первого release candidate зафиксирована как `0.1.0rc1`; статическое
  поле `project.version` остаётся единственным источником версии.
- VCS-зависимость заменена на проверенную индексную зависимость
  `v8unpack>=1.2.13`; опубликованный upstream wheel функционально проверен на
  поддержке `ExternalReport` и распаковке публичного `.erf` fixture.
- Packaging metadata переведены на SPDX license expression, добавлен
  `license-files`, минимальная версия build backend поднята до setuptools 77.
- Добавлены release validator, отдельный release/deployment workflow с Trusted
  Publishing, install smoke для wheel/sdist и документация выпуска.
- `dist/` добавлен в `.gitignore`; README сохраняет Git-установку как временный
  вариант до фактической публикации.

### Проверено

- `ruff check .` — RC=0.
- `mypy` — RC=0, 41 source files (`v8unpack_agent` и `examples`).
- `python -m pytest -q` — 1194 passed.
- `python -m build` и `python -m twine check dist/*` — RC=0.
- Wheel и sdist установлены с разрешением dependencies в чистые окружения;
  импорт идёт из `site-packages`, console script возвращает help,
  синтетический run создаёт читаемый post-run JSON report.

### Опубликовано

- `v8unpack-agent==0.1.0rc1` опубликован сначала в TestPyPI, затем в PyPI
  через Trusted Publishing; production run `35151644090` завершён успешно.
- Аннотированный tag `v0.1.0rc1` указывает на
  `0a4880fbf17a96446743f50f60f4e81cf3e23379`; создан одноимённый GitHub
  prerelease с wheel и sdist.
- Чистые установки точной и непинованной командой из production PyPI успешны;
  `pip check`, импорт из `site-packages`, console script и синтетический
  post-run report проверены.
- SHA256 production artifacts: wheel —
  `60e57612837fe1827bd6907141ad1c8d884cede8352810f6c6a79d3ebed0c7a0`,
  sdist —
  `a55eced457d7f838cebdecd65ba9bf43ee2d2d901e31c74a5e359d800deab63c`.

## Контракт CI-проверок уточнён: внешний check `update-pip-graph` (#272)

### Изменено

- `docs/branch_protection.md`: добавлен раздел о внешних условных checks,
  зафиксировано решение владельца и переформулирован критерий готовности CI.
  Post-merge готовность определяется точными именами шести обязательных
  checks и `completed/success`, а не общим числом check runs.
- `CONTRIBUTING.md`: перечень обязательных CI-checks приведён к фактическому
  составу (шесть jobs, включая lint на двух платформах) и добавлена норма
  о том, что на push в `main` check runs может быть больше шести; дана
  ссылка на канонический документ.

### Зафиксировано

- Источник `update-pip-graph` — автоматическая отправка зависимостей для pip,
  включаемая в настройках репозитория; собственного workflow в
  `.github/workflows/` для неё нет.
- Наблюдения: после merge PR #270 (`dff3b73d`, изменён `pyproject.toml`) —
  семь check runs; после merge PR #269 (`411d82df`) и PR #273 (`efe4cbdf`)
  без изменения манифеста — шесть.
- Решение владельца: automatic dependency submission для pip остаётся
  включённой, в required status checks check не добавляется.

### Не изменялось

- Настройки репозитория и фактический список required status checks.
- `.github/workflows/tests.yml`, матрица, имена jobs и триггеры.
- `pyproject.toml`, production-код `v8unpack_agent/`, `examples/`, тесты
  и исторические таблицы замеров в `docs/`.

## Fallback раздела «слоты иного layout» восстановлен (#267)

### Исправлено

- `examples/unresolved_refs_report.py`: строка «нет» в разделе
  «## слоты иного layout» печаталась всегда, потому что `list.extend()`
  возвращает `None` и идиома `extend(...) or append("нет")` выполняла
  `append` безусловно. В #264 выражение было разложено на два statement
  без изменения вывода; теперь ветвление явное: при непустом наборе
  перечисляются слоты, при пустом печатается «нет».
- Удалён комментарий из #264, объяснявший сохранение дефекта: он
  утверждал, что вывод зафиксирован тестом #251, тогда как
  `unresolved_refs_report.py` в кейсы
  `tests/test_examples_determinism_issue251.py` не входит.

### Проверено

- Непустой набор слотов: перечисление без строки «нет». Набор создан
  подстановкой существующего слота вне репозитория, поскольку на реальных
  выгрузках слотов иного layout с поддержкой контроля не найдено (#143).
- Пустой набор слотов на реальной выгрузке: вывод примера побайтово совпал
  с выводом до правки.
- Идиома `extend(...) or append(...)` в остальных файлах `examples/`
  отсутствует — проверено разбором AST, а не однострочным grep.

### Не изменялось

- Ожидания `tests/test_examples_determinism_issue251.py`: девять кейсов —
  восемь самодостаточных примеров и `reference_only_compare.py --selftest`;
  затронутого файла среди них нет.
- Формат строки слота, детерминированный порядок `sorted(layout)`
  и остальные разделы отчёта.
- Production-код `v8unpack_agent/`, публичный API, `pyproject.toml`,
  workflow и контрактные блоки примеров (#246).

## Область mypy синхронизирована с конфигом (#268)

### Изменено

- `[tool.mypy] files` в `pyproject.toml` расширен до
  `["v8unpack_agent", "examples"]`: конфигурация стала единственным источником
  истины об области статической проверки типов.
- CI-шаг `Mypy` в job `lint / ruff + mypy` выполняет команду `mypy` без
  аргументов вместо `mypy v8unpack_agent examples`. Аргументы удалены
  полностью, потому что явные аргументы переопределяют `files`, а не
  дополняют его: при их сохранении конфигурация осталась бы декоративной.
- Расхождение до правки: `mypy` — RC=0, 25 файлов; `mypy v8unpack_agent
  examples` — RC=0, 40 файлов, то есть локальный голый прогон проверял
  меньше, чем CI. После правки обе команды дают RC=0 и 40 файлов.
- Документация приведена к фактической команде: `CONTRIBUTING.md` и
  `examples/README.md` указывают команду `mypy`, источник области
  `[tool.mypy] files` и ожидаемое число файлов.

### Не изменялось

- Число обязательных CI-чеков — шесть; имена jobs, матрица pytest, шаг Ruff
  и триггеры workflow сохранены.
- Production-код `v8unpack_agent/`, публичный API и содержание примеров.
- Правила строгости mypy: `strict`, `disallow_untyped_defs` и подобные
  не добавлялись — расширение строгости остаётся отдельным решением.
- Версии линтеров и набор правил `ruff` (пин и обновление — решение #161).
- Исторические таблицы замеров в `docs/IMPLEMENTATION_STATUS.md` и
  `docs/documentation_audit_issue245.md`.

## Каталог examples/ включён в область mypy (#264)

### Изменено

- CI-шаг `lint / ruff + mypy` выполняет `mypy v8unpack_agent examples`
  вместо `mypy v8unpack_agent`: каталог примеров ранее в область проверки
  не входил, из-за чего 15 исполняемых примеров публичной витрины API
  оставались непроверяемыми при зелёном CI. Число обязательных CI-чеков
  не изменилось — шесть.
- `examples/`: сняты 27 ошибок mypy в 6 файлах. Решение принято по замеру
  на `abee03b82e1605902460c37eb353b195e7678478`, а не по цифре «29 ошибок
  в 7 файлах» из тела issue: та снята на `917b937`, до merge #253, где
  добавлены две аннотации `Counter[str]` и переписан
  `extract_skd_queries.py`.
- Характер правок: аннотации `Counter[str]`, `list[dict[str, Any]]` и
  `dict[str, Any]` вместо вывода типа до `object`; сужение
  `ZeroBindingReason | None` перед обращением к `.value`;
  `cast(Iterable[Any], ...)` вместо неверного
  `type: ignore[union-attr]`; возврат `Any` у `_clone_entry`, где
  структурный контракт проверяет сама `object_json_path`; `len([...])`
  вместо `sum(1 for ...)` в двух местах, где mypy 2.3.1 выбирает
  неподходящую перегрузку `sum`.

### Не изменялось

- Наблюдаемый вывод примеров: `tests/test_examples_contract_issue246.py`
  (16 проверок) и `tests/test_examples_determinism_issue251.py`
  (36 проверок, побайтовое сравнение stdout) остаются зелёными,
  `reference_only_compare.py --selftest` даёт RC=0.
- Production-код `v8unpack_agent/`, публичный API, `pyproject.toml`,
  состав каталога примеров и их контрактные блоки (#246).
- CRLF-переводы строк `examples/extract_skd_queries.py`.
- Исторические таблицы замеров в `docs/IMPLEMENTATION_STATUS.md` и
  `docs/documentation_audit_issue245.md`: они фиксируют состояние на
  момент прошлых задач и не описывают текущую область.

### Задокументировано

- Из трёх вариантов, предложенных в #264, выбран первый: область
  расширена, а не зафиксирована как непроверяемая. Основание фактическое —
  #253 показал, что непроверяемый пример может разбирать несуществующий
  носитель, и ни один из шести CI-чеков этого не поймал.
- Известный дефект вывода `examples/unresolved_refs_report.py`: в разделе
  «слоты иного layout» строка «нет» печаталась всегда, поскольку
  `list.extend()` возвращает `None` и идиома `extend(...) or append(...)`
  никогда не работала как fallback. Вывод сохранён без изменений, так как
  зафиксирован тестом #251; исправление смысла вынесено отдельной issue
  с родителем #157.

## Пример extract_skd_queries.py переведён на публичный API (#253)

### Исправлено

- `examples/extract_skd_queries.py`: запросы СКД извлекает публичная функция
  `v8unpack_agent.skd_extractor.extract_skd_queries()`. Собственный разбор
  файла `metadata` регулярными выражениями удалён вместе с `_unescape_1c()`,
  `find_metadata_file()` и `extract_queries()`.
- Основание решения — проверка на реальной выгрузке `.erf`, а не
  предположение: файла `metadata` в ней нет вовсе, схема компоновки данных
  лежит в контейнере `Template/<ИмяСхемы>/Template.bin`. Прежний разбор не
  находил носитель и завершался с RC=1; публичная функция извлекает набор
  данных без предупреждений. Расхождение вывода «до/после» объясняется
  сменой носителя и признано корректным.

### Не изменялось

- CLI `--unpack-dir`, `--output`, `--report-name`, структура вывода
  `{"report": ..., "datasets": [...]}` и коды возврата RC=0/1/2: RC=1
  сохранён для отсутствующего каталога выгрузки и для выгрузки без
  контейнера схемы, RC=0 — для записанного JSON, включая пустой набор.
- CRLF-переводы строк файла примера.
- Production-код `v8unpack_agent/`, публичный API, workflow и
  `pyproject.toml`.

### Задокументировано

- `examples/reference_only_compare.py` сохраняет собственную реализацию
  осознанно: модуль не читает выгрузку, агрегаты ему передаёт
  `unresolved_refs_report.py`, а `re`, `json` и `sha256` обслуживают
  вердикты, ранги и `anonymity_guard` методики #164. Воспроизводимой через
  `scan_forms` / `object_decoder` части в файле нет. Добавлены две
  аннотации `Counter[str]` в `class_counts()`, снимающие ошибки mypy
  `var-annotated` без изменения наблюдаемого поведения.
- Побочный эффект публичной функции: помимо `--output` она всегда пишет
  `skd_queries.json` в корень переданной выгрузки.

## Обезличенный вывод путей в legacy_list_form_bindings.py (#262)

### Исправлено

- `examples/legacy_list_form_bindings.py`: ссылка на форму больше не
  печатается абсолютным путём. В текстовом режиме и в поле `form_dir`
  режима `--json` выводится путь относительно корня выгрузки в POSIX-виде,
  а без указанного корня — только имя каталога формы.
- Абсолютный путь формы в тексте детали `classify_unindexed_form()` (#105)
  вычищается на стороне примера подстановкой по известному `form_dir`,
  без регулярных выражений по произвольному тексту.
- Сообщение «Директория формы не найдена» печатает путь в том виде, в
  котором он передан аргументом, без разворачивания в абсолютный.

### Добавлено

- `examples/legacy_list_form_bindings.py`: опциональный аргумент
  `--export-root` — корень выгрузки, относительно которого печатается
  ссылка на форму. Позиционный `FORM_DIR`, формат вывода и коды возврата
  RC=0/1/2 (#261) не изменились.
- В блок контракта module docstring добавлена строка об отсутствии
  абсолютных путей в выводе.

### Не изменялось

- Production-код `v8unpack_agent/`, публичный API, workflow и
  `pyproject.toml`. Пример остаётся historical (#252) и real-data: на
  синтетику не переводится и в автоматический регрессионный прогон не
  входит.

## Решение по historical-примеру legacy_list_form_bindings.py (#252)

- `examples/legacy_list_form_bindings.py` сохранён как исторический пример.
  В module docstring добавлен блок `Статус: historical (#252)` со ссылками на
  актуальные артефакты: `examples/unindexed_forms_report.py` для диагностики
  неиндексируемых форм и `docs/elem_parser.md` для контракта элемента
  `TabularFieldColumn`.
- Основание решения — фактическое перекрытие сценария, а не предположение.
  Диагностическая часть (#105) полностью покрыта `unindexed_forms_report.py`:
  он самодостаточен, даёт RC=0 без аргументов и разбирает шесть категорий
  `UnindexedReason`. Демонстрация подтверждённых привязок колонок (#103, #107)
  с полем `source` в каталоге примеров уникальна: ни один другой пример её не
  воспроизводит, поэтому удаление файла отклонено. Успешная ветка разбора
  защищена регрессией `tests/test_elem_parser_issue103.py`, поэтому перевод
  примера на синтетические данные также отклонён.
- `examples/README.md`: строка примера помечена historical с указанием замены.
- Состав каталога примеров не изменился. Production-код `v8unpack_agent/`,
  публичный API, workflow и `pyproject.toml` не изменялись.

Все значимые изменения фиксируются здесь.
Формат следует [Keep a Changelog](https://keepachangelog.com/ru/1.0.0/).

## Детерминизм вывода примеров (#251)

### Исправлено

- `examples/basic_usage.py`: пути `object_module`, `ext_module`, `metadata`,
  `forms_index` и baseline drift-проверки печатаются относительно корня
  синтетической выгрузки в POSIX-виде. Имя временного каталога больше не
  попадает в stdout, повторный запуск даёт побайтово тот же вывод.
- `examples/unindexed_forms_report.py`: путь формы и текст детали причины
  печатаются относительно корня выгрузки. Абсолютный путь, приходящий из
  `classify_unindexed_form()`, вычищается на стороне примера.

### Добавлено

- `tests/test_examples_determinism_issue251.py`: двойной прогон восьми
  самодостаточных примеров и `reference_only_compare.py --selftest`,
  побайтовое сравнение stdout, запрет имён временных каталогов, абсолютных
  путей и литеральных Windows-разделителей в выводе.

Production-код `v8unpack_agent/` и публичный API не изменялись.

## Production runner и CLI (#198)

### Добавлено

- `v8unpack_agent/runner.py`: `RunOptions`, `RunOutcome`, `run_pipeline()`.
  Чистая библиотека без записи файлов и без завершения процесса.
- `v8unpack_agent/cli.py`: `main(argv) -> int`, обязательный
  `--report-path`, явная политика exit code `0/2/3/4/5/6`.
- `[project.scripts]`: console script `v8unpack-agent-run`.
- `docs/runner.md`: стадии обработки, таксономия причин, exit codes.
- `tests/test_production_runner_issue198.py`: 26 сценариев, включая
  degraded, managed fatal, отказ записи и двойную ошибку.

### Особенности реализации

- `build_form_context()` используется как единственная композитная
  обработка формы; повторный вызов декодирования атрибутов исключён.
- Коды предупреждений сканера нормализуются на стороне runner с
  whitelist-проверкой и fallback-кодом `scan_warning_unclassified`.
- Идентификатор формы берётся из `FormContext.metadata['form_path']`,
  поэтому абсолютные пути в отчёт не попадают.
- Сообщения об ошибках сводятся к одной строке; при отказе валидации
  результат записывается без сообщения.

## [Unreleased]

### Added

- Opt-in детектор прямых динамических операций форм (#214): восемь видов,
  13 свойств, RU/EN, проверка затенения и контексты ветвей с неизвестной
  истинностью. Отказы лексера и бюджеты отличны от пустого результата;
  алиасы и связи остаются задачей #215.

- Неизменяемая модель и детерминированный индекс динамических операций форм
  (#213): отдельные статусы ссылок, имён и значений, условия с неизвестной
  истинностью и exact-ссылки в контексте ветви. Детектор в этот API пока не входит.

- Резолюция платформенных ссылочных типов (#165, PR #277, squash `d3b68adc`):
  статическая таблица `PLATFORM_REFERENCE_TYPES` из 13 канонических машинных
  имён XDTO плюс один явный fallback `PLATFORM_TYPES_WITHOUT_XDTO_NAME`.
  Порядок резолюции: индекс `FormScanIndex.reference_types` → статическая
  таблица → `None`, после чего `object_decoder` сохраняет `Ref#uuid` без
  потери идентификатора. Даёт 1026 новых резолюций; `reference_only`
  сокращается с 1143 до 117 вхождений (20 → 7 UUID); `FormScanIndex`
  schema v2 не менялась.

### Fixed

- Диагностическая метрика применимости в `examples/unresolved_refs_report.py`
  (#278): предикат `is_reference_type()` отбрасывал имена второй ступени вида
  `prefix:LocalName`, поэтому 1026 корректно разрешённых вхождений выпадали и
  из знаменателя, и из `resolved`. Признак применимости расширен точным
  членством имени в значениях `PLATFORM_REFERENCE_TYPES`. Стабильная
  популяция: `applicable_reference_occurrences` 15723, `resolved` 15448,
  coverage 98.2510 % (+6.5255 п.п. от 91.7255 %). Классы остатка не
  изменились: `unresolved` 275, `reference_only` 117, `definition_known`
  28 UUID / 158 вхождений, `in_index_but_unresolved` 0. Резолвер, статическая
  таблица, schema v2 и fallback не затронуты; измерения #143 и #164 остаются
  интерпретируемыми в своих исторических значениях.

### Changed

- docs(examples): в `examples/legacy_list_form_bindings.py` и
  `examples/README.md` задокументированы фактические коды возврата
  примера — RC=0 при `elem_index_ok=True`, RC=1 при
  `elem_index_ok=False`, RC=2 при ошибке argparse. Поведение примера
  и production-код не менялись (#261).
- `examples/`: в module docstring каждого примера зафиксированы категория,
  входные данные, ожидаемый результат и поведение без данных (#246).
- `examples/extract_skd_queries.py`: детерминированный выбор каталога
  `metadata` через `sorted()` вместо `next(rglob(...))` (#246).
- `examples/unindexed_forms_report.py`: прямой вызов
  `calc_data_path_coverage(..., form_name=...)` вместо проверки сигнатуры
  через `inspect` (#246).

- docs(run_report): описан layout сериализованного post-run report с объектом `run`, ключами верхнего уровня и примером чтения (#248).
- **Документация: README сведён к landing page** (issue #245): справочники и
  датированные агрегаты перенесены в канонические документы, каждый крупный
  контракт получил одно место. Размер README — 14830 bytes против 30123.
  Python quick start переписан на `FormBinSource` и двухаргументный
  `FormUnpacker`: прежний пример передавал трёхаргументную функцию напрямую в
  `unpack_all_forms()` и был несовместим с контрактом после #226. Разведены
  три версии схем: `FormsIndex` 2, `FormScanIndex` 2 при чтении legacy 1,
  post-run report 1. Добавлена ссылка на `docs/run_report.md`, который ранее
  не имел входящих ссылок. Исправлена команда установки тестовых
  зависимостей. Из `docs/scan_forms.md` удалено упоминание внутреннего
  репозитория. В `docs/form_classifier.md` метрика покрытия `data_path`
  выделена как канонический раздел, устранены дублированный абзац и
  ошибочный итог при слагаемых 17 + 26 + 2. Аудит всех 28 Markdown-файлов —
  `docs/documentation_audit_issue245.md`. Production-код не изменялся.

- **`unindexed_forms_report`: исправлено synthetic-покрытие динамического
  источника** (issue #235): UUID-заглушка заменена публичным package-owned
  marker; распределение причин закреплено детерминированным тестом.

- **`scan_forms`: удалена недостижимая ветка `SCAN_ROOT_INVALID`**
  (issue #242): после #234 невалидный корень выгрузки всегда приводит к
  `NotADirectoryError`, поэтому вторая проверка `root.is_dir()` с
  предупреждением и пустым индексом была недостижима и удалена. Код
  `SCAN_ROOT_INVALID` сохранён в `SCAN_WARNING_CODES` как зарезервированный
  legacy: `scan_warning_code()` по-прежнему разбирает ранее сохранённые
  предупреждения. Публичная сигнатура `scan_forms()` и контракт #234
  не изменились.
- **`FormScanIndex` сериализует только относительные пути** (issue #239):
  `to_dict()` записывает `form_path`, `bsl_path`, `json_path`,
  `form_elem_path` и `elem_json_path` относительно нового runtime-поля
  `scan_root`, которое само в payload не попадает. Добавлен
  `schema_version = 2`; payload без ключа считается legacy-схемой 1 с
  абсолютными путями и читается без перезаписи (read-compatible,
  write-new). `FormScanIndex.load()` принимает необязательный `root` и
  разрешает относительные пути относительно него, поэтому индекс
  переносится между каталогами и машинами. `check_drift()` разрешает пути
  baseline через `cf_export_root`, а `FormRouter` принимает `scan_root`.
  Публичная сигнатура `scan_forms()` не изменилась. Контроль на реальной
  выгрузке: 2216 форм, 0 вхождений абсолютного корня, 0 литеральных
  разделителей Windows.
- **`scan_forms()` проверяет корень выгрузки**: несуществующий путь и путь к файлу теперь немедленно вызывают `NotADirectoryError`; валидная пустая директория по-прежнему возвращает пустой индекс. При ошибочном корне `save_to` не создаётся и не перезаписывается (issue #234).
- docs: из `README.md` и module docstring `v8unpack_agent/pipeline.py`
  убраны несуществующие `index_cf()` и `rag.rebuild()`; схема пайплайна
  показывает композицию фактических функций вызывающей стороной. Добавлен
  `docs/pipeline.md`: ожидаемый вход (подготовленный `dump_root`), граница
  подготовки контейнера и библиотечной обработки, контракт
  `FormUnpacker = Callable[[FormBinSource, Path], FormArtifact]`,
  legacy-путь через `adapt_legacy_unpacker()`, семантика частичного
  результата по реальным полям `FormArtifact` и граница внешней
  индексации. В `docs/research/form_bin_issue150.md` добавлен dated
  addendum без переписывания исторического наблюдения. Исполняемый код,
  публичные сигнатуры и `__all__` не менялись (issue #228)
- fix: `is_form_stale()` при отсутствующей записи реестра поднимает явный
  `ValueError` вместо невнятного `TypeError`; сигнатура и поведение для
  `FormsIndexEntry` и словаря не изменились (issue #230)
- chore: локальные виртуальные окружения (`.venv/`, `.venv-*/`, `venv/`, `env/`)
  исключены из git; production-код и публичный API не менялись (issue #223)
- `docs/research/missing_object_attributes_issue163.md`: заполнены все 17
  полей `<заполнить>` доказанными агрегатами исследования: подпись агрегата
  `788bd54b0fe931d0`, `levels_up` 2, distinct candidates 1, контроли A/B/C
  без провалов, `FormClass` 158 / 0 / 4, `no_owner_object` 162 (100.0%),
  `path_convention_miss` и `insufficient_evidence` 0 (0.0%), случаев #160 и
  #151 — 0, исторический `pytest` 857 passed. Добавлен датированный addendum
  с указанием источника каждого числа. Исторические выводы и решение
  `keep as is` не пересматриваются, production-код и метрики coverage не
  затронуты (issue #183).
- `v8unpack_agent.__init__` больше не импортирует `form_classifier` и
  `form_router` на уровне модуля: `SERVICE_FORM_NAME_PATTERNS`, `FormClass`,
  `classify_form`, `classify_form_by_name`, `classify_form_by_bindings`,
  `FormRouter` и `RouteResult` отдаются двумя ленивыми группами `__getattr__`
  с кэшированием через `globals().update(...)`. Вместе с `form_classifier`
  перестаёт загружаться транзитивный `coverage_metric`: его тянул
  `DATA_ELEMENT_TYPES`. Состав `__all__` (42 имени), deprecated-шимы и все
  прежние способы импорта сохранены (issue #140, части A и B).
- `form_paths` осознанно остаётся единственным eager-импортом корневого
  пакета. Имя `form_paths` — одновременно подмодуль и публичная функция:
  при ленивом разрешении прямой `import v8unpack_agent.form_paths` выставил бы
  атрибут пакета в модуль, и `from v8unpack_agent import form_paths` молча
  вернул бы модуль вместо функции. Выигрыш отсутствует — модуль тянет только
  `pathlib`. Контракт закреплён тестами (issue #140, часть C).
- Холодный импорт пакета: модулей `v8unpack_agent.*` в `sys.modules` после
  чистого импорта 5 → 2 (остаются `v8unpack_agent` и `form_paths`), медиана
  10 679,1 → 278,1 µs (−97,4 %) на 9 прогонах в отдельных процессах,
  Python 3.12.3, Linux. `json`, `dataclasses` и `typing` больше не приходят
  в холодный путь (issue #140).
- tests: добавлен `tests/test_init_lazy_imports_issue140.py` — 26 проверок в
  отдельных процессах: состав `sys.modules`, гарантии #124 / #128 / #131 /
  #134, идентичность объектов при повторном обращении, разрешимость всех имён
  `__all__`, star-import, работоспособность `cli` и `runner` и коллизия имени
  `form_paths` (issue #140).

- tests: три issue-scoped модуля переименованы по конвенции `_issueNNN`
  (`test_discover_managed_forms_issue55.py`, `test_form_summary_issue69.py`,
  `test_form_classifier_issue98.py`), конвенция зафиксирована в `CONTRIBUTING.md`,
  в докстринг `form_classifier.py` добавлена ссылка на задачу #98 — #188.
- CI: добавлены pinned `ruff` 0.16.4 и `mypy` 2.3.1, конфигурация линтеров в `pyproject.toml`
  и отдельный lint job в режиме наблюдения — #161.
<!-- issue-180-followup -->
- **research:** проверка ссылочных контрактов на третьей независимой конфигурации (issue #180).
  Пересечения класса `reference_only`: `|A ∩ C| = 14`, `|B ∩ C| = 6`, `|A ∩ B ∩ C| = 6`,
  `(A ∩ C) − B = 8`, `|C − (A ∪ B)| = 1`. Доказанный объём #164 пересчитан: 14 UUID / 1 107 вхождений /
  7.04 п.п. вместо 6 / 868 / 5.52; `contradicted_by_definition = 0`. Матрица `(kind, slot)` третьей
  выгрузки — 5 пар / 7 UUID / 1 613 вхождений, `A_pairs ∩ C_pairs = 2`, `slot_stable_name_proven = 0`,
  поэтому решение #166 `keep_unresolved` сохранено. Подтверждены гарантии #167 (`without_code = 0`),
  #168 (`REFERENCE_TYPE_PREFIXES` не расширен) и #172 (нет `export_root_neighbour`). #150 —
  `not applicable`: `Form.bin` не найден. Production-код не изменён, `pytest` — 917 passed.
  Отчёт: `docs/research/third_configuration_validation.md`.

### Added

- `examples/unindexed_forms_report.py`: обезличенный детерминированный агрегат
  (`--json`), повторный замер со сверкой подписи (`--runs N`), распределение
  `FormClass`, матрица `FormClass` x `UnindexedReason` и инвариант баланса
  `forms_total == ok + failed + excluded` (issue #229).
- `docs/research/unindexed_share_issue229.md`: замер доли `elem_index_ok=False`
  по штатно распакованному `.cf` — 42 формы из 2216 (1.8953%), подпись агрегата
  `8be7db3be301b7b6`, решение по каждому `UnindexedReason` (issue #229).
- **`examples/full_pipeline_walkthrough.py`** — обезличенный сквозной пример
  публичного API, фиксирующий фактические сигнатуры (#175). Одиннадцать шагов
  от `scan_forms()` до `build_common_module_context()`; CommonModule показан
  отдельной параллельной ветвью метаданных (#151). Форма выбирается
  детерминированно, индекс сохраняется в `TemporaryDirectory` и не попадает ни
  в выгрузку, ни в репозиторий, неприменимые шаги дают `not_applicable` без
  traceback, blanket `except Exception` отсутствует. Прогон на трёх независимых
  выгрузках: 2 216 / 76 / 3 738 форм, CommonModule 651 / 4 / 242. Добавлены 16
  интеграционных тестов; production-код, публичный API и корневые импорты не
  изменены. Полный pytest — 953 passed.

- **`v8unpack_agent.common_modules`** — BSL-only pilot общих модулей
  (#151): `scan_common_modules`, `CommonModuleEntry`, `CommonModuleIndex`,
  `CommonModuleContext` и typed status `ok` / `empty` / `missing` /
  `read_error`. Доказанная раскладка A/B/C использует
  `CommonModule/{ObjectName}/CommonModule.obj.bsl`; object JSON,
  `FormContext`, `scan_forms`, `object_decoder`, `elem_parser`,
  `REFERENCE_TYPE_PREFIXES` и корневые импорты не изменены. Реальная
  проверка: 651 / 4 / 242 объектов, два отсутствующих и один пустой BSL,
  ошибок чтения UTF-8 нет, повторные прогоны детерминированы. Добавлены
  `docs/common_modules.md`, `examples/common_modules.py` и 12 синтетических
  тестов; полный pytest — 937 passed.

- исследование нессылочных типовых граней и видов метаданных без ссылочной формы
  (#166): отчёт `docs/research/non_reference_type_facets_issue166.md` и агрегация
  `scan_warnings` по машинному коду в `examples/unresolved_refs_report.py`
  (`scan_warnings_without_code`, `scan_warnings_by_code` через
  `scan_warning_code()` из #167). Класс `definition_known` разобран по парам
  «вид метаданных × нормализованный слот»: 9 пар / 28 UUID / 158 вхождений в
  выгрузке A и 1 пара / 1 UUID / 3 вхождения в независимой выгрузке B.
  Пересечение пар пусто, имена граней не доказаны ни одним независимым
  источником: все пары получили статус `single_config_only`,
  `slot_stable_name_proven` — 0.
  Итог `keep unresolved`: production-модули не изменены,
  `REFERENCE_TYPE_PREFIXES` не расширен (DocumentJournal, InformationRegister,
  Report, DataProcessor остаются вне таблицы), fallback `Ref#uuid` сохранён,
  существующие 14 422 резолюции и `data_path` не затронуты, подтверждённый
  потолок 0.00 п.п. вместо теоретических +1.00 п.п. Контроли 120/120 и 78/78 при
  покрытии 100%, два прогона детерминированы, `scan_warnings` A: 49 записей / 0
  без кода, B: 18 / 0, только `FORM_MODULE_MISSING`. Полный прогон 917 passed
  (issue #166, refs #143, #164, #167, #168).

- compare-режим `reference_only` между двумя независимыми выгрузками (#164):
  `examples/reference_only_compare.py` (`ExportStats`, `from_residual`,
  `compare_reference_only`, `compare_report`, `anonymity_guard`, `selftest`)
  и флаги `--compare-root`, `--control-threshold` в
  `examples/unresolved_refs_report.py`. Сравнивается только класс
  `reference_only` (20 UUID / 1143 вхождения из #143), классы с известной
  природой в сравнение не входят. Публикуются агрегаты, покрытие контролей
  и ранги `P01…`; UUID и локальные имена не выводятся. Коды возврата:
  2 — контроль ниже 90%, 3 — расхождение прогонов, 4 — утечка обезличенности.
  Тесты `tests/test_platform_types_cross_config_issue164.py`, 11 контролей на
  синтетике; полный прогон 880 passed. Production-модули и fallback `Ref#uuid`
  не изменены (issue #164).
  Результат сравнения (#164): контроли валидны в обеих выгрузках (покрытие
  100.00% при пороге 90), пересечение `reference_only` 6 UUID при `|A|=20`,
  `|B|=6`, `|B-A|=0`; покрытие 868 вхождений A (75.94% reference_only, 5.52%
  применимых). Итог `partially_confirmed`; #165 остаётся заблокированной до
  доказательства имён, пересчитанный потолок +5.52 п.п. до 97.24%. Отчёт:
  `docs/research/platform_types_cross_config_issue164.md`.

- **`docs/research/ref_resolver_issue143.md` + `examples/unresolved_refs_report.py`** —
  отчёт и инструмент воспроизведения исследования #143 (PR #173, squash-мерж
  `f8cd86f`). Остаток неразрешённых `Ref#uuid` после #147 классифицирован
  полностью: 48 UUID / 1301 вхождение — `definition_known` 28 (158 вхождений,
  12.14%), `reference_only` 20 (1143, 87.86%), `definition_unknown_layout` 0,
  `ambiguous` 0. Решение по всем классам — keep unresolved, прирост coverage
  0 п.п. RCA: аномалий индекса нет; 10 UUID — нессылочные типовые грани уже
  проиндексированных объектов, 18 UUID — виды метаданных вне
  `REFERENCE_TYPE_PREFIXES`. Production-код не изменён (issue #143).
- **`examples/missing_object_attributes_report.py`** — research-инструмент
  классификации форм без `FormContext.object_attributes` (issue #163).
  Разделяет две точки отказа (`object_json_path() is None` против
  `DecodeResult.ok is False`), раскладывает отказы по `DecodeError`, определяет
  структурную роль найденного JSON (`owner_object_file`, `export_root_neighbour`,
  `form_artifact`, `type_container_neighbour`, `unrelated_neighbour`) и назначает
  класс причины только по структурным признакам, без эвристик по имени формы.
  Режимы `--runs N` (подпись агрегата sha256/16, расхождение → код возврата 1) и
  `--controls` (контроли A/B/C). Вывод обезличен: количества, коды отказа, типы и
  нормализованные ключи путей вида `<root>/<L1>/<candidate>.json`; `--local-names`
  и `--csv` предназначены только для локального запуска. Production-код не изменён.
- **`docs/research/missing_object_attributes_issue163.md`** — отчёт исследования
  #163. На боевой выгрузке 2216 форм: 2054 с `object_attributes`, 162 без (7.3%).
  Все 162 — `CommonForm`; точка отказа `decode_error:header_missing` 162/162,
  `object_json_path() is None` 0, `DecodeResult.ok is False` 162. Уровень
  `ObjectName` отсутствует у 162/162, а `object_json_path()` резолвит все 162
  формы в один и тот же файл корня выгрузки (`distinct candidates = 1`, роль
  `export_root_neighbour`), поэтому найденный JSON не является объектом-владельцем
  и `HEADER_MISSING` не относится к owner-layout. Итог: `no_owner_object` 162
  (100%), решение `keep as is`; `type_out_of_scope`, `layout_unsupported`,
  `path_convention_miss`, `broken_json`, `insufficient_evidence` — по 0. Случаев
  #160: 0, случаев #151: 0. Разрез `form_classifier`: `service` 158 (97.5%),
  `unknown` 4 (2.5%), `object` 0; все 4 `unknown` — формы с пустой выжимкой
  (категория #98 / #105). Контроли: A — форма с владельцем даёт `decode.ok=True` и
  роль `owner_object_file`; B — общая форма даёт `object_name=absent` и класс
  `no_owner_object`; C — копия реального owner JSON без ключа `header` даёт
  `header_missing`, роль `owner_object_file` и класс `layout_unsupported`.
  Детерминированность: два прогона, подпись агрегата `788bd54b0fe931d0`.
  Полный `pytest` — 857 passed (issue #163).
- **Конвенция `docs/research/`** — отчёты разовых исследований по данным вынесены
  из тематических `docs/<module>.md` в отдельный каталог
  `docs/research/<тема>_issue<N>.md` и получают строку в таблице «Документация»
  корневого `README.md`. Первым отчётом в каталоге стал
  `ref_resolver_issue143.md` (#143, PR #173). Ранее такие результаты сводились
  в `docs/elem_parser.md`,
  `docs/form_classifier.md` и `docs/IMPLEMENTATION_STATUS.md` (issue #163).
- `examples/README.md` — классификация примеров по требованиям к входным
  данным: восемь самодостаточных (запускаются без аргументов на синтетике,
  годятся для регрессионного прогона) и четыре требующих реальной выгрузки
  (`extract_skd_queries.py`, `legacy_list_form_bindings.py`,
  `unresolved_refs_report.py`, `missing_object_attributes_report.py`). Зафиксировано,
  что формулировка «проверены все файлы `examples/`» без явной оговорки
  относится только к первой группе.

- `tests/test_init_lazy_imports_issue134.py` — 11 тестов в чистом subprocess:
  после `import v8unpack_agent` в `sys.modules` нет `forms_index` и
  `skd_extractor`; каждая группа грузит только свой подмодуль и не подтягивает
  чужой; повторный доступ возвращает тот же объект; корневые и прямые импорты
  дают идентичные объекты; `__all__`, прежние ленивые группы и `AttributeError`
  для неизвестного имени сохранены (issue #134, часть B).
- `v8unpack_agent.drift_checker.form_key` — публичное имя составного ключа формы
  `object_type/object_name/container_name/form_name` с содержательным docstring.
  `_form_key` остаётся тонким алиасом той же функции (`_form_key is form_key`),
  формат ключа и разделитель `/` не изменились (issue #134, PR #136).
- `tests/test_form_key_public_issue134.py` — 12 characterization/regression тестов:
  наличие docstring, идентичность алиаса, сигнатура, разделитель, побайтовое
  совпадение ключей с baseline на `main`, отпечаток набора кейсов, отложенный
  импорт в `FormRouter.reindex` и отсутствие `form_key` в корневом `__all__`.
  Полный прогон 793 → 805 passed (issue #134, PR #136).
- `tests/test_init_lazy_imports_issue131.py` — 14 тестов в чистом subprocess: после `import v8unpack_agent` в `sys.modules` нет `form_artifact`, `drift_checker`, `logging`, `hashlib` и `datetime`; подмодуль грузится по первому обращению к символу и возвращает тот же объект при повторном; корневой и прямой импорт дают идентичные объекты; `__all__`, существующие ленивые группы и `AttributeError` для неизвестного имени сохранены (issue #131, PR #132).
- **`v8unpack_agent.__all__` и ленивый `__getattr__`** — `FormContext`,
  `build_form_context` и `to_llm_prompt_fragment` экспортируются из корня
  пакета по образцу группы `FormSummary`. Загрузка остаётся ленивой:
  `import v8unpack_agent` не импортирует `form_context`, модуль
  подгружается при первом обращении к символу. Прямой импорт
  `from v8unpack_agent.form_context import ...` продолжает работать
  (issue #124).
- **`form_context.FormContext`** — frozen-датакласс с материализованным
  содержимым формы: `form_name`, `container_name`, `object_type`,
  `object_name`, `bsl_text`, `summary`, `metadata`. `FormEntry` остаётся
  карточкой указателей, `FormContext` открывает то, на что она указывает
  (issue #77).
- **`form_context.build_form_context(form_entry, unpacked_root)`** — читает
  `bsl_path` явно как UTF-8, строит `FormSummary` единственным существующим
  парсером и отбирает компактные `metadata`. Отсутствие BSL — штатный
  `None`, пустой файл модуля — `""`; отсутствие `*.elem.json` даёт пустые
  бакеты и `warnings` парсера. Второй путь разбора не вводится, привязки
  `data_path` не создаются (issue #77).
- **`form_context.to_llm_prompt_fragment(context, max_chars=-1)`** —
  детерминированный фрагмент `# FORM` → `## SUMMARY` → `## BSL`. Обрезка
  по умолчанию возвращает полный контекст без обрезки. При положительном
  лимите обрезка выполняется последним шагом, поэтому
  `len(result) <= max_chars`; `0` и значения меньше `-1` дают пустую строку
  без исключения (issue #77).
- **`tests/test_form_context.py`** — 37 тестов: BSL + elem, elem-only, форма
  без `elem.json`, отсутствующий каталог формы, отбор `metadata` без
  дублирования `FormEntry`, чтение UTF-8 с кириллицей, детерминизм, порядок
  summary раньше BSL, границы лимита `0` / отрицательного / меньше
  заголовков. Все фикстуры синтетические. Всего тестов 708 → 745
  (issue #77).
- **`examples/form_context.py`** и **`docs/form_context.md`** — синтетический
  запускаемый пример и документация: фактический API, поведение без
  BSL/elem, truncation contract и ограничения (issue #77).

- **`chain_data_path.ZeroBindingReason`** — машиночитаемая причина отсутствия
  `data_path`: `no_bind_slot`, `bind_slot_unbound_marker`,
  `bind_slot_not_a_chain`, `chain_malformed`, `chain_too_short`,
  `chain_table_not_declared`, `chain_segment_unresolved`,
  `chain_name_mismatch`, `mixed`. Общего статуса вроде `unknown` в наборе нет:
  отдельный диагностический код полезнее молчания и полезнее частичного
  «успеха» (issue #116, PR #120).
- **`chain_data_path.classify_element_zero_binding(block, segment_tables,
  form_attribute_ids, element_name=None)`** — причина по блоку `raw[11]`.
  Возвращает `None`, если цепочка разбирается и даёт подтверждённый
  `data_path`. Порядок проверок совпадает с порядком в
  `decode_chain_data_path`, поэтому первый структурный отказ важнее
  последующего сравнения имён (issue #116, PR #120).
- **`chain_data_path.classify_raw_zero_binding(...)`** — причина по целой
  записи элемента; отсутствие слота `BIND_SLOT` — самостоятельная причина,
  а не повреждённая цепочка (issue #116, PR #120).
- **`chain_data_path.aggregate_form_zero_binding(reasons)`** — причина уровня
  формы: единственная причина возвращается как есть, несколько разных дают
  `MIXED`, пустой набор — `None`. Результат не зависит от порядка элементов
  (issue #116, PR #120).
- **`tests/test_chain_zero_binding_issue116.py`** — 83 теста на девять
  категорий и регрессии: ни одной выдуманной привязки, подтверждённый путь
  #89 не меняется, входные структуры не мутируются, результат детерминирован.
  Все фикстуры синтетические. Всего тестов 675 → 708 (issue #116, PR #120).
- **`object_decoder.decode_object_attributes(object_json, type_resolver=None)`** —
  опциональный резолвер ссылочных типов. `type_resolver` получает UUID **без**
  префикса `Ref#` и возвращает читаемое имя объекта метаданных
  (`CatalogRef.Города`) либо `None`. Замена применяется к реквизитам объекта и
  к колонкам табличных частей; примитивные и уже распознанные значения
  резолверу не передаются. Отсутствие резолвера, ответ `None`, пустая строка
  или исключение внутри резолвера сохраняют безопасный fallback `Ref#<uuid>`;
  сбой пишется в `warnings` как `REF_RESOLVER_FAILED` и не прерывает
  декодирование. Существующий вызов `decode_object_attributes(path)` работает
  без изменений, сериализованный результат идентичен прежнему
  (issue #88, PR #118).
- **`FormScanIndex.reference_types: dict[str, str]`** +
  **`FormScanIndex.resolve_reference_type(uuid) -> str | None`** — глобальный
  индекс `uuid → имя ссылочного типа`. Собирается в `scan_forms` внутри уже
  существующего обхода конфигурации (`_scan_config`), второй обход дерева и
  параллельный discovery не вводятся. Подпись `resolve_reference_type`
  совместима с параметром `type_resolver`, поэтому индекс передаётся в декодер
  напрямую. UUID берутся из блока идентификации объекта `header[0][1]`
  (слоты 1–3): у объекта метаданных несколько идентификаторов, и ссылка
  реквизита адресует не обязательно слот 2. Первая запись по UUID сохраняется,
  конфликт разных объектов и неполные метаданные попадают в `scan_warnings`
  (issue #88, PR #118).
- **`scan_forms.REFERENCE_TYPE_PREFIXES`** — единая таблица соответствия вида
  метаданных и префикса ссылки: `Catalog` → `CatalogRef`, `Document` →
  `DocumentRef`, `Enum` → `EnumRef`, `ChartOfCharacteristicType` →
  `ChartOfCharacteristicTypeRef`, `ExchangePlan` → `ExchangePlanRef`,
  `BusinessProcess` → `BusinessProcessRef`, `Task` → `TaskRef`. Регистры не
  включены: ссылочного типа у них нет (issue #88, PR #118).
- **`tests/test_reference_type_resolution.py`** — 13 синтетических тестов:
  резолюция известной ссылки и передача резолверу UUID без префикса, `None`
  сохраняет `Ref#uuid`, отсутствие резолвера не меняет прежний результат,
  примитивный тип резолверу не передаётся, несколько ссылок резолвятся
  независимо, индекс различает `Catalog` и `Document` без второго discovery,
  детерминизм и предупреждение при дубликате UUID, безопасный fallback и
  диагностика при неполных метаданных, резолюция из слотов `header[0][1][1]` и
  `header[0][1][3]`, единое имя типа для всех идентификаторов одного объекта,
  `EnumRef` для перечисления, отсутствие индексации для вида без ссылочного
  типа (issue #88, PR #118).
- **`v8unpack_agent/chain_data_path.py`** — декодирование сегментных цепочек
  `data_path` в управляемых формах. Публичный API:
  `build_form_attribute_ids()`, `build_form_segment_tables()`,
  `load_form_segment_tables()`, `decode_chain_data_path()`,
  `enrich_elements_with_chain_paths()`. Блок привязки лежит в `raw[11]`
  и имеет вид `[<счётчик>, <сегмент>, ["0", <uuid типа>], <сегмент>, ...]`:
  счётчик равен числу элементов после него, записи `["0", <uuid>]` описывают
  тип звена и в пути не участвуют, `[<id>]` разрешается по дереву реквизитов
  формы (`props`, включая `child`), `[<id>, <uuid таблицы>]` — по таблицам
  определений из большого JSON формы (`$.form[0][0][3]`).
  Привязка принимается только при выполнении двух независимых условий:
  UUID таблицы объявлен в адресах определений этой формы и склейка имён
  сегментов посимвольно равна имени элемента (issue #89, PR #115).
- **`tests/test_elem_parser_issue89.py`** — 15 тестов на синтетическом
  обезличенном fixture: полная цепочка через таблицы определений, короткая
  цепочка по `props`, сборка таблиц и дерева идентификаторов, а также
  отрицательные случаи — несовпадение склейки с именем, id вне таблицы,
  чужой UUID таблицы, оборванный счётчик, блок старого формата со ссылкой
  на реквизит объекта, пустые таблицы определений, неизменность входных
  данных и файла `elem.json` (issue #89, PR #115).
- **`form_classifier.classify_no_widgets_form(form_name, reason) -> FormClass`** —
  новая точка входа для форм с `UnindexedReason.NO_TABULAR_NO_WIDGETS`.
  Возвращает `FormClass.SERVICE`, когда имя совпадает с проверенным паттерном
  или `classify_empty_tree_form` возвращает `by_service_pattern` /
  `empty_tree_name_hint`; иначе `UNKNOWN`. Ни одна форма с
  `platform_object_name_unparsed` не получает `SERVICE`.
  17 форм live-базы переведены из `UNKNOWN` → `SERVICE` (issue #109, PR #111).
- **`tests/test_form_classifier_issue109.py`** — 37 тестов (TDD RED→GREEN):
  17 параметризованных сервисных форм, граничные случаи (`ФормаЗаписи`,
  `Форма`, пустое имя, неизвестный паттерн), детерминизм, иммутабельность,
  регрессии `classify_form` и `classify_empty_tree_form` (issue #109, PR #111).
- **`UnindexedReason.TABULAR_FIELD_PROGRAMMATIC_NO_DEFS`** — программная
  `ТаблицаЗначений`/`ДеревоЗначений`, колонки не объявлены нигде: ни UUID
  в TabularField, ни `Колонки.Добавить` в модуле формы. 8 форм
  (issue #107, PR #110).
- **`UnindexedReason.TABULAR_FIELD_BSL_SOURCE_MISMATCH`** — в BSL есть
  объявления колонок, но у другого источника (`ВыбранныеСтроки` vs
  `ТабличноеПоле`). Сопоставление по имени дало бы фантомные колонки.
  11 форм (issue #107, PR #110).
- **`tests/test_elem_parser_issue103.py::test_pattern_hash_reference_fallback`**
  — регрессионный тест на Pattern-ссылки. Всего 505 тестов.
- `elem_parser.UnindexedReason` (Enum) + `elem_parser.UnindexedResult` (dataclass) —
  диагностическая классификация форм, оставшихся с `elem_index_ok=False` после
  fallback #100 и #103. Значения: `TABULAR_FIELD_EMPTY_ATTR_MAP` (A),
  `TABULAR_FIELD_NO_UUID_HITS` (B), `NO_TABULAR_NO_WIDGETS` (C),
  `NO_LEGACY_JSON` (D), `UNKNOWN` (issue #105, PR #106).
- `elem_parser.classify_unindexed_form(form_root, elem_result) -> UnindexedResult` —
  определяет причину, по которой форма не проиндексирована, и возвращает
  человекочитаемый `detail`. Функция строго диагностическая: она **не создаёт
  `data_path`**, не добавляет элементов и не мутирует переданный `ElemIndexResult`.
  Внешняя обёртка перехватывает любые исключения (best-effort), внутренняя
  `_classify_unindexed_form_impl()` содержит логику приоритетов:
  нет legacy `*.json` → **D**; нет `TabularField` → **C**;
  `load_owner_attribute_map()` пуста → **A**;
  `_tabular_field_attribute_slots()` пуст → **B**; слоты есть, но форма
  не проиндексирована → **UNKNOWN** (issue #105, PR #106).
- `tests/test_elem_parser_issue105.py` — 17 тестов в пяти классах
  (`TestCategoryA`, `TestCategoryB`, `TestCategoryC`, `TestCategoryD`,
  `TestInvariants`). Фикстура категории B использует
  `_write_catalog_json_with_header()` — валидный production-layout с секцией
  `header`, который `object_decoder` успешно декодирует: карта реквизитов
  непустая, но UUID колонок в неё не попадают. Инварианты: отсутствие
  исключений на несуществующей директории, неизменность `elem_result`,
  полнота покрытия enum (issue #105, PR #106).
- `elem_parser.extract_legacy_list_form_elements()` — fallback-чтение
  `ФормаСписка` / `ФормаВыбора` с пустым `tree` и виджетом `TabularField`
  из отдельного legacy `*.json`. Поддержаны два подтверждённых формата
  привязок колонок: упорядоченные слоты вложенного блока `"20"` и точные
  ссылки `["0", UUID]`. UUID разрешаются только через карту реквизитов
  объекта-владельца, построенную `load_owner_attribute_map()` поверх
  `object_decoder`; имя источника данных извлекается из привязки
  `TabularField`. Порядок колонок сохраняется, дубликаты удаляются,
  неоднозначные слоты пропускаются без перехода к менее строгому fallback
  (issue #103).
- `elem_parser.extract_legacy_form_elements()` + `_find_legacy_form_json()` —
  fallback-чтение обычных форм с пустым `tree` в `.elem.json`. Когда `tree`
  пуст, ищется отдельный `form/*.json` рядом с `*.elem.json` (ФормаЗаписи,
  ФормаЭлемента, ФормаОбъекта, формы обработок и отчётов). Имена реквизитов
  и тип виджета извлекаются по тегу `"14"` в узлах `form[0][0][2]` через
  тот же механизм, что `decode_legacy_data_path`. Подняло **49 форм**
  из статуса `ERROR` на реальной конфигурации УТ 10.3 без регресса по
  ранее работавшим формам. Статистика после PR:
  На этом этапе: OK 1942 / FALLBACK 49 / ERROR 225; последующая поддержка
  TabularField реализована в #103.
  (issue #100, PR #102).
- `v8unpack_agent/form_classifier.py`: `FormClass` + `classify_form_by_name()` +
  `classify_form_by_bindings()` + `classify_form()` + `classify_empty_tree_form()` —
  классификация форм на объектные и сервисные. Мастера, помощники и диалоги
  привязывают поля к временным реквизитам формы, а не к реквизитам объекта
  (`Объект.*`) — это архитектурный паттерн платформы 1С, а не пробел парсера.
  Критерий двойной (OR): по имени через `SERVICE_FORM_NAME_PATTERNS`
  (16 проверенных префиксов: `помощник`, `мастер`, `диалог`, `подбор` и др.)
  и по структуре привязок. Форма без `Объект.*` среди data-элементов —
  `service`; форма вообще без data-элементов — тоже `service`
  (информационная / навигационная). Широкие префиксы вроде `форма` в этот
  список намеренно не входят: под них попадают стандартные объектные формы
  платформы (issue #98, PR #99).
- `CoverageReport.form_class: str` + параметр `form_name` в
  `calc_data_path_coverage()` — класс формы (`"object"` | `"service"` |
  `"unknown"`) сохраняется в отчёте и сериализуется в `to_dict()`.
  По умолчанию `"unknown"` — обратная совместимость для кода, не передающего
  `form_name` (issue #98, PR #99).
- `classify_empty_tree_form(form_name) -> tuple[FormClass, str]` —
  отдельная диагностика форм с пустым `tree` в `.elem.json`. Возвращает пару
  «класс, причина»: `by_service_pattern` (совпадение с проверенным списком —
  единственный случай, когда даётся `service`), `platform_object_name_unparsed`
  (стандартное имя объектной формы платформы, красный флаг для парсера),
  `empty_tree_name_hint` (имя похоже на сервисное, подтверждения нет),
  `unparsed_empty_tree`, `no_name`. Константы `PLATFORM_OBJECT_FORM_NAMES`
  (17 стандартных имён, добавлено `ФормаОбъекта`) и `EMPTY_TREE_NAME_HINTS`
  (issue #98, PR #99; обновлено в PR #102).
- `v8unpack_agent/coverage_metric.py`: `calc_data_path_coverage(elements)` +
  `CoverageReport` — двухслойная метрика покрытия `data_path`. Знаменатель
  включает только элементы данных (`DATA_ELEMENT_TYPES`: `Field`, `InputField`,
  `Table`, `CheckBox`, `Calendar`, `Chart`, `Picture`). Служебные элементы
  (`Label`, `CommandPanel`, `Panel`, `Page`, `Group`, `Button`, `Separator`)
  вынесены в именованную константу `SERVICE_ELEMENT_TYPES` и исключены из счёта.
  Стандартные реквизиты платформы (`Код`, `Наименование`, `Родитель` и др.)
  учтены в `PLATFORM_STANDARD_ATTRIBUTES`; их корректная привязка зависит от
  резолюции `Ref#uuid` — тема #88. Отчёт `CoverageReport` хранит обе метрики:
  `bound_data_elements / data_elements` и `total_elements` для справки.
  Проверено на `Catalog/Банки`: 11/14 = 78.6% (3 неразрешённых — платформенные
  реквизиты, ждут #88); `Catalog/Контрагенты`: 45/45 = 100.0% (issue #90, PR #97).

### Changed
- **`form_context.build_form_context()` / `catalog_resolver.object_json_path()`** —
  `form_entry: Any` заменён структурными протоколами: приватный
  `_FormEntryProtocol` в `form_context` (9 read-only полей: `form_name`,
  `container_name`, `object_type`, `object_name`, `form_path`, `bsl_path`,
  `bsl_sha256`, `elem_sha256`, `warnings`) и `_FormEntryLike` в
  `catalog_resolver` (единственное поле `form_path`). Обязательные поля
  читаются напрямую — 11 обращений `getattr` убрано, опечатка в имени поля
  стала ошибкой `mypy` вместо молчаливого default. Толерантный
  `getattr(form_entry, "elem_json_path", None)` сохранён: старые индексы без
  этого поля — задокументированный контракт #57, а не долг.
  `@runtime_checkable` и runtime-`isinstance` не вводятся, `scan_forms` в
  рантайме не импортируется, ненужный `TYPE_CHECKING`-импорт `FormEntry` в
  `catalog_resolver` удалён. Публичный API, имена и порядок параметров, формат
  `FormContext` и шесть ключей `metadata` не изменились; ленивая поверхность
  прежняя — `__all__` 42, `dir()` 25, 5 eager-модулей, 4/4 ленивых групп.
  Добавлен `tests/test_form_entry_protocol_issue191.py` — 11 тестов: реальный
  `FormEntry`, структурный test double без наследования, запись без
  `container_name` как ошибка, legacy-запись без `elem_json_path`, контракт
  #172 (`object_name == ""`), отсутствие BSL и пустой BSL, неизменность
  подписи и отсутствие runtime-импорта `scan_forms`. Полный `pytest`
  953 → 964 passed (issue #191, refs #161, #140, #147, #172).

- docs(object_decoder): зафиксирована граница raw-header input / normalized
  output, добавлен contract-test отказа от normalized passthrough — #160.
- `docs(scan_forms)`: задокументирована граница резолюции ссылочных типов,
  добавлен guard-тест синхронизации таблицы `REFERENCE_TYPE_PREFIXES` — #168.
- `examples/README.md` — `missing_object_attributes_report.py` добавлен в группу
  «Требующие реальной выгрузки» с обязательным аргументом `EXPORT_ROOT`;
  формулировка «эти два файла не входят в автоматический прогон» исправлена на
  «эти файлы» — в группе стало четыре примера. Добавлен подраздел с режимами запуска
  и правилом обезличенности вывода. Счётчик группы в записи о `examples/README.md`
  выше приведён к четырём, чтобы внутри одного релиза не расходились разные числа
  (issue #163).
- `README.md` — в таблицу «Документация» добавлена строка на
  `docs/research/missing_object_attributes_issue163.md`, в список примеров —
  `examples/missing_object_attributes_report.py` (issue #163).
- `v8unpack_agent.__init__` больше не импортирует `forms_index` и
  `skd_extractor` на уровне модуля: `FormsIndex`, `FormsIndexEntry`,
  `is_form_stale` и `SkdResult`, `SkdBatchResult`, `extract_skd_queries`,
  `extract_all_skd_queries` отдаются двумя независимыми ленивыми группами
  `__getattr__` с кэшированием через `globals().update(...)`. Состав `__all__`
  и все прежние способы импорта сохранены (issue #134, часть B).
- Холодный импорт пакета: модулей `v8unpack_agent.*` в `sys.modules` после
  чистого импорта 7 → 5, медиана 11 965,3 → 10 686,6 µs (−10,7 %) на 9 прогонах
  в отдельных процессах, Python 3.12.3. `json`, `dataclasses` и `typing`
  остаются загруженными: их тянут `form_router`, `form_classifier` и
  `coverage_metric` (issue #134, часть B).
- `FormRouter.reindex` использует публичное `drift_checker.form_key` вместо
  приватного `_form_key`; отложенный импорт внутри метода сохранён. Поведение
  `reindex`, формат составного ключа и публичный API не изменились
  (issue #134, PR #136).
- `v8unpack_agent.__init__` больше не импортирует `form_artifact` и `drift_checker` на уровне модуля: `FormArtifact`, `check_drift` и `DriftReport` отдаются ленивыми группами `__getattr__` с кэшированием через `globals().update(...)`. Состав `__all__` и все прежние способы импорта сохранены (issue #131, PR #132).
- `form_router` больше не импортирует `drift_checker._form_key` в шапке модуля: импорт перенесён внутрь `FormRouter.reindex`, единственного потребителя хелпера. Публичный API `FormRouter` / `RouteResult` и поведение `reindex` не изменились (issue #131, PR #132).
- Холодный импорт пакета: модулей `v8unpack_agent.*` в `sys.modules` после чистого импорта 9 → 7, `logging` / `hashlib` / `datetime` больше не загружаются, медиана 16 801,2 → 10 964,6 µs (−34,7 %) на 9 прогонах в отдельных процессах, Python 3.12.3 (issue #131, PR #132).
- Проверка структуры блока привязки вынесена из `_chain_segments` в
  `_bind_block_items`; `_chain_segments` переиспользует её без изменения
  поведения. Параллельного декодера не появилось: классификаторы опираются на
  те же `_chain_segments`, `_segment_parts`, `_known_table_uuids` и
  `_address_key` (issue #116, PR #120).
- 42 формы с непустой картой реквизитов и нулевой привязкой больше не молчат.
  Распределение по формам: `no_bind_slot` 18, `bind_slot_not_a_chain` 12,
  `mixed` 10, `chain_too_short` 2. По элементам: `bind_slot_not_a_chain` 164,
  `no_bind_slot` 62, `chain_too_short` 30, `chain_name_mismatch` 1. Форм без
  конкретной причины 0, элементов без ярлыка 0. Подтверждённых `data_path`
  13729 — без изменений относительно `main`, прежние пути не тронуты,
  конфликтов и ложных сопоставлений нет; повторный прогон детерминирован
  (issue #116, PR #120).
- Первоначальная категория `chain_malformed` на реальных данных описывала не
  ту ситуацию: все 164 элемента имели в `raw[11]` скаляр вместо списка, а
  расхождения счётчика с составом блока не встретилось ни разу. Скаляр выделен
  в `bind_slot_not_a_chain`; `chain_malformed` остаётся за рассогласованным
  списком и на этой выгрузке даёт ноль срабатываний (issue #116, PR #120).
- `FormScanIndex.to_dict()` сериализует `reference_types`;
  `FormScanIndex.load()` восстанавливает его с backward-compat: в старых
  индексах без этого поля возвращается `{}`. Прочие поля индекса и формат
  записей форм не менялись (issue #88, PR #118).
- Ссылочный тип реквизита больше не остаётся `Ref#<uuid>` по умолчанию, если
  вызывающий код передал `type_resolver`. На контрольной выгрузке
  (15717 реквизитов) ссылочных `Ref#uuid` стало 5226 → 556, разрешено в
  читаемые имена 4670: `CatalogRef` 3197, `EnumRef` 843, `DocumentRef` 596,
  `ChartOfCharacteristicTypeRef` 25, `ExchangePlanRef` 9. Размер индекса —
  2230 записей. Изменённых нессылочных записей 0, изменённых `data_path` 0,
  предупреждений 0, исключений 0, потерянных записей 0; повторный прогон дал
  идентичный результат (issue #88, PR #118).
- Метрики #84 и #88 считаны разными версиями инструмента (15888 против 15717
  реквизитов) и не смешиваются. Число 4549, упоминавшееся в постановке #88,
  относится к другой метрике — неразрешённым Field-записям `data_path` из
  аудита #85 (issue #88, PR #118).
- **Категория B обнулена.** `TABULAR_FIELD_NO_UUID_HITS` больше не
  возвращается: 26 форм проиндексированы, 19 получили точные резоны.
  Покрытие live-базы 2169/2216 = 97.9% (было 2139/2216 = 96.5%).
  Распределение: OK 2169, C 17, BSL_SOURCE_MISMATCH 11,
  PROGRAMMATIC_NO_DEFS 8, PLATFORM_DYNAMIC 7, A 4, B 0, D 0
  (issue #107, PR #110).
- Формулировка «оставшиеся 77 форм — предмет исследования #105» заменена
  результатом: причины классифицированы, дальнейшая работа разделена на
  #107 (категория B, 48 форм), #108 (категория A, 12 форм) и
  #109 (категория C, 17 форм) (issue #105, PR #106).
- `elem_parser.parse_elem_json()`: при пустом `tree` после обычного legacy
  fallback дополнительно разбирает `TabularField` через
  `extract_legacy_list_form_elements()`. Успешно извлечённые колонки получают
  `type="TabularFieldColumn"`, `source="legacy_list_form_json"` и
  `data_path="<Источник>.<Реквизит>"` (issue #103).
- `elem_parser.parse_elem_json()`: при `tree == []` в `.elem.json` вызывается
  `extract_legacy_form_elements` (best-effort). При успехе `elem_index_ok=True`,
  `extraction_source="legacy_form_json"`; при неудаче — поведение прежнее
  (`elem_index_ok=False`, warning «Элементы формы не найдены»)
  (issue #100, PR #102).
- `form_classifier.classify_empty_tree_form()`: константа
  `PLATFORM_OBJECT_FORM_NAMES` обновлена до 17 имён (добавлено `ФормаОбъекта`)
  (issue #100, PR #102).
- `calc_coverage_from_elem_index()`: при `elem_index_ok=False` или пустом
  списке элементов возвращает `form_class="unknown"`, а не `"service"`.
  Промежуточный вариант трактовал пустой `tree` как «безопасный дефолт:
  форма без элементов не может быть объектной». Верификация на 2231 форме
  опровергла это: среди таких форм три `ФормаЗаписи` регистров сведений
  и семь основных форм `Форма` отчётов и обработок — гарантированно
  объектные, чью разметку `elem_parser` не извлёк. Отнесение их к `service`
  исключило бы объектные формы из агрегированного покрытия и замаскировало
  пробел в парсере (issue #98, PR #99).
- `coverage_metric`: импорт `form_classifier` выполняется лениво внутри функций
  (`calc_data_path_coverage`, `calc_coverage_from_elem_index`) — `form_classifier`
  импортирует `DATA_ELEMENT_TYPES` на уровне модуля, и импорт на верхнем уровне
  дал бы цикл (issue #98, PR #99).
- `elem_parser.load_owner_attribute_map()` строится из результата
  `object_decoder.decode_object_attributes`; независимая рекурсивная реализация
  обхода `header` удалена. Прежний обход собирал UUID из произвольных узлов и
  давал мусорные карты — на четырёх legacy-формах
  `DataProcessor/ВиртуальнаяАгрегацияУпаковокИСМП` карта из одной записи
  никогда не использовалась, поскольку обычные формы декодируются через `prop`.
  Число разрешённых `data_path` на production-выгрузке не изменилось:
  14134 до и после (issue #84, PR #87).
- `elem_parser`: отсутствие UUID-кандидата в управляемой форме больше не
  означает автоматическую потерю `data_path`: после UUID-декодирования
  применяется только доказуемый структурный fallback. Имена реквизитов
  собираются рекурсивно из `props`; неоднозначные `unique_prop_prefix` и
  `longest_prop_prefix` остаются неразрешёнными (issue #85, PR #86).
- `elem_parser`: разбор привязки по UUID применяется только к формам без
  `prop` (управляемым). В обычных формах UUID внутри `raw` описывают класс
  виджета, а не привязку к данным, и попытка их разрешить давала ложные
  срабатывания (issue #85).
- `elem_parser`: одноимённые записи из секций `data` и `props` схлопываются
  в одну (`_merge_source_duplicates`), приоритет у `data` — она несёт
  `path`, `page` и `data_path`. Недостающие поля добираются из проигравшей
  записи, список слитых источников сохраняется в `merged_sources`.
  Реквизиты формы без одноимённого элемента (`СправочникОбъект`) остаются
  отдельными записями; элементы с разными непустыми `path` не сливаются
  (issue #85).
- `check_drift()`: при наличии `bsl_sha256` в baseline-индексе использует hash
  как основной критерий `modified`; при отсутствии — legacy fallback через
  `bsl_mtime` (issue #38).
- `check_drift()`: при наличии `elem_sha256` в baseline-индексе заполняет
  `structure_modified`; при отсутствии (старый индекс) — тихо пропускает
  без false-positive (issue #40).
- `FormScanIndex.to_dict()` сериализует `bsl_mtime`, `bsl_sha256`, `elem_sha256`
  в JSON.
- `drift_checker._index_snapshot()` читает `bsl_mtime` из JSON-записи индекса
  вместо прямого обращения к диску через `Path(bsl).stat().st_mtime`.
- scan_forms external: bsl-файл формы ищется по кандидатам `<Container>.obj.bsl`
  (v8unpack 1.2.11) → `<Container>.obj` (legacy), приоритет у `.bsl`; типизация
  для контейнера `Form/` — по имени модуля объекта с fallback
  `ExternalDataProcessor` (#32).
- **`check_drift()` — `keys_with_baseline_elem`** теперь строится по всем ключам
  `index_elem` с непустым хэшем (не только по пересечению с `disk_keys`). Это
  позволяет elem-only формам участвовать в `structure_modified` (issue #58).
- **`check_drift()` — пересканирование для `structure_modified`** теперь вызывает
  `scan_forms(root, include_elem_only=True)` чтобы elem-only формы попали в
  `current_elem_map` (issue #58).
- **`check_drift()` — `added/removed/modified`** вычисляются по `index_keys_bsl =
  index_keys - elem_only_keys`, исключая elem-only из BSL-based логики (issue #58).
- **`_disk_snapshot()`** — убран собственный hard-coded обход 4- и 3-уровневого
  layout; обход делегирован в `scan_forms(mode=mode, include_elem_only=False)`.
  Параметр `mode` пробрасывается из `check_drift()` (issue #73).

### Fixed

- `catalog_resolver.object_json_path()` возвращал `Path` на файл первого уровня
  выгрузки для layout без уровня `ObjectName` (`CommonForm/<Форма>`,
  `object_name == ""`): подъём на 2 уровня давал корень выгрузки, а fallback
  выбирал посторонний JSON. Теперь функция возвращает `None` сразу, без поиска.
  `form_context` различает «объект-владелец отсутствует по layout» и «файл
  объекта метаданных не найден» (issue #172). Измерено на выгрузке 2216 форм:
  `object_json_not_found` 0 → 162, `decode_error:header_missing` 162 → 0,
  форм с `object_attributes` 2054 → 2054, `unexpected_context_none` 0 → 0.
  Покрытие не изменилось: исправлена диагностика и устранена возможность
  прочитать посторонний файл. 4-level layout не затронут.
- **`form_context.build_form_context(..., *, type_resolver=None)`** — контекст
  формы больше не терял читаемые имена ссылочных типов. Резолвер (обычно
  `FormScanIndex.resolve_reference_type`, #88) пробрасывается в
  `object_decoder.decode_object_attributes()`, поэтому
  `FormContext.object_attributes` содержит `CatalogRef.<Имя>` вместо
  `Ref#<uuid>` там, где UUID уже известен индексу. Параметр keyword-only:
  вызовы `build_form_context(entry, root)` работают без изменений, без
  резолвера поведение идентично прежнему, неизвестный UUID сохраняет
  безопасный fallback `Ref#<uuid>`, исключение резолвера уходит в
  `REF_RESOLVER_FAILED` и не прерывает сборку. Второй индекс не создаётся,
  `decode_object_attributes`, `catalog_resolver.resolve_data_path()` и
  `FormScanIndex` не менялись, `resolved_relations` не затронуты. Новый модуль
  `tests/test_form_context_issue147.py` — 11 тестов, фикстуры синтетические;
  846 -> 857 passed (issue #147, PR #162).
- `catalog_resolver.resolve_data_path()` больше не разбирает файл объекта
  самостоятельно и использует `object_decoder.decode_object_attributes()` как
  единственную точку декодирования raw-header. До исправления на production
  выгрузке (`Catalog/Номенклатура/CatalogForm/ФормаЭлемента`) все 65 записей `resolved_relations`
  возвращались с `resolved=false` и `synonym=null`, потому что верхнеуровневый
  ключ `header` не распознавался: функция искала нормализованные
  `Properties` / `Attributes`. После исправления резолвятся как верхнеуровневые
  реквизиты, так и реквизиты табличных частей; на той же форме
  40 `resolved=true` из 65, остальные
  25 — категории #147 / #143. Удалены `_get_attributes_section`
  и `_get_tabular_attributes_section`; добавлен ограниченный кэш по
  `(path, mtime_ns, size)` и `clear_object_cache()`. Публичная сигнатура,
  формат `ResolvedBinding` и `FormContext.resolved_relations` не изменились;
  best-effort контракт сохранён — issue #148, PR #159.
- `docs/form_classifier.md` — две относительные ссылки `../../issues/98` и
  `../../pull/99` заменены на абсолютные URL. Прежний вид резолвился только
  при рендере на github.com и был битым в локальном просмотре и в любом
  внешнем рендерере Markdown.
- Докстринги `examples/extract_skd_queries.py` и
  `examples/legacy_list_form_bindings.py` — явно указано, что скрипты требуют
  реальной выгрузки и обязательных аргументов, а завершение по ошибке
  `argparse` при запуске без аргументов является ожидаемым поведением.

- Индекс ссылочных типов на реальных данных сначала давал 0 резолюций:
  постановка #88 предполагала UUID объекта в `header[0][1][2]`, но ссылка
  реквизита адресует соседние слоты того же блока идентификации — на выборке
  из 300 ссылочных UUID слот `[1]` дал 152 совпадения, слот `[3]` — 141.
  Индексируются все валидные UUID блока `header[0][1]`; они принадлежат одному
  объекту, поэтому имя типа для них одно (issue #88, PR #118).
- **Формы с непустой картой реквизитов давали нулевую привязку `data_path`.**
  Элементы таких форм не ссылаются на реквизиты объекта по UUID: они адресуют
  вложенное поле реквизита формы цепочкой сегментов в том же слоте `raw[11]`,
  где у поддержанного ранее layout лежит одиночная ссылка. Существующий
  декодер собирал UUID рекурсивно, не находил их в карте объекта и оставлял
  элемент без привязки. На проверенной выгрузке из 2216 форм цепочечный
  декодер дал 739 привязок в 111 формах, из них 377 новых; 362 совпали с
  результатом прежнего структурного fallback, изменённых путей — 0.
  Общее число подтверждённых привязок выросло с 13352 до 13729 при неизменном
  составе элементов (50573 всего, 15887 элементов данных). Число форм с
  непустой картой и нулевой привязкой сократилось с 43 до 42
  (issue #89, PR #115).
- **`elem_parser._standard_attribute_map`** читала `data[0][1]` вместо
  `data["header"][0][1]`. Для dict-layout карта стандартных реквизитов
  всегда возвращалась пустой, из-за чего `Наименование` и `Код` не
  попадали в `attr_map` (issue #107, PR #110).
- **`elem_parser._tabular_field_attribute_slots`**: `walk_refs` распознаёт
  Pattern-ссылки `["#", UUID]` наряду с `["0", UUID]`. UUID стандартных
  реквизитов в формах-списках лежат в Pattern-блоке под тегом `"#"`.
  Закрыто 26 форм live-базы (issue #107, PR #110).
- **77 неиндексируемых форм не имели машиночитаемой причины.** После #103
  формы с `elem_index_ok=False` давали единственное общее предупреждение
  «Элементы формы не найдены», из-за чего нельзя было отличить норму
  (форма без виджетов данных) от пробела декодера. `classify_unindexed_form()`
  присваивает каждой такой форме конкретную причину. Прогон на полной
  конфигурации УТ 10.3: 2216 форм, проиндексировано 2139 (96.5%),
  неиндексировано 77 — **C** 17, **B** 48, **A** 12, **D** 0, **unknown** 0.
  Ложных `data_path` не создано, исключений 0 (issue #105, PR #106).
- **Legacy `ФормаСписка` / `ФормаВыбора` с пустым `tree` не индексировались.**
  Реализовано безопасное кросс-чтение JSON формы и метаданных владельца.
  Проверка на полной конфигурации: 2216 форм, OK 2139, fallback #103 — 160,
  ERROR 77 (до исправления 224), исключений 0, невалидных результатов #103 — 0.
  Полная регрессия: 487 тестов. Оставшиеся форматы вынесены в #105
  (issue #103).
- **49 обычных форм не возвращали элементы при `tree: []`.** ФормаЗаписи
  регистров сведений, ФормаЭлемента справочников, формы отчётов и обработок.
  Исправлено чтением `form/*.json` через `extract_legacy_form_elements`
  (issue #100, PR #102). Проверено на УТ 10.3: 3 `ФормаЗаписи` регистров
  сведений и 7 основных форм `Форма` отчётов/обработок теперь имеют
  `elem_index_ok=True`. Оставшиеся 225 форм (`ФормаСписка`/`ФормаВыбора`) —
  следующая задача (#103).
- **Сервисные формы искажали агрегированную метрику покрытия `data_path`.**
  Мастера и помощники давали 0% по объектному критерию, хотя их поля привязаны
  к реквизитам формы корректно. Теперь покрытие считается по 1957 формам
  с реально распарсенной разметкой (164 `object` + 1793 `service`), формы без
  разметки в знаменатель не входят. Верификация на 2231 директории:
  0 ошибок, 0 исключений, баланс сходится (issue #98, PR #99).
- **Вложенные реквизиты формы не участвовали в структурной резолюции.**
  Рекурсивный обход `props` теперь учитывает узлы `child` и другие дочерние
  контейнеры. На контрольной реальной выгрузке из 4549 исходно неразрешённых
  Field-записей безопасно восстановлены 3292, а 1257 оставлены без догадок;
  это результат аудита конкретной выгрузки, не универсальная метрика
  покрытия (issue #85, PR #86).
- **Элементы обычных форм не получали `data_path`.** Разбор опирался
  исключительно на UUID из `raw`, тогда как обычные формы используют
  собственный механизм привязки через `prop`. Проверено на
  `Catalog/Банки`: `ФормаЭлемента` — 8 полей с привязкой (было 0),
  `ФормаСписка` — 4 (было 0). Стандартные реквизиты `Код`,
  `Наименование`, `Родитель` в обычных формах разрешаются автоматически,
  поскольку привязка идёт по имени, а не по UUID (issue #85, PR #86).
- **Ложное предупреждение «неоднозначная привязка» на форме списка.**
  Возникало при попытке разрешить UUID виджета через карту реквизитов
  объекта. Устранено отключением UUID-ветки для обычных форм (issue #85).
- **Дубли элементов по имени в `form_elements_index`.** В формах списка
  имя реквизита формы совпадает с именем элемента, из-за чего запись
  попадала в индекс дважды — из `data` с привязкой и из `props` без неё.
  Поиск элемента по имени через `next()` мог вернуть запись без
  `data_path`. `ФормаСписка`: 11 элементов → 7 (issue #85).
- `check_drift()` / `modified`: повторная полная распаковка неизменённого `.cf`
  больше не даёт ложные `modified` — детекция переведена с `bsl_mtime` на
  `bsl_sha256` (issue #38).
- `DriftReport.modified` ранее всегда возвращал `[]` — baseline отсутствовал
  в `FormScanIndex`. Исправлено добавлением поля `bsl_mtime` (issue #18).
- scan_forms external: формы с суффиксом `.bsl` (`Form.obj.bsl`, v8unpack 1.2.11)
  не находились — режим искал только `Form.obj` без суффикса, возвращая 0 форм.
  Проверено на реальной выгрузке (13 форм: обработки + отчёты) (issue #32).
- **`_stale_keys()`: elem-only формы больше не попадают в `stale_extractions`.**
  Отсутствие `bsl_path` у elem-only форм — это дизайн, а не признак устаревшей
  экстракции. Исправлено пропуском ключей из `elem_only_keys` (issue #58).
  Проверено: 49 elem-only форм реальной конфигурации УТ 10.3 — ложный дрейф
  устранён.
- **`structure_modified` для elem-only форм**: пересечение с `disk_keys` (только
  BSL-формы) давало пустое множество — elem-only формы никогда не проверялись.
  Исправлено: кандидаты берутся напрямую из `index_elem` (issue #58).
- **`check_drift(mode="external")`: ложный `removed` для всех внешних форм
  сразу после создания baseline.** `_disk_snapshot` не имел параметра `mode`
  и возвращал 0 форм при external-layout — `removed = index_keys - {} = все`.
  Исправлено делегированием обхода в `scan_forms(mode=mode)` (issue #73).
  Проверено на реальных данных: 14 форм (ExternalDataProcessor + ExternalReport),
  `has_drift=False` сразу после baseline, изменение BSL корректно детектируется.
- **`check_drift()`: ложный дрейф при передаче файла вместо директории (issue #91).**
  Если `cf_export_root` указывал на существующий файл (например, случайно передавался
  сам `forms_index.json`), `_disk_snapshot` возвращал пустой `{}`, весь baseline
  попадал в `removed`, `has_drift=True` — полностью ложный отчёт без каких-либо
  диагностических сообщений. Исправлено: `check_drift()` теперь немедленно бросает
  `NotADirectoryError` с внятным сообщением, если `cf_export_root` не является
  существующей директорией (несуществующий путь или файл). Дополнительно: если скан
  валидной директории возвращает ноль форм при непустом baseline — выдаётся
  `logger.warning` (ранее тихий сценарий).

- **`scan_forms`: машинные коды предупреждений** — стабильный суффикс
  `[code=UPPER_SNAKE]`, публичный parser `scan_warning_code()`, legacy-compatible
  save/load и документированный перечень кодов (issue #167).
