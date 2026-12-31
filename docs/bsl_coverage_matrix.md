# Итоговая матрица BSL-покрытия (issue #209)

Документ закрывает эпик #201: для каждого вида BSL-модуля из исследования
#202 ([`research/bsl_module_inventory_issue202.md`](research/bsl_module_inventory_issue202.md))
указаны вид владельца, layout, сканер, тесты, статус в runner и post-run
report и ограничения. Остаток, который агент не обрабатывает, перечислен
явно с причиной и решением. Покрытие заявляется только для normalized-layout
`v8unpack` конфигурации; другие layout в него не входят.

Контракт записей — [`modules.md`](modules.md) (#203). Индекс модулей
включается флагом `--include-module-index` (`RunOptions.include_module_index`,
[`runner.md`](runner.md)); таблица статусов — `summary.modules`
([`run_report.md`](run_report.md)).

## Матрица поддержанных видов

`{Name}` — имя владельца, `{Cmd}` — имя команды, `{Form}` — имя формы,
`{Artifact}` — каталог распакованной внешней обработки или отчёта.

| `module_kind` | `owner_kind` | Layout (относительный путь) | Сканер | Тесты | Объект отчёта | Ограничения |
|---|---|---|---|---|---|---|
| `ordinary_application` | `configuration` | `Configuration.802.bsl` | `scan_configuration_modules` (#204) | `test_configuration_modules_issue204.py`, `test_bsl_coverage_matrix_issue209.py` | `module_ordinary_application` | файла может не быть (выгрузка B в #202): `missing` |
| `managed_application` | `configuration` | `Configuration.app.bsl` | `scan_configuration_modules` (#204) | те же | `module_managed_application` | — |
| `external_connection` | `configuration` | `Configuration.con.bsl` | `scan_configuration_modules` (#204) | те же | `module_external_connection` | — |
| `session` | `configuration` | `Configuration.seance.bsl` | `scan_configuration_modules` (#204) | те же | `module_session` | — |
| `object` | `metadata_object` | `{Type}/{Name}/{Type}.obj.bsl` для `BusinessProcess`, `Catalog`, `ChartOfAccounts`, `ChartOfCalculationTypes`, `ChartOfCharacteristicType`, `DataProcessor`, `Document`, `ExchangePlan`, `Report`, `Task` | `scan_metadata_object_modules` (#205, #434) | `test_metadata_modules_issue205.py`, `test_confirmed_module_kinds_issue434.py`, `test_bsl_coverage_matrix_issue209.py` | `module_object` | только пары, доказанные в #202 и #433; `ChartOfAccounts`, `ChartOfCalculationTypes` — на одной выгрузке |
| `manager` | `metadata_object` | `{Type}/{Name}/{Type}.mgr.bsl` для `AccumulationRegister`, `Catalog`, `DataProcessor`, `Document`, `DocumentJournal`, `ExchangePlan`, `InformationRegister`, `Report`; `Enum/{Name}/Enum.obj.bsl` | `scan_metadata_object_modules` (#205) | те же | `module_manager` | `Enum.obj.bsl` — модуль менеджера |
| `record_set` | `metadata_object` | `AccountingRegister/{Name}/AccountingRegister.obj.bsl`, `AccumulationRegister/{Name}/AccumulationRegister.obj.bsl`, `InformationRegister/{Name}/InformationRegister.obj.bsl`, `Sequences/{Name}/Sequences.obj.bsl` | `scan_record_set_modules` (#206, #434) | `test_record_set_modules_issue206.py`, `test_confirmed_module_kinds_issue434.py`, `test_bsl_coverage_matrix_issue209.py` | `module_record_set` | разбивка по `metadata_type` в `summary.modules`; `AccountingRegister`, `Sequences` — по #433, на одной выгрузке |
| `command` | `common_command` | `CommonCommand/{Cmd}/CommonCommand.obj.bsl` | `scan_command_modules` (#207) | `test_command_modules_issue207.py`, `test_bsl_coverage_matrix_issue209.py` | `module_command` | — |
| `command` | `metadata_object_command` | `{Type}/{Name}/{Type}Command/{Cmd}/{Type}Command.obj.bsl` для `Catalog`, `DataProcessor`, `Document`, `InformationRegister`, `Report`, `AccumulationRegister`, `DocumentJournal`, `ExchangePlan`, `Task` | `scan_command_modules` (#207, #985) | те же и `test_command_layouts_issue985.py` | `module_command` | последние четыре типа проверены на одной дополнительной выгрузке |
| `value_manager` | `metadata_object` | `Constant/{Name}/Constant.obj.bsl` | `scan_value_manager_modules` (#337) | `test_value_manager_modules_issue337.py`, `test_bsl_coverage_matrix_issue209.py` | `module_value_manager` | — |
| `service` | `metadata_object` | `HTTPService/{Name}/HTTPService.obj.bsl`, `WebService/{Name}/WebService.obj.bsl` | `scan_service_modules` (#337) | `test_service_modules_issue337.py`, `test_bsl_coverage_matrix_issue209.py` | `module_service` | HTTP-сервис наблюдался только в одной выгрузке |
| `object` | `external_data_processor`, `external_report` | `{Artifact}/ExternalDataProcessor.obj.bsl` (или `External/{Artifact}/...`), только `mode="external"` | `scan_external_object_modules` (#351) | `test_external_object_modules_issue351.py`, `test_bsl_coverage_matrix_issue209.py` | `module_object` | имя владельца — поле `name` из `{Artifact}/ExternalDataProcessor.json`; отчёт — по контейнеру `ReportForm`, иначе по суффиксу `.erf` / `.epf`; без имени или вида записи нет |
| `common_module` | `common_module` | `CommonModule/{Name}/CommonModule.obj.bsl` | `scan_common_modules` (#151) | `test_common_modules_issue151.py`, `test_module_index_mixed_issue208.py` | `common_module` (отдельная стадия) | в индекс модулей не входит; прежние статусы `common_modules` |
| `form` | `metadata_object_form`, `common_form` | `{Type}/{Name}/{Type}Form/{Form}/{Type}Form.obj.bsl`, `DataProcessor/{Name}/Form/{Form}/Form.obj.bsl`, `CommonForm/{Form}/CommonForm.obj.bsl` | `scan_forms` (form-pipeline) | `test_scan_forms.py`, `test_module_index_mixed_issue208.py`, `test_bsl_coverage_matrix_issue209.py` | `form` (отдельная стадия) | в индекс модулей не входит; часть форм без файла модуля (elem-only) |

Позитивный и граничный тест есть для каждого вида: профильные тесты
сканеров (#204–#207, #337) и сквозной fixture
`tests/test_bsl_coverage_matrix_issue209.py`, где каждый доказанный layout
даёт `ok`, а граничные владельцы — `empty`, `whitespace_only`, `missing` и
`read_error`. Строгий регистр имён проверяет
`tests/test_exact_case_names_issue208.py`.

## Статусы в runner и post-run report

| Статус чтения | Статус объекта | `reason_code` | Влияние на прогон |
|---|---|---|---|
| `ok` | `complete` | — | нет |
| `empty` | `excluded` | `empty` | нет, код возврата не меняется |
| `whitespace_only` | `excluded` | `whitespace_only` | нет, код возврата не меняется |
| `missing` | `excluded` | `missing` | нет, код возврата не меняется |
| `read_error` | `failed` | `read_error` | degraded, код 3 |

missing — файл модуля отсутствует в выгрузке. Это не доказывает отсутствие
модуля и не считается дефектом выгрузки.

Пороги вида «слишком много missing» не вводятся. Высокая доля `missing` у
`manager`, `value_manager` и `record_set` объясняется layout: #202 показал,
что `v8unpack` пишет файл только у объектов, где модуль есть, а отсутствующие
файлы не теряют непустой BSL-текст. Ошибок чтения на контрольных выгрузках
нет, поэтому порог не имел бы доказательной основы.

Код возврата 3 на реальной выгрузке может возникать и без модулей: его дают
формы (`partial`), общие модули и артефакты СКД. Сравнивать покрытие нужно по
`summary` и `objects` отчёта, а не по коду возврата. Групповые флаги
`--module-group` / `--skip-module-group` (#346) сужают `summary.modules` до
выбранных групп, поэтому для полного замера не используются.

## Регистр имён

Сканеры индекса модулей ищут каталоги типов, контейнеры команд и файлы
модулей по точным каноничным именам; сравнение побайтовое по
`os.scandir()` и одинаково на Linux и Windows (#208, раздел «Регистр имён в
выгрузке» в [`modules.md`](modules.md)). Каталог с неточным регистром не
находится, файл с неточным регистром даёт `missing`. Уникальность
`module_id` и `relative_path` в `ModuleIndex` проверяется без учёта
регистра.

## Замер на трёх выгрузках

Замер выполнен владельцем 4 октября 2026 на SHA
`9bc5c261f66dbb75126e610dbfc3664113a00884` эпик-ветки: runner с
`include_module_index=True` без групповых флагов, по два прогона на свежей
копии каждой выгрузки (сканер форм пишет JSON в каталоги форм, поэтому
реальная выгрузка только читалась). E1, E2, E3 — те же выгрузки, что A, B,
C в #202: совпадает число общих модулей (651 / 4 / 242) и форм с файлом
модуля.

| Проверка | E1 | E2 | E3 |
|---|---:|---:|---:|
| записей индекса модулей | 2550 | 156 | 2816 |
| `ModuleIndex` = `summary.modules` = объекты отчёта | да | да | да |
| модули, учтённые и как форма или общий модуль | 0 | 0 | 0 |
| `read_error` модулей | 0 | 0 | 0 |
| два прогона дали идентичный отчёт (без времени) | да | да | да |
| реальная выгрузка не изменилась | да | да | да |
| BSL-файлов без обработчика | 0 | 0 | 6 |

`summary.modules.by_kind`, формат `ok / empty / whitespace_only / missing / read_error`:

| `module_kind` | E1 | E2 | E3 |
|---|---|---|---|
| `command` | 105 / 0 / 0 / 0 / 0 | 3 / 0 / 0 / 0 / 0 | 70 / 0 / 0 / 0 / 0 |
| `external_connection` | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 |
| `managed_application` | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 |
| `manager` | 274 / 34 / 4 / 1016 / 0 | 0 / 0 / 0 / 74 / 0 | 119 / 55 / 2 / 1312 / 0 |
| `object` | 505 / 58 / 3 / 82 / 0 | 17 / 0 / 0 / 41 / 0 | 761 / 54 / 2 / 63 / 0 |
| `ordinary_application` | 1 / 0 / 0 / 0 / 0 | 0 / 0 / 0 / 1 / 0 | 1 / 0 / 0 / 0 / 0 |
| `record_set` | 113 / 33 / 3 / 129 / 0 | 0 / 0 / 0 / 12 / 0 | 66 / 37 / 4 / 172 / 0 |
| `service` | 4 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 | — |
| `session` | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 |
| `value_manager` | 17 / 22 / 0 / 144 / 0 | 0 / 0 / 0 / 4 / 0 | 5 / 4 / 0 / 86 / 0 |

Распределение BSL-файлов выгрузки по обработчикам: E1 — индекс модулей
1179, общие модули 650, формы 2167; E2 — 24, 4, 58; E3 — 1183, 241, 3669 и
6 без обработчика.

Дополнительно просмотрены выгрузка расширения и каталог распакованных
внешних обработок и отчётов (только чтение): в расширении BSL-файлов нет; во
внешних — 20 BSL-файлов: 6 модулей объекта внешней обработки и 14 модулей
форм. После #351 модули объекта обрабатывает `scan_external_object_modules`
(раздел «Внешние обработки и отчёты (#351)»).

## Внешние обработки и отчёты (#351)

Семантика доказана сверкой с Конфигуратором (выгрузки `.epf` / `.erf` в
файлы у Конфигуратора нет, эталон — текст модуля, сохранённый в файл):
текст `ExternalDataProcessor.obj.bsl` совпал с модулем объекта побайтно у
внешней обработки и у внешнего отчёта. Файл с тем же именем у обоих видов:
upstream распаковывает `.erf` тем же классом, что и `.epf`; файла
`ExternalReport.obj.bsl` нет. На каталоге из 14 артефактов (8 `.epf`, 6
`.erf`) файл объекта отсутствовал у 8, и у всех 8 модуль объекта в
Конфигураторе пуст, поэтому такая запись получает `missing` по общему
правилу. Имя каталога артефакта задаётся при распаковке и не является
именем объекта; имя берётся из поля `name` файла
`ExternalDataProcessor.json` (сверено с Конфигуратором). Сканер
запускается только при `mode="external"` и не входит в группы
`--module-group` (#346). Модули форм остаются в `scan_forms`.

## Остаток: необработанные BSL-файлы

После #434 шаблоны `Sequences.obj`, `ChartOfAccounts.obj`,
`ChartOfCalculationTypes.obj` и `AccountingRegister.obj` («6 без
обработчика» E3 в замере выше) берутся индексом модулей по сверке #433
([`research/configurator_check_issue433.md`](research/configurator_check_issue433.md)).
В выгрузках #438 файлы `.mgr.bsl` этих типов не встречались.
В дополнительной выгрузке #985 найдены такие файлы для трёх типов.
До проверки их семантики они остаются вне индекса.

| Шаблон | Где встретился | Причина | Решение |
|---|---|---|---|
| модули форм внешних обработок и отчётов | внешние: 14 | обрабатываются `scan_forms` в режиме `mode="external"`, а не индексом модулей | без изменений |
| `{Artifact}/ExternalDataProcessor.obj.bsl` без `ExternalDataProcessor.json` | каталог внешних обработок и отчётов только с BSL: 466 | в каталоге нет файла метаданных, имя владельца (#351) установить нельзя; модули форм (972) берёт `scan_forms` | вне индекса; нужна полная распаковка `v8unpack` |
| заимствованный или собственный объект расширения | распакованный `.cfe` | признак в JSON `v8unpack` не подтверждён | модули индексируются без различия (#435) |
| raw-layout и выгрузка Конфигуратором в файлы | — | исследован только normalized-layout | вне scope |

Unresolved-случаи не классифицируются догадкой и не дают записей, в том
числе `missing`.

## Модули расширения (#435)

Распакованный `.cfe` (корень `ConfigurationExtension.json`) индексируется
теми же сканерами; записи получают поле `extension`, а их `module_id` и
`artifact_id` поиска — префикс `extension:<имя>/`, поэтому не совпадают с
основной конфигурацией. Модули уровня расширения
`ConfigurationExtension.app.bsl` и `ConfigurationExtension.ssn.bsl` дают
`managed_application` и `session` с `owner_kind` `extension`. Записей
`missing` в расширении нет. Тесты — `test_extension_modules_issue435.py`;
контракт — раздел «Модули расширения» [`modules.md`](modules.md).

## Замер на финальном коде эпика #431 (#438)

Замер выполнен владельцем 1 ноября 2026 сборщиком `coverage_issue438_v1`
(вне репозитория, sha256 `cfb37c5c5aca586651baa1408e9e2819b81aea42d563882e02c8ed8d851c9852`) на
двух версиях кода из `git archive`: «было» — `main` `6d798c0`, «стало» —
`roadmap/431-coverage-closure` `16116e2` (весь код эпика; коммит #438
меняет только документацию и тесты). Runner с `include_module_index=True`
и без СКД работал на временной копии каждой выгрузки; оригиналы сверены по
sha256 всех файлов до и после. E1–E3 — те же выгрузки, что в замере #209;
E4 — расширение к E2, `.cfe`, распакованный `v8unpack` 1.2.13. Каталог
внешних обработок и отчётов прогнан отдельно в режиме `external` (ниже).
Результаты: `cov438_6d798c0.json` (sha256 `dd3cbcdd112a7104428cdb75a4393719831e65ea64c6bd4b5b6f5cfa96e6266e`) и
`cov438_16116e2.json` (sha256 `fda1fbfc09ec3eb7fc748dad9ddd04c59f7f27be1388f0dfca2b570aa9a6414b`) хранятся у владельца.

| Проверка | E1 | E2 | E3 | E4 |
|---|---:|---:|---:|---:|
| BSL-файлов | 3996 | 86 | 5099 | 11 |
| индекс модулей / общие модули / формы | 1179 / 650 / 2167 | 24 / 4 / 58 | 1189 / 241 / 3669 | 6 / 2 / 3 |
| без обработчика (было на `main`) | 0 | 0 | 6 | 2 |
| без обработчика (стало) | 0 | 0 | 0 | 0 |
| записей индекса модулей (было → стало) | 2550 → 2551 | 156 → 156 | 2816 → 2822 | 12 → 6 |
| runner завершён | да | да | да | да |
| оригинал не изменился (sha256 всех файлов) | да | да | да | да |
| записей runner в копию | 0 | 0 | 0 | 0 |

`summary.modules.by_kind` на «стало», формат `ok / empty / whitespace_only / missing / read_error`:

| `module_kind` | E1 | E2 | E3 | E4 |
|---|---|---|---|---|
| `command` | 105 / 0 / 0 / 0 / 0 | 3 / 0 / 0 / 0 / 0 | 70 / 0 / 0 / 0 / 0 | — |
| `external_connection` | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 | — |
| `managed_application` | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 |
| `manager` | 274 / 34 / 4 / 1016 / 0 | 0 / 0 / 0 / 74 / 0 | 119 / 55 / 2 / 1312 / 0 | 1 / 0 / 0 / 0 / 0 |
| `object` | 505 / 58 / 3 / 82 / 0 | 17 / 0 / 0 / 41 / 0 | 763 / 54 / 2 / 63 / 0 | 3 / 0 / 0 / 0 / 0 |
| `ordinary_application` | 1 / 0 / 0 / 0 / 0 | 0 / 0 / 0 / 1 / 0 | 1 / 0 / 0 / 0 / 0 | — |
| `record_set` | 113 / 33 / 3 / 130 / 0 | 0 / 0 / 0 / 12 / 0 | 67 / 39 / 5 / 172 / 0 | — |
| `service` | 4 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 | — | — |
| `session` | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 | 1 / 0 / 0 / 0 / 0 |
| `value_manager` | 17 / 22 / 0 / 144 / 0 | 0 / 0 / 0 / 4 / 0 | 5 / 4 / 0 / 86 / 0 | — |

Изменения относительно «было»:

- E3: шесть прежних файлов без обработчика стали записями индекса —
  `object` +2 (`ok`), `record_set` +4: регистр бухгалтерии `ok`,
  последовательности 2 `empty` и 1 `whitespace_only` (совпадает со
  сверкой #433).
- E4: ложные `missing` заимствованных объектов (5 `manager`, 3 `object`)
  больше не создаются; добавлены `managed_application` и `session` уровня
  расширения (#435).
- E1: одна новая запись `record_set` `missing` — каталог последовательности
  без файла модуля, общее правило `missing`; число обработанных BSL-файлов
  не изменилось.
- E2: без изменений.

Каталог внешних обработок и отчётов владельца (466 артефактов, сборщик
`coverage_issue438_v2`, sha256 `3159659d2d3f0f610aa7305ada06232868c63ea2eead4cfb6331b899949369a5`, режим `external`) на
обеих версиях: 1438 BSL-файлов, формами обработано 972, без обработчика
466 — модули объекта `{Artifact}/ExternalDataProcessor.obj.bsl`. Каталог
содержит только BSL: в артефактах нет `ExternalDataProcessor.json` и JSON
форм, поэтому сканер модулей объекта (#351) не создаёт записей и имя
владельца не угадывает. Оригинал не изменился, записей в копию нет.
Результаты `cov438x_6d798c0.json` и `cov438x_16116e2.json` — у владельца.

## Команды объектов (#985)

На трёх конфигурациях и расширении с распределением BSL из #438
повторный вызов `scan_command_modules` до и после изменения дал
105, 3, 70 и 0 записей соответственно. В дополнительной нормализованной
конфигурации из 15 172 BSL-файлов обнаружены 1 013 модулей команд.
На базе `40ad348` сканер учитывал 991 из них. После расширения
[реестра команд](command_modules.md) все 1 013 получили `ok`.

| Тип владельца | Контейнер | Файлов | В индексе до | В индексе после |
|---|---|---:|---:|---:|
| `AccumulationRegister` | `AccumulationRegisterCommand` | 2 | 0 | 2 |
| `DocumentJournal` | `DocumentJournalCommand` | 14 | 0 | 14 |
| `ExchangePlan` | `ExchangePlanCommand` | 2 | 0 | 2 |
| `Task` | `TaskCommand` | 4 | 0 | 4 |

Для воспроизведения сначала обойдите файлы независимо от сканера.
Для каждого `T/O/TCommand/C/TCommand.obj.bsl` из этих четырёх классов
сверьте `name` в `T.json` с именем каталога O и `name` в `TCommand.json`
с именем C. Проверьте, что UUID из `TCommand.id.json` встречается
один раз среди идентификаторов секции `TCommand` в `header` владельца.
Тип секции определяет `MetaDataTypes` из `v8unpack` 1.2.13. Четыре
класса команды используют `IncludeSimple` с `ext_code` для `obj`.
Во всех 22 файлах есть объявление процедуры обработки команды.
Отдельной сверки с Конфигуратором для этих классов не было.

Эти проверки нужны при исследовании формата. В работе сканер, как и для
#207, использует точный путь. Для контроля сравните с `ModuleIndex`
тип, путь, SHA-256 и идентификатор `metadata_object_command:T:O.C:command`.
На этих четырёх классах до изменения TP/FP/FN составили 0/0/22,
после — 22/0/0. Это оценка распознавания модулей команд в одном корпусе.
Синтетические проверки охватывают пять статусов чтения, регистр имён,
неподходящий контейнер и точный поиск одноимённых команд
(`tests/test_command_layouts_issue985.py`).

Отдельного исследования требуют 83 файла `{Type}.mgr.bsl` вне реестра
менеджеров (`Constant` 59, `BusinessProcess` 9, `ChartOfCharacteristicType` 6,
`SettingsStorage` 4, `ChartOfCalculationTypes` 2, `AccountingRegister`,
`ChartOfAccounts` и `Task` по одному) и один `IntegrationService.obj.bsl`.
Их назначение по одному суффиксу не устанавливается. Правила #435 для
расширений и #351 для внешних объектов без метаданных сохранены.
