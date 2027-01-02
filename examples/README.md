# Примеры

Все примеры обезличены: реальные выгрузки, имена баз, хосты и строки
подключения в репозитории не хранятся.

Сценарии делятся на две группы по требованиям к входным данным;
импортируемые host-компоненты описаны отдельно. Различие
существенно при проверке изменений: первая группа запускается «как есть» и
годится для регрессионного прогона, вторая без выгрузки принципиально не
стартует и проверяется только вручную на машине с данными.

Категория, входные данные, ожидаемый результат и поведение без данных
зафиксированы в module docstring каждого примера (issue #246), чтобы этот
README и код не расходились. Соответствие проверяется тестом
`tests/test_examples_contract_issue246.py`.

Каталог входит в область статической проверки типов: область задана
`[tool.mypy] files` в `pyproject.toml`, локальный gate и CI выполняют одну
команду `mypy` без аргументов (issue #264, #268). Ожидаемый результат — RC=0;
число проверенных файлов зависит от текущего состава пакета и `examples/` и
постоянным контрактом не является (#317).

[Автономный пример отчёта](verified_export_report.py) запускается командой
`python -m examples.verified_export_report` из корня проекта.
[Руководство](../docs/agent_security_quickstart.md) разделяет выбор исходника,
проверку и разрешение записи.

## Компонент доверенного исполнителя

`validated_report_executor.py` (#483) — импортируемый reference host для
[проверки отчётов](../docs/action_validation.md). Без вызовов не читает и
не пишет данные; root, индексированный контракт и отдельный каталог отчёта
предоставляет доверенный клиент. Native calls проходят только через wrapper,
доступа модели к raw writer/shell/сети в примере нет. Это не самодостаточный
end-to-end LLM прогон и не OS sandbox.

`agent_reference_client.py` (#484) — импортируемый клиент Qwen/Llama с
явными deterministic/native/reader режимами, фиксированными инструкциями и
[протоколом calibration](../docs/agent_reference_client.md). Без вызова host
не работает с сетью/файлами. `examples` оформлен как пакет для импорта и
`python -m examples.agent_reference_client` из клона.

Исследовательские `fact_reference_host.py` и `fact_reference_host_v2.py` (#497) принимают полный
набор ссылок, материализуют отчёт на host и вызывают прежний validator;
импорт не вызывает модель. Модельные refs получили NO-GO, production default
не меняется. [Контракт и результаты](../docs/fact_reference_host.md).

`bounded_fact_agent.py` (#498) — импортируемый research JSON controller с
конечными повторами; default не допускает модель без host admission.
[Политика и ограничения](../docs/bounded_fact_agent.md).

`snapshot_report_executor.py` (#499) — opt-in host с неизменяемым снимком,
одноразовым validation ticket и Linux dirfd writer. Без входов не пишет;
другие платформы явно unsupported. Это snapshot-correct, не OS sandbox и
не новый допуск модели. [ADR/контракт](../docs/snapshot_report_executor.md).

`form_report_executor.py` (#500) — opt-in host для проверенных статических
реквизитов формы, отдельного request и snapshot-only report. Publisher общий
с R13, Linux-only эффект, без вызовов модели при импорте.
[Реальный вход/полнота/validator](../docs/form_evidence.md).

`provenance_chain.py` (#501) — [producer/consumer](../docs/report_provenance.md):
корректный report сохраняет недоверенные значения; отдельный host receipt и
независимый downstream validator не дают JSON/hash labels полномочий.
Linux snapshot-only effect, не OS sandbox.

`snapshot_selection_agent.py` (#502) — новый [combination/1](../docs/snapshot_selection.md):
один model-facing namespace, полная selection перед materialization, независимый
R15consumer. [R16: 4596 строк, срезы и ограничения](../docs/research/final_acceptance_issue502.md)
воспроизведены полностью. Это reference/research-only, без общего/default
допуска модели; отдельные static threshold GO не отменяют прежние NO-GO.

Начните с [единого руководства подключения агента](../docs/agent_security_quickstart.md):
синтетический пример blocked/committed без модели, затем границы интеграции LLM.

Для просмотра двух сохранённых предложений и фактических изменений
файлов запустите `python scripts/demo_unicode_image_issue523.py` из корня.
[Условия и полный офлайн-повтор](../docs/research/unicode_image_acceptance_issue523.md#проверить-на-синтетических-данных)

## Самодостаточные (запускаются без аргументов)

Создают синтетические данные во временном каталоге и удаляют их за собой.
Установленная платформа 1С и выгрузка не требуются.

| Файл | Что показывает |
|---|---|
| `basic_usage.py` | базовый сценарий индекса форм и проверки устаревания |
| `chain_form_bindings.py` | сегментные цепочки вложенных `data_path` |
| `coverage_metric.py` | метрика покрытия по элементам данных |
| `form_bindings.py` | подтверждённые привязки `data_path` элементов |
| `form_context.py` | `FormContext` и компактный фрагмент для промпта |
| `form_rag_dispatch.py` | полный офлайн-цикл `FormContext` → `FormRagIndex` → `FormDispatcher` с учебным эмбеддером (#312) |
| `unified_search.py` | синтетический общий поиск по формам и нескольким видам модулей (#368) |
| `reference_types.py` | резолюция `Ref#uuid` через индекс выгрузки и платформенную таблицу (#165), fallback для неизвестного UUID |
| `unindexed_forms_report.py` | отчёт по неиндексируемым формам |
| `zero_binding_reasons.py` | машиночитаемые причины нулевой привязки |

Проверить группу целиком:

```bash
for f in examples/basic_usage.py examples/chain_form_bindings.py \
         examples/coverage_metric.py examples/form_bindings.py \
         examples/form_context.py examples/form_rag_dispatch.py \
         examples/reference_types.py examples/unified_search.py \
         examples/unindexed_forms_report.py examples/zero_binding_reasons.py; do
    python "$f" > /dev/null || echo "FAIL $f"
done
```

### `form_rag_dispatch.py` (issue #312)

Сквозной офлайн-пример RAG-маршрутизации на настоящих публичных классах:
`build_form_context()` → `FormRagIndex.build(contexts, embedder)` →
`save(index_dir)` → `load(index_dir, embedder)` → `FormDispatcher.dispatch()`.
Запуск из корня репозитория в dev-окружении (`pip install -e ".[test]"`):

```bash
python examples/form_rag_dispatch.py; echo "RC=$?"
```

Сценарии на одних и тех же синтетических формах:

| Запрос | Ветвь | Ожидаемо |
|---|---|---|
| `ФормаЗаказа` | точное попадание `FormRouter` | `source=router`, `confidence=1.000000`, эмбеддер не вызывается |
| `печать списка заказов` | промах роутера → RAG | три результата `source=rag`: `0.816497`, `0.408248`, `0.408248` |
| `печать списка заказов`, `rag=None` | промах без RAG | один результат `source=router`, `matched=[]`, `confidence=0.000000`, warning роутера |
| `совершенно другой запрос` | промах → RAG | три результата с одинаковым `0.707107`: RAG возвращает ближайших, а не доказанное совпадение |

`ToyKeywordEmbedder` — учебный детерминированный эмбеддер: он отмечает наличие
четырёх подстрок и не моделирует смысловую близость. Значения `confidence`
иллюстрируют интерфейс и не характеризуют качество настоящего semantic search;
эмбеддер и порог отсечения выбирает вызывающий код. Пакет эмбеддера не
содержит, пример не обращается к сети и не принимает ключей.

Дополнительно показано:

- `build()` получает ровно полный `to_llm_prompt_fragment(ctx)`; сокращённый
  состав `form` + `summary` (#146) выводится отдельно и в индекс не попадает —
  `build()` параметра `sections` не принимает;
- бюджет `max_chars` (#125) передаётся в `build()` как есть; тексты для
  эмбеддера не содержат абсолютного пути выгрузки (#142), отрицательное знание
  (#141) приходит внутри фрагмента без переработки;
- `rag_index.npz` и `rag_meta.json` пишутся во временный каталог вне
  синтетической выгрузки, в meta нет путей, выдача после `load()` совпадает,
  `load()` без эмбеддера отклоняется `RagLoadError`.

Самопроверка встроена: при расхождении ветвей, `source`, `matched` или
`confidence` с ожидаемыми значениями пример печатает `Самопроверка: FAIL` и
завершается с RC=1. Детерминизм и обезличенность stdout в CI проверяет
`tests/test_examples_determinism_issue251.py`. Режима работы с реальной
выгрузкой нет.

### `unified_search.py` (issue #368)

```bash
python examples/unified_search.py
```

Корпус в памяти: две формы и модули object/manager/record_set/common_module.
Публичные типы и API поиска, не scanner и не проверка layout выгрузки.
Показаны снимок build/load, exact, ambiguous, semantic, фильтр, нулевой
бюджет и index_not_ready без эмбеддера. Снимки удаляются; сети и внешних
данных нет. hashed-bow-demo — механика, не качество поиска.
Самопроверка: RC=0/1; повторяемость stdout — тест #251.
CLI, JSON и exit codes: [search_cli](../docs/search_cli.md).

## Требующие реальной выгрузки

Имеют обязательные аргументы командной строки. Запуск без выгрузки штатно
завершается ошибкой `argparse` — это ожидаемое поведение, а не дефект. В
автоматический прогон эти файлы не входят.

| Файл | Обязательные аргументы | Источник данных |
|---|---|---|
| `extract_skd_queries.py` | `--unpack-dir`, `--output` | распакованный внешний отчёт `.erf`: запросы СКД извлекает публичная функция `v8unpack_agent.skd_extractor.extract_skd_queries()` из контейнера `Template/<ИмяСхемы>/Template.bin` (#253), собственного разбора и файла `metadata` пример больше не использует; помимо `--output` публичная функция всегда пишет `skd_queries.json` в корень переданной выгрузки; коды возврата: RC=0 — JSON записан, в том числе с пустым набором, RC=1 — нет каталога выгрузки или контейнера схемы, RC=2 — ошибка argparse |
| `legacy_list_form_bindings.py` (historical, #252) | `FORM_DIR` | каталог формы из выгрузки v8unpack; опциональный `--export-root` печатает ссылку на форму относительно корня выгрузки, без него выводится имя каталога формы — абсолютных путей в выводе нет (#262); для диагностики неиндексируемых форм используйте `unindexed_forms_report.py`; коды возврата: RC=0 — форма проиндексирована, RC=1 — `elem_index_ok=False` (штатная диагностика, не ошибка), RC=2 — ошибка argparse |
| `unresolved_refs_report.py` | `CF_EXPORT` | каталог распакованной выгрузки конфигурации |
| `missing_object_attributes_report.py` | `EXPORT_ROOT` | корень выгрузки `cf_export` конфигурации |
| `common_modules.py` | `EXPORT_ROOT` | корень выгрузки `cf_export` конфигурации |
| `full_pipeline_walkthrough.py` | `EXPORT_ROOT` | корень выгрузки `cf_export` конфигурации |
| `search_export.py` | `EXPORT_ROOT`, опционально `--mode external` | корень выгрузки конфигурации или внешних обработок и отчётов: общий поиск и индекс модулей; RC=0 — проверки пройдены, RC=1 — нарушена механика поиска или выгрузка изменилась, RC=2 — ошибка argparse |

У `unresolved_refs_report.py` по умолчанию печатается только обезличенный
агрегат: ранги UUID, нормализованные указатели, виды метаданных и
платформенно-стандартные имена. Флаги `--local-names` и `--annex` выводят
локальные имена форм и реквизитов и предназначены только для локального
разбора — их вывод не публикуется и не коммитится (CSV уже покрыт маской
`*.csv` в `.gitignore`).

Формулировка «проверены все файлы `examples/`» в отчётах о задачах относится
только к первой группе, если явно не указано, что прогон выполнялся на
выгрузке.

### `search_export.py` (issue #404)

Путь пользователя после установки: каталог выгрузки → поисковый корпус
(формы, модули #201, карточки владельцев) → фрагменты → снимок → точный и
смысловой поиск → контекст под бюджет.

```bash
python examples/search_export.py /path/to/cf_export
python examples/search_export.py /path/to/external_export --mode external
```

Вывод — один обезличенный JSON-агрегат: состав корпуса и причины
исключения, виды включённых модулей, связи владельцев, число фрагментов и
размер снимка, результаты на детерминированной выборке из 10 артефактов
(точный поиск по id и по имени, смысловой поиск без дублей в пределах
`top_k`, фильтр форм, контекст с `max_chars=400`), `export_unchanged` и
итог `checks`. Имена, пути, идентификаторы и BSL-текст не печатаются.

Эмбеддер — `hashed-bow-demo`: механика, а не качество ранжирования. Снимок
строится во временном каталоге вне выгрузки. Выгрузка только читается: до и
после прогона сравниваются размер и время изменения каждого файла. Синтетика
пример проверяет тест `tests/test_examples_search_export_issue404.py`.

### `common_modules.py` (issue #151)

Обнаруживает общие модули и читает `CommonModule.obj.bsl` строго как UTF-8.
По умолчанию выполняет два прогона и проверяет детерминированность:

```bash
python examples/common_modules.py /path/to/cf_export --runs 2
```

Вывод содержит только количества по typed status `ok`, `empty`, `missing`,
`read_error`, число дубликатов и проверки относительности путей. Имена
модулей, BSL-текст и абсолютные пути не печатаются.

### `full_pipeline_walkthrough.py` (issue #175)

Эталонный сквозной пример композиции публичного API: показывает фактические
сигнатуры на реальной распакованной выгрузке. Не является
production-оркестратором и не добавляет нового API.

```bash
python examples/full_pipeline_walkthrough.py /path/to/cf_export
python examples/full_pipeline_walkthrough.py /path/to/cf_export --skip-skd
```

Одиннадцать шагов: `scan_forms()` → сохранение индекса во временный файл →
`check_drift()` → детерминированный выбор одной `FormEntry` →
`object_json_path()` + `decode_object_attributes()` → `parse_elem_json()` +
`calc_coverage_from_elem_index()` → `classify_form()` →
`build_form_context()` + `to_llm_prompt_fragment()` → `discover_elem_forms()` →
`extract_all_skd_queries()` → `scan_common_modules()` +
`build_common_module_context()`.

Шаг 11 — отдельная параллельная ветка метаданных (#151), а не продолжение
выбранной формы: form pipeline и CommonModule не смешиваются в одном типе
данных.

| Опция | Назначение |
|---|---|
| `--max-prompt-chars N` | лимит длины LLM-фрагмента; `-1` — без обрезки (по умолчанию) |
| `--skip-skd` | пропустить шаг 10: обход всей выгрузки может быть долгим |
| `--skip-common-modules` | пропустить шаг 11 |

| Код возврата | Значение |
|---|---|
| 0 | pipeline пройден; неприменимые шаги отмечены `not_applicable` |
| 2 | `EXPORT_ROOT` не существует или не является каталогом |
| 3 | нарушен ожидаемый публичный контракт |

Поддерживается только config-layout распакованной выгрузки: `--mode` не
добавлен намеренно, потому что сквозной прогон на external-layout не проверен.
Флага `--runs` тоже нет: детерминированность структурных статусов закреплена
тестом `test_repeated_run_is_deterministic`, а не флагом.

Вывод по умолчанию обезличен: количества, флаги, статусы `ok` / `degraded` /
`not_applicable` / `skipped`, generic `object_type`, длины строк, коды
`scan_warnings` через `scan_warning_code()` и обезличенный
`selected_form_index`. Имена объектов, форм и контейнеров, пути, UUID,
BSL-текст, тексты запросов СКД и полный LLM-промпт не печатаются.

Скрипт не изменяет выгрузку: индекс сохраняется в системный временный каталог
через `TemporaryDirectory` и удаляется автоматически; шаг 2 печатает
`saved_inside_export: false` как самопроверку.

### `missing_object_attributes_report.py` (issue #163)

Классифицирует формы без `FormContext.object_attributes` по доказуемым классам
причин: `no_owner_object`, `type_out_of_scope`, `layout_unsupported`,
`path_convention_miss`, `broken_json`, `insufficient_evidence`. Класс
назначается только по структурным признакам — расположению найденного JSON
относительно формы, объекта и корня выгрузки, — а не по имени формы.
Production-код не используется на запись.

```bash
python examples/missing_object_attributes_report.py /path/to/cf_export --runs 2
python examples/missing_object_attributes_report.py /path/to/cf_export --controls
```

| Режим | Назначение |
|---|---|
| `--runs N` | N прогонов; агрегат сводится в подпись sha256/16, расхождение даёт код возврата 1 |
| `--controls` | контроли A (форма с владельцем), B (общая форма), C (реальный owner JSON без `header`) |
| `--local-names` | **только локально**: печать реальных имён форм |
| `--csv PATH` | **только локально**: построчная таблица |

Вывод по умолчанию обезличен: печатаются количества, коды `DecodeError`, типы
метаданных, структурные роли и нормализованные ключи путей вида
`{root}/{L1}/{candidate}.json`. Имена форм, имена объектов, UUID и абсолютные
пути не выводятся.

Результаты `--local-names` и `--csv` в PR, issue и коммиты не попадают; `*.csv`
остаётся под `.gitignore`. Отчёт исследования: `docs/research/missing_object_attributes_issue163.md`.

### compare-режим `reference_only` (issue #164)

Проверяет гипотезу #164: UUID класса `reference_only` — идентификаторы типов,
объявляемых платформой, а не объекты конкретной конфигурации. Сравнивается
только класс `reference_only`: у `definition_known` природа уже установлена
в #143, поэтому в сравнение он не входит.

```bash
python examples/unresolved_refs_report.py /path/to/export_A     --compare-root /path/to/export_B --runs 2
python examples/reference_only_compare.py --selftest
```

| Флаг | Назначение |
|---|---|
| `--compare-root` | корень второй независимой выгрузки; включает compare-режим |
| `--control-threshold` | минимальное покрытие позитивного контроля, по умолчанию 90 |
| `--selftest` (у компаратора) | синтетические контроли, выгрузка не нужна |

Compare-режим `unresolved_refs_report.py` подключает
`examples/reference_only_compare.py` через `importlib`: каталог `examples/`
не является пакетом, поэтому файл загружается по пути, а регистрация в
`sys.modules` выполняется до `exec_module` — иначе `dataclasses` не резолвит
строковые аннотации при `from __future__ import annotations`.

Компаратор `reference_only_compare.py` намеренно не использует публичный
API (#253): он не читает выгрузку — агрегаты ему передаёт
`unresolved_refs_report.py`, а `re`, `json` и `sha256` обслуживают вердикты,
ранги `P01..Pnn` и `anonymity_guard` методики #164. Части, воспроизводимой
через `scan_forms` / `object_decoder`, в файле нет, поэтому переводить
нечего.

| Код возврата | Значение |
|---|---|
| 0 | сравнение выполнено, контроли валидны |
| 1 | каталог выгрузки не найден |
| 2 | покрытие контроля ниже порога — результат недействителен |
| 3 | два прогона дали разный агрегат |
| 4 | в публичный вывод попал UUID или hex-блоб |

Публичный вывод обезличен: агрегаты обеих выгрузок, покрытие контролей, размеры
множеств, доли вхождений и ранги `P01…Pnn`. UUID, имена конфигураций, объектов,
форм и реквизитов, а также локальные пути не печатаются; перед печатью текст
проходит `anonymity_guard`. Таблица `Pxx → UUID` остаётся в памяти процесса.

Нулевое пересечение двух разных релизов платформы фиксируется как
`insufficient_evidence`, а не как опровержение гипотезы. Совпадение UUID
разрешает считать запись платформенной, но не разрешает присвоить ей имя —
для имени нужно отдельное доказательство (#165).

Фактический результат (#164): A — 2216 форм / 15723 применимых вхождения /
`reference_only` 20 UUID / 1143; B — 76 форм / 254 / `reference_only` 6 UUID / 45.
Контроли валидны в обеих выгрузках (покрытие 100.00% при пороге 90). Пересечение
`|A^B|=6`, `|A-B|=14`, `|B-A|=0`; покрытие вхождений A 868 (75.94% reference_only,
5.52% применимых), B 45 (100.00% / 17.72%). Итог: `partially_confirmed`, exit code 0.

Отчёт исследования: `docs/research/platform_types_cross_config_issue164.md`.

## Динамический источник в synthetic report

Синтетический режим `unindexed_forms_report.py` использует публичный
`PLATFORM_DYNAMIC_SOURCE_MARKER` пакета и детерминированно включает один случай
`tabular_field_platform_dynamic`. Реальные выгрузки, UUID и пути не требуются.


## Динамические операции формы (#218)

`python -m examples.dynamic_forms_demo` из корня checkout с установленным
пакетом демонстрирует synthetic declared-структуру, условное создание
с exact-ссылкой и partial-именем, exact setter и unresolved receiver.
Вывод — `framed`; модели и конфигурация в runtime не запускаются.
Пример использует исходники после #211, а не опубликованный v0.4.0.
[Контракт и ограничения](../docs/dynamic_forms_coverage.md).

## Обычная форма EPF с одной кнопкой

[Пример обратной сборки из шаблона](ordinary_form_hello/README.md) содержит
тестовый EPF и команды сборки, повторного извлечения и проверки кнопки в 1С.

Для сравнения можно [создать EPF с нуля](ordinary_form_hello/README.md#создание-epf-с-нуля).
[Декларативный генератор](ordinary_form_generator/README.md) строит EPF
с вложенными страницами, реквизитами и командами по JSON и BSL.
Этот пример генерирует метаданные, макет и модуль с обработчиком.

[Проверка генератора на УТ и БП](../docs/ordinary_form_acceptance.md)
разделяет автоматическую повторную распаковку и проверку поведения
в клиенте. Для самостоятельного старта используйте синтетический договор
из руководства генератора.

## Правки в CF, EPF и ERF

[Примеры редактирования](ordinary_form_edits/README.md) включают исходные образцы, команды сборки и проверки после повторной распаковки. В 1С можно нажать новую кнопку, выполнить соседнюю команду после удаления пункта меню и сравнить результат отчёта до и после замены запроса.
