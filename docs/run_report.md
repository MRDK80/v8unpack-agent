# Post-run report

`v8unpack_agent.run_report` задаёт машиночитаемый итог управляемого запуска и атомарную запись JSON. Модуль реализует библиотечный контракт issue #196; production-runner и CLI относятся к issue #198.

## Граница ответственности

Модель поддерживает три вида единиц обработки:

- `form`;
- `common_module`;
- `skd_artifact`.

Статусы результата: `complete`, `partial`, `failed`, `excluded`. Объекты со статусом `excluded` учитываются отдельно и не входят в `found`.

Обязательный инвариант:

```text
found = complete + partial + failed
discovered = found + excluded
```

`partial` и `failed` требуют `stage` и `reason_code`. `complete` не допускает полей деградации. `excluded` требует явный `reason_code`.

Запуск пайплайна, выбор стадий и причин деградации, запись отчёта на диск и отображение итога в exit code относятся к production runner и CLI — см. [docs/runner.md](runner.md). Сам модуль `run_report` ничего не запускает и код возврата не выбирает.

## Статусы макетов СКД (#933)

Для одного макета передайте [результат экстрактора](skd_extractor.md#статусы-результата-issue-287)
в `skd_status` по полям. Предупреждения всего пакета к отдельному макету
не относятся.

```python
from v8unpack_agent.run_report import skd_status

status, reason_code = skd_status(
    result.skd_extracted,
    has_warnings=bool(result.warnings),
    status=result.status,
)
```

Действует первая подходящая строка таблицы.

| `SkdResult.status` | `skd_extracted` | `has_warnings` | Статус объекта | `reason_code` |
|---|---|---|---|---|
| `error` | любой | любой | `failed` | `skd_not_extracted` |
| `query_extracted` | `False` | любой | `failed` | `skd_not_extracted` |
| `schema_without_query` | `False` | любой | `excluded` | `schema_without_query` |
| `schema_without_datasets` | `False` | любой | `excluded` | `schema_without_datasets` |
| `not_schema` | `False` | любой | `excluded` | `not_schema` |
| `query_extracted` | `True` | `True` | `partial` | `skd_warning` |
| `query_extracted` | `True` | `False` | `complete` | — |
| Прочие сочетания | любой | любой | `failed` | `skd_unknown` |

При штатном отсутствии запроса экстрактор может добавить пояснение в
`warnings`. Такой макет входит в `discovered` и `excluded` и сам по себе
не приводит к деградации. При ошибке чтения, разбора, записи или удаления
`skd_queries.json` экстрактор возвращает `error`, даже если успел прочитать
запросы в память (#901).

Прежний вызов без `status` (или с `status=None`) сохраняет поведение #196.
При `skd_extracted=True` применяется правило для `query_extracted`, при
`False` — для `error`. Для различения причин отсутствия запроса нужен
явный `status`.

## Пример

```python
from pathlib import Path

from v8unpack_agent.run_report import (
    ObjectRunResult,
    PostRunReport,
    RunObjectKind,
    RunObjectStatus,
    RunSummary,
    write_post_run_report,
)

objects = (
    ObjectRunResult(
        object="Document/Example/Form/Main",
        object_kind=RunObjectKind.FORM,
        status=RunObjectStatus.COMPLETE,
    ),
)
report = PostRunReport(
    schema_version=2,
    completed=True,
    started_at="2026-01-01T00:00:00Z",
    finished_at="2026-01-01T00:00:01Z",
    summary=RunSummary.from_objects(objects),
    objects=objects,
)
write_post_run_report(report, Path("post-run.json"))
```

Родительский каталог target должен существовать. Writer создаёт временный файл в том же каталоге, записывает UTF-8, выполняет `os.replace()` и по возможности удаляет временный файл при ошибке. Если замена не состоялась, существующий target сохраняется.

## Детерминированность

Перед сериализацией объекты сортируются по виду, логическому имени, статусу, стадии и причине. JSON формируется с фиксированными параметрами и завершается переводом строки.

## Безопасность данных

Модель отклоняет:

- абсолютные POSIX- и Windows-пути;
- многострочные сообщения;
- traceback-маркеры;
- некорректные машинные коды.

В отчёт нельзя передавать исходный BSL/JSON, строки подключения, имена хостов и другие чувствительные значения. Реальные отчёты запуска не должны коммититься.

## Существующие классификации

`unindexed_reason_code()` и `decode_error_reason_code()` возвращают исходные значения существующих enum без создания копий. `scan_warning_reason_code()` делегирует разбор канонической функции `scan_warning_code()`. Для CommonModule и SKD предусмотрено явное отображение доказанных статусов в общий результат.

Коды предупреждений сканера публикуются в верхнем регистре, а модель требует нижний. `scan_warning_reason_code()` регистр не меняет: нормализация и fallback-код для legacy-предупреждений без маркера выполняются на стороне runner (#198).

Корневой `v8unpack_agent.__init__` намеренно не расширяется: модуль импортируется напрямую, чтобы не менять контракт ленивых импортов до завершения #140.

## Сериализованный JSON-файл

Конструктор `PostRunReport` и layout готового файла — два разных уровня.

Форма конструктора Python и layout JSON-файла не идентичны по вложенности.

Это намеренный контракт сериализатора, а не расхождение модели: `to_dict()`
группирует метаданные запуска в объект `run`, тогда как конструктор принимает
`completed`, `started_at` и `finished_at` плоским списком аргументов.

### Python model

```python
report = PostRunReport(
    schema_version=2,
    completed=True,
    started_at="2026-01-01T00:00:00Z",
    finished_at="2026-01-01T00:00:01Z",
    summary=summary,
    objects=(),
)
```

### Пример сериализованного файла

`write_post_run_report()` пишет детерминированный JSON: `ensure_ascii=False`,
`indent=2`, `sort_keys=True` и завершающий перевод строки. Порядок ключей
алфавитный и стабилен между запусками.

```json
{
  "fatal_error": null,
  "objects": [],
  "run": {
    "completed": true,
    "finished_at": "2026-01-01T00:00:01Z",
    "started_at": "2026-01-01T00:00:00Z"
  },
  "schema_version": 2,
  "summary": {
    "complete": 0,
    "discovered": 0,
    "excluded": 0,
    "failed": 0,
    "found": 0,
    "partial": 0,
    "reference_resolution": {
      "applicable": 0,
      "resolved": 0,
      "unresolved": 0,
      "unresolved_by_class": {
        "ambiguous": 0,
        "definition_known": 0,
        "definition_unknown_layout": 0,
        "reference_only": 0
      },
      "unresolved_uuids": 0,
      "unresolved_uuids_by_class": {
        "ambiguous": 0,
        "definition_known": 0,
        "definition_unknown_layout": 0,
        "reference_only": 0
      }
    }
  }
}
```

### Ключи верхнего уровня

| Ключ | Назначение |
|------|------------|
| `schema_version` | Версия схемы отчёта, которую записывает runner, равна `2`. |
| `run` | Состояние и времена управляемого запуска. |
| `summary` | Счётчики результата прогона. |
| `objects` | Детализированные результаты по объектам. |
| `fatal_error` | Санитизированная run-level ошибка либо `null`. |

### Объект run

| Поле | Значение |
|------|----------|
| `run.completed` | Runner завершился управляемо. |
| `run.started_at` | Время старта прогона. |
| `run.finished_at` | Время завершения прогона. |

`run.completed` равно `true` при управляемом завершении runner. Это не
синоним кода возврата 0 и не утверждение об отсутствии `partial` или
`failed` объектов.

### Инварианты summary

```text
found = complete + partial + failed
discovered = found + excluded
```

Для пустого success-отчёта обе суммы равны нулю.

Поля конструктора `RunSummary` — `found`, `complete`, `partial`, `failed` и `excluded`. Ключ `discovered` в файле вычисляется моделью как `found + excluded` и не передаётся в конструктор.

### Degraded-завершение

При degraded-прогоне отчёт остаётся полным:

```text
код возврата CLI: 3
run.completed: true
fatal_error: null
summary.partial > 0 либо summary.failed > 0
```

Код 3 означает пригодный, но неполный результат, а не управляемый fatal.

### Managed fatal

```text
run.completed: false
fatal_error: объект
код возврата CLI: 4
```

Политика кодов возврата описана в [runner.md](runner.md).

### Чтение файла

```python
import json
from pathlib import Path

payload = json.loads(Path("post-run.json").read_text(encoding="utf-8"))
completed = payload["run"]["completed"]
```

Обращение к `completed` на верхнем уровне приводит к `KeyError`: поле
находится внутри объекта `run`.

## Виды объектов индекса модулей (#208)

Поле `object_kind` дополнено десятью значениями `module_command`,
`module_external_connection`, `module_managed_application`, `module_manager`,
`module_object`, `module_ordinary_application`, `module_record_set`,
`module_service`, `module_session`, `module_value_manager`. Они появляются
только при включённом индексе модулей. Отображение статусов чтения описано в
[docs/runner.md](runner.md). Ключи верхнего уровня и `schema_version`
не изменились.

### Сводка резолюции ссылочных типов `summary.reference_resolution` (#288)

С `schema_version = 2` прогон по умолчанию (`RunOptions.include_reference_resolution=True`)
добавляет в `summary` блок `reference_resolution`: `applicable`, `resolved`,
`unresolved`, `unresolved_uuids` и разбивку остатка `unresolved_by_class` /
`unresolved_uuids_by_class` по классам `definition_known`,
`definition_unknown_layout`, `reference_only`, `ambiguous`. Инварианты:
`applicable = resolved + unresolved`, сумма по классам равна `unresolved`
(и `unresolved_uuids` для счётчиков UUID). Метрика считается тем же кодом
(`v8unpack_agent.reference_resolution`), что и
`examples/unresolved_refs_report.py`. UUID, имена и пути в блок не попадают.

Непустой остаток не меняет статусы объектов и код возврата: fallback
`Ref#uuid` корректен. Он отражается в сводке и одним предупреждением с кодом
`REFERENCE_TYPES_UNRESOLVED` в `RunOutcome.scan_warnings` (только счётчики).

Конструктор `PostRunReport` принимает `schema_version=1` только при
`reference_resolution=None`. При `RunOptions.include_reference_resolution=False`
runner пропускает блок `summary.reference_resolution` и сохраняет версию 2.
В выводе `v8unpack-agent-run --json` версия отчёта находится в
`data.report.schema_version`. Поле `schema_version` верхнего уровня
содержит независимую версию [оболочки CLI](cli_json.md) — строку `"1.0"`.

### Таблица статусов `summary.modules`

При включённом индексе модулей в `summary` появляется необязательный ключ
`modules`. Он содержит `by_kind` (по виду модуля), `record_set_by_metadata_type`
(разбивка `record_set` по типу метаданных) и `note`. В каждой строке: `ok`,
`empty`, `whitespace_only`, `missing`, `read_error`, `total` и
`owners_checked`.

В `summary.excluded` для модулей входят `empty`, `whitespace_only` и
`missing`; `read_error` попадает в `failed`. Таблица сверяется с объектами
отчёта при создании `PostRunReport`; несовпадение отклоняется. Без ключа
`modules` отчёт совпадает с прежним.

Фрагмент таблицы (только вид `service`):

```json
{
  "by_kind": {
    "service": {
      "empty": 0,
      "missing": 1,
      "ok": 0,
      "owners_checked": 2,
      "read_error": 0,
      "total": 2,
      "whitespace_only": 1
    }
  },
  "note": "missing — файл модуля отсутствует в выгрузке. Это не доказывает отсутствие модуля и не считается дефектом выгрузки",
  "record_set_by_metadata_type": {}
}
```

## Группы модулей и `summary.modules` (#346)

При выборе групп (`--module-group`, `--skip-module-group`) записи и
`summary.modules.by_kind` строятся только по выбранным группам; схема отчёта
и ключи верхнего уровня не меняются. Дубли между отключёнными группами не
проверяются: их записи не создаются.



## Агрегаты динамического анализа (#217)

При включённом анализе опциональный `summary.dynamic_analysis` хранит только
счётчики форм, bound-операций и кандидатов. Default-off не добавляет ключ.
Схема отчёта сохраняется; CLI JSON-envelope не меняется.
[Контракт, статусы, инварианты и ограничения](dynamic_forms_context.md).
