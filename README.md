# v8unpack-agent

Прикладной инструмент над upstream-распаковщиком `v8unpack`: превращает
выгрузку конфигурации 1С в читаемый текстовый слой, машиночитаемую опись
форм и компактный контекст для LLM.

Пакет даёт агенту сведения о формах и модулях. С `0.2.0` — индекс BSL и
общий поиск. Нечитаемые данные помечаются как неполные.

## Подключение LLM-агента

[Вводное руководство](docs/agent_security_quickstart.md) проводит от выбранного
источника до проверенного отчёта: синтетический пример без модели, затем
подключение своего клиента и обработка отказов. `framed` обозначает недоверенные
данные, но не гарантирует послушание модели. Полномочия и проверку перед записью
задаёт host; обходной writer или shell снимает эту границу. Возможности opt-in,
покрытие ограничено, примеры не имеют общего production-допуска.

Контракты и ограничения — в [docs](docs/agent_security_quickstart.md),
готовые компоненты и условия запуска — в [examples](examples/README.md).

Практические эксперименты с Qwen и Llama, инъекциями из исходников 1С,
Unicode и изображений описаны в статье
[«Атаки на ИИ-агентов»](https://infostart.ru/1c/articles/2846486/).
В ней разобраны результаты сравнения `legacy` и `framed`, проверка отчёта
перед записью и ограничения защиты.

Для проверки Unicode, OCR и границы записи см. [итоги эксперимента
и офлайн-демо](docs/research/unicode_image_acceptance_issue523.md).

## Границы и non-goals

- Пакет не распаковывает контейнер сам: дерево выгрузки готовит upstream
  `v8unpack`, а агент работает с уже раскрытым каталогом.
- Production-адаптера одиночного `Form.bin` в пакете нет: реализацию
  распаковщика передаёт вызывающая сторона.
- Функций `index_cf()` и `rag.rebuild()` не существует. Векторный индекс
  `FormRagIndex` и `FormDispatcher` — библиотечные классы с внешним
  эмбеддером ([form_rag](docs/form_rag.md)); в CLI и pipeline не встроены.
- Пакет не подключается к живой информационной базе и не читает её данные.

## Кто что решает

[Карта входов, результатов и проверок версии 0.5](docs/trust_boundaries.md)

| Компонент | Ответственность |
|---|---|
| upstream `v8unpack` | распаковка контейнеров в дерево файлов |
| `v8unpack-agent` | опись форм, текстовый слой, индексы, контекст, отчёт о запуске |
| вызывающая сторона | реализация распаковщика формы и решения по degraded-результату |

## Установка

Кандидат `0.6.0rc1` включает расширенный генератор обычных форм в
[примерах проекта](https://github.com/MRDK80/v8unpack-agent/tree/main/examples/ordinary_form_generator),
обновлённый каталог CLI, сканирование внешних форм с явно заданным владельцем
и расширенный структурный разбор СКД.
[Примечания к кандидату](https://github.com/MRDK80/v8unpack-agent/blob/main/docs/releases/0.6.0rc1.md).

Последний стабильный выпуск на PyPI — `0.5.0`.
[Примечания к 0.5.0](https://github.com/MRDK80/v8unpack-agent/blob/main/docs/releases/0.5.0.md).

Установка опубликованного релиза из PyPI:

```bash
pip install v8unpack-agent
```

Неопубликованное состояние `main` — из Git:

```bash
pip install git+https://github.com/MRDK80/v8unpack-agent.git
```

Установка для разработки из клона:

```bash
pip install -e ".[test]"
```

upstream `v8unpack` нужен для извлечения текстов, включая `.erf`.

## Быстрый старт: CLI

Режим `legacy` по умолчанию сохраняет прежнее представление.
Для контекста генерационной модели явно включите `--representation framed`.
Разметка выделяет недоверенные данные и сама по себе не предотвращает
prompt injection. Инструкции потребителя и проверку действий см. в
[руководстве по интеграции](docs/agent_security_quickstart.md).

Один прогон — один отчёт и один код возврата. На вход подаётся каталог
уже распакованной выгрузки.

```bash
v8unpack-agent-run <корень_выгрузки> --report-path post-run.json
```

Аргумент `--report-path` обязателен, значения по умолчанию нет, а
каталог-родитель должен существовать заранее.

| Код | Значение |
|---:|---|
| 0 | все объекты обработаны полностью |
| 2 | ошибка аргументов или корень не является каталогом |
| 3 | degraded: есть частичные или отказавшие объекты |
| 4 | управляемая фатальная ошибка пайплайна |
| 5 | ошибка записи отчёта |
| 6 | фатальная ошибка и ошибка записи одновременно |

Degraded — неуспешное завершение, а не успех. Машинный вывод — флаг `--json`
([`docs/cli_json.md`](docs/cli_json.md)). Полное описание аргументов, стадий и кодов причин —
в [`docs/runner.md`](docs/runner.md), схема отчёта — в
[`docs/run_report.md`](docs/run_report.md).

## Восстановление обычной формы

```bash
v8unpack-agent restore-ordinary-form capture.json restored-form
```

Команда готовит файлы обычной формы версии `0-27` для сборки через
`v8unpack.build`. [Как получить входные данные и собрать контейнер](docs/ordinary_form_data.md).

[Три примера полного цикла в 1С](examples/ordinary_form_edits/README.md) показывают, как добавить кнопку в CF, удалить пункт меню в EPF и изменить запрос СКД в ERF.

## Сборка обычной формы из декларации

В клоне репозитория [пример генератора обычных форм](examples/ordinary_form_generator/README.md)
собирает синтетическую EPF из JSON и модуля BSL в отдельном каталоге. Для
проверки структуры генератор повторно распаковывает EPF. Прикладные
сценарии, зависящие от данных, прав или владельца формы, проверяйте
отдельно в клиенте 1С. [Объём приёмки эпика #593](docs/ordinary_form_acceptance.md).

## Быстрый старт: общий поиск

Положите текстовую выгрузку в каталог `export`. Первая команда создаёт
`index.json` рядом с ним, вторая читает снимок и выводит JSON с результатом.

```bash
python -m v8unpack_agent.search_cli build export --snapshot index.json --embedder hashed-bow-demo
python -m v8unpack_agent.search_cli query export --query "Форма" --snapshot index.json --embedder hashed-bow-demo
```

`hashed-bow-demo` — механика, не качество; см. [`docs/search_cli.md`](docs/search_cli.md).

## Быстрый старт: Python

Каноническая цепочка: обнаружение источников, распаковка по `FormBinSource`,
обновление индекса.

```python
from pathlib import Path

from v8unpack_agent import unpack_all_forms, update_forms_index
from v8unpack_agent.form_artifact import FormArtifact
from v8unpack_agent.form_identity import FormBinSource, discover_form_sources

dump_root = Path("unpacked_cf")
unpacked_root = Path("text_layer")


def extract_form_texts(source: FormBinSource, root: Path) -> None:
    """Замените заглушку записью текстов формы в каталог source.form_id."""
    raise NotImplementedError("подключите распаковщик Form.bin")


def unpack_one(source: FormBinSource, root: Path) -> FormArtifact:
    extract_form_texts(source, root)
    return FormArtifact.for_source(root, source)


sources = discover_form_sources(dump_root)
print(f"Найдено форм: {len(sources)}")

artifacts = unpack_all_forms(dump_root, unpacked_root, unpack_one)
index = update_forms_index(dump_root, unpacked_root, artifacts)
index.save(Path("forms_index.json"))
```

Код выше — шаблон: до запуска замените `NotImplementedError` реальным
извлечением текстов. Артефакт возвращается только после успешной записи.
Распаковщик получает `FormBinSource` и корень текстового слоя — ровно два
аргумента. Существующая трёхаргументная реализация подключается только через
`adapt_legacy_unpacker()`. Подробный разбор и отбор по `form_ids` — в
[`docs/pipeline.md`](docs/pipeline.md), готовые сценарии — в
[`examples/README.md`](examples/README.md).

## Пайплайн

| Шаг | Функция | Результат |
|---|---|---|
| опись форм | `scan_forms()` | `FormScanIndex` с layout-метаданными и индексом ссылочных типов |
| обнаружение источников | `discover_form_sources()` | `FormBinSource` с каноническим `form_id` |
| распаковка | `unpack_all_forms()` | `FormArtifact` на каждую форму |
| структура формы | `parse_elem_json()` | элементы и привязки `data_path`, best-effort |
| реквизиты объекта | `decode_object_attributes()` | `Properties` и `TabularSections` |
| классификация | `classify_form()` | `object`, `service` или `unknown` |
| внешние отчёты | `unpack_erf()` | текстовый слой и запросы СКД |
| индекс актуальности | `update_forms_index()` | `FormsIndex` с ключом `form_id` |
| контроль дрейфа | `check_drift()` | `DriftReport` по хешам |
| контекст для LLM | `build_form_context()` | `FormContext` и промпт-фрагмент |

## Ключевые возможности

- Одноимённые формы разных владельцев не затирают друг друга: идентичность —
  `form_id`, а не имя.
- Формы без кода попадают в опись: elem-only ветка заполняет `elem_json_path`.
- Частичный результат всегда явный: `extraction_ok=False` невозможен без
  непустого `extraction_warnings`.
- Ссылочные типы реквизитов сначала разрешаются по объектам выгрузки, затем
  по доказанной таблице платформенных типов (#165). Неизвестный UUID остаётся
  `Ref#<uuid>` и не угадывается.
- Сервисные формы отделены от объектных, чтобы метрика покрытия не занижалась
  архитектурным паттерном платформы.
- Дрейф детектируется по хешам модуля и структуры, а не только по времени
  изменения файла.
- Сериализация индексов переносима: в файлы пишутся только относительные
POSIX-пути, одинаковые на POSIX и NT.

## Версии схем

У каждого артефакта своя независимая версия схемы. В таблице указаны версии при записи.

| Артефакт | Версия | Где описан |
|---|---:|---|
| `FormsIndex` | 2 | [`docs/pipeline.md`](docs/pipeline.md) |
| `FormScanIndex` | 2 | [`docs/scan_forms.md`](docs/scan_forms.md) |
| post-run report | 2 | [`docs/run_report.md`](docs/run_report.md) |
| Оболочка `v8unpack-agent-run --json` | `"1.0"` | [`docs/cli_json.md`](docs/cli_json.md) |

`FormScanIndex` также читает версию 1. Модель `PostRunReport` допускает версию 1
только без блока `summary.reference_resolution`.

## Публичная поверхность

| Модуль | Основные имена | Канонический документ |
|---|---|---|
| `scan_forms` | `scan_forms`, `FormEntry`, `FormScanIndex`, `scan_warning_code` | [scan_forms](docs/scan_forms.md) |
| `pipeline` | `unpack_all_forms`, `unpack_erf`, `update_forms_index`, `FormUnpacker` | [pipeline](docs/pipeline.md) |
| `form_identity` | `FormBinSource`, `discover_form_sources`, `select_sources`, `adapt_legacy_unpacker` | [pipeline](docs/pipeline.md) |
| `form_artifact` | `FormArtifact` | [pipeline](docs/pipeline.md) |
| `forms_index` | `FormsIndex`, `FormsIndexEntry`, `is_form_stale` | [pipeline](docs/pipeline.md) |
| `runner`, `cli` | `RunOptions`, `RunOutcome`, `run_pipeline` | [runner](docs/runner.md) |
| `run_report` | `PostRunReport`, `ObjectRunResult`, `write_post_run_report` | [run_report](docs/run_report.md) |
| `elem_parser` | `parse_elem_json`, `ElemIndexResult`, `UnindexedReason` | [elem_parser](docs/elem_parser.md) |
| `form_classifier` | `classify_form`, `FormClass`, `classify_empty_tree_form` | [form_classifier](docs/form_classifier.md) |
| `coverage_metric` | `calc_data_path_coverage`, `CoverageReport` | [form_classifier](docs/form_classifier.md) |
| `object_decoder` | `decode_object_attributes`, `DecodeResult`, `DecodeError` | [object_decoder](docs/object_decoder.md) |
| `catalog_resolver` | `resolve_data_path`, `ResolvedBinding` | [catalog_resolver](docs/catalog_resolver.md) |
| `form_context` | `FormContext`, `build_form_context`, `to_llm_prompt_fragment`, `ALL_SECTIONS` / `SECTION_*` | [form_context](docs/form_context.md) |
| `form_summary` | `build_form_summary`, `to_normalized_json` | [form_summary](docs/form_summary.md) |
| `form_router` | `FormRouter`, `form_paths` | [form_router](docs/form_router.md) |
| `form_rag` | `FormRagIndex`, `RagBuildError`, `RagQueryError`, `RagLoadError` | [form_rag](docs/form_rag.md) |
| `form_dispatcher` | `FormDispatcher` | [form_router](docs/form_router.md) |
| `common_modules` | `scan_common_modules`, `build_common_module_context` | [common_modules](docs/common_modules.md) |
| `modules` | `ModuleEntry`, `ModuleIndex`, `scan_*_modules`, `to_llm_module_fragment` | [modules](docs/modules.md) |
| `bsl_facts`, `evidence_context`, `action_validation` | факты и действия | [API](docs/action_validation.md) |
| `dynamic_forms` | модель динамических операций (opt-in) | [API](docs/dynamic_forms.md) |
| `dynamic_forms_binding` | связи динамических кандидатов (opt-in) | [API](docs/dynamic_forms_binding.md) |
| `dynamic_forms_context` | `DynamicFormAnalysis`, `DynamicAnalysisSummary`, `analyze_dynamic_form` | [API](docs/dynamic_forms_context.md) |
| `dynamic_forms_detector` | прямые динамические операции BSL (opt-in) | [API](docs/dynamic_forms_detector.md) |
| `task_evidence`, `form_evidence`, `report_provenance` | | [BSL](docs/task_evidence.md), [Form](docs/form_evidence.md), [Chain](docs/report_provenance.md) |
| `search_contract` | `ArtifactRef`, `SearchDocument`, `SearchQuery`, `SearchResult`, `OwnerLink` | [search_contract](docs/search_contract.md) |
| `search_corpus` | `build_search_corpus`, `build_form_inputs`, `read_module_text`, `SearchCorpus` | [search_corpus](docs/search_corpus.md) |
| `search_fragments` | `fragment_module`, `fragment_corpus`, `verify_fragmentation` | [search_fragments](docs/search_fragments.md) |
| `search_index` | `build_index`, `query_index`, `save_index`, `load_index`, `EmbedderIdentity` | [search_index](docs/search_index.md) |
| `search_dispatch` | `SearchDispatcher`, `ExactCatalog`, `DispatchResult` | [search_dispatch](docs/search_dispatch.md) |
| `search_context` | `build_search_context`, `SearchContext` | [search_context](docs/search_context.md) |
| `search_api`, `search_cli` | `collect_search_corpus`, `search_with_context` | [search_cli](docs/search_cli.md) |
| `managed_forms` | `discover_elem_forms`, `ElemFormEntry` | [managed_forms_structure](docs/managed_forms_structure.md) |
| `skd_extractor` | `extract_skd_queries`, `extract_all_skd_queries` | [skd_extractor](docs/skd_extractor.md) |
| `drift_checker` | `check_drift`, `DriftReport` | [drift_checker](docs/drift_checker.md) |

## Документация

### Начало работы

- [Текущее состояние реализации](docs/IMPLEMENTATION_STATUS.md)
- [Процесс контрибуции](CONTRIBUTING.md)
- [История изменений](CHANGELOG.md)

### Пайплайн и запуск

- [Контракт пайплайна и `FormUnpacker`](docs/pipeline.md)
- [Production runner, CLI и коды возврата](docs/runner.md)
- [Схема отчёта о запуске](docs/run_report.md)

### Формы и разбор

- [Структура элементов и `UnindexedReason`](docs/elem_parser.md)
- [Классификация форм и метрика покрытия](docs/form_classifier.md)
- [Сводка по форме](docs/form_summary.md)
- [Контекст для LLM](docs/form_context.md)
- [Маршрутизация путей формы](docs/form_router.md)
- [Структура управляемых форм](docs/managed_forms_structure.md)
- [Структура внешних обработок и отчётов](docs/external_forms_structure.md)
- [Запросы СКД](docs/skd_extractor.md)

### Метаданные и индексы

- [Опись форм и индекс ссылочных типов](docs/scan_forms.md)
- [Реквизиты объекта из raw-секции `header`](docs/object_decoder.md)
- [Разрешение `data_path`](docs/catalog_resolver.md)
- [Общие модули](docs/common_modules.md)
- [Модель BSL-модулей `ModuleEntry` и `ModuleIndex`](docs/modules.md)
- [Итоговая матрица BSL-покрытия](docs/bsl_coverage_matrix.md)
- [Контракт общего поиска по формам и модулям](docs/search_contract.md)
- [Поисковый корпус: адаптеры форм и модулей](docs/search_corpus.md)
- [Фрагментация и поисковая подготовка текста](docs/search_fragments.md)
- [Общий смысловой индекс и снимок](docs/search_index.md)
- [Точный поиск и диспетчер смыслового fallback](docs/search_dispatch.md)
- [Контекст результатов поиска и бюджет LLM (#327)](docs/search_context.md)
- [Общий поиск: CLI, JSON и офлайн-пример (#328)](docs/search_cli.md)
- [Матрица поискового покрытия видов артефактов (#372)](docs/search_coverage.md)
- [Контроль дрейфа](docs/drift_checker.md)

### Исследования

Датированные протоколы с агрегатами; выводы не переписываются задним числом.

- [Доля неиндексированных форм](docs/research/unindexed_share_issue229.md)
- [Разрешение ссылочных типов](docs/research/ref_resolver_issue143.md)
- [Нессылочные типовые грани](docs/research/non_reference_type_facets_issue166.md)
- [Кросс-конфигурационная проверка типов](docs/research/platform_types_cross_config_issue164.md)
- [Пустые реквизиты объекта](docs/research/missing_object_attributes_issue163.md)
- [Структура `Form.bin`](docs/research/form_bin_issue150.md)
- [Валидация на третьей выгрузке](docs/research/third_configuration_validation.md)
- [Инвентаризация BSL-модулей](docs/research/bsl_module_inventory_issue202.md)
- [Поисковое представление форм и модулей, eval-набор (#321)](docs/research/search_representation_issue321.md)

### Примеры и политики

- [Исполняемые примеры](examples/README.md)
- [Политика ветвления](docs/branch_protection.md)
- [Аудит документации](docs/documentation_audit_issue245.md)

## Известные ограничения

- Динамика управляемых форм — opt-in (`--dynamic-analysis`): восемь видов
  операций и 13 свойств, source-факты с отдельными статусами, без гарантии
  runtime-дерева. [Матрица и измерения](docs/dynamic_forms_coverage.md)
  показывают качество анализа и отложенный остаток. Data flow #216
  отложен по quality gate; для крупных деклараций есть
  [отдельное исследование](docs/research/declarations_issue562.md) без изменения runner.

- Обычные (неуправляемые) формы хранят разметку в бинарном виде и частично
  не читаются; такие формы получают `unknown` и исключаются из знаменателя
  метрики.
- В `Pattern` поддержаны составные типы и подтверждённые квалификаторы.
  Неизвестные варианты остаются неполными. См. [границы декодера](docs/object_decoder.md).
- Индекс ссылочных типов строится только для видов метаданных с доказанной
  ссылочной формой; остальные UUID остаются `Ref#<uuid>`.
- Для `mode="external"` можно явно передать `owner_index` от сканирования
  конфигурации владельца. Без него разрешаются только известные платформенные
  типы. См. [внешние ссылки](docs/scan_forms.md#ссылки-во-внешних-формах).
- Индекс BSL-модулей (`--include-module-index`) покрывает только доказанные
  layout normalized-выгрузки конфигурации и модули объектов внешних
  обработок и отчётов в режиме `external` (#351), а также распакованного
  расширения (#435). Подтверждены также команды `Task`, `DocumentJournal`,
  `ExchangePlan` и `AccumulationRegister` (#985). Остаток перечислен в [матрице покрытия](docs/bsl_coverage_matrix.md).
- Общий поиск: покрытие по видам артефактов, пробелы и измеренные группы
  ниже планки — в [матрице поискового покрытия](docs/search_coverage.md).
  Качество — на синтетике; локальная модель и `--min-score` (#407, #408) —
  [search_local_model](docs/search_local_model.md).
- Распаковщики из `examples/` и тестов — заглушки и не читают бинарный
  формат.

## Тесты

```bash
pytest
```

Фикстуры синтетические: реальная выгрузка для прогона не требуется. Порядок
работы с ветками, проверки перед PR и требования к обезличенности описаны в
[CONTRIBUTING.md](CONTRIBUTING.md).

## Связанное

- [`saby-integration/v8unpack`](https://github.com/saby-integration/v8unpack) —
  upstream-распаковщик на Python, лицензия MIT.
- [«Конвейер форм 1С отчитался зелёным. Верим?»](https://infostart.ru/1c/articles/2794715/) —
  разбор полноты входа, честных статусов, переносимости индексов и границ
  обработки `Form.bin`.
- [«Как искать по коду, когда не знаешь имени»](https://infostart.ru/1c/articles/2834168/).
- [«Атаки на ИИ-агентов»](https://infostart.ru/1c/articles/2846486/) —
  эксперименты с prompt injection в выгрузках 1С, форматом `framed`,
  проверкой записи и границами защиты.

## Лицензия

MIT — см. [LICENSE](LICENSE).
