# Интроспекция CLI-контракта (issue #259)

Машиночитаемый каталог команд для AI-агентов и автоматизации: агент узнаёт
фактический CLI-контракт без разбора README и человеческого `--help`.

## Интерфейс

```bash
v8unpack-agent-run --describe-cli
```

Флаг обрабатывается до разбора аргументов и должен быть единственным
аргументом. Результат — один JSON-объект в одной строке stdout, код 0,
stderr пуст. Выгрузка не читается, файлы не пишутся, вывод не зависит от
текущего каталога, локали и окружения. `--help` не меняется и флаг не
показывает.

### Рассмотренные альтернативы

| Вариант | Решение | Причина |
|---|---|---|
| Глобальный флаг до argparse | выбран | не меняет `--help`, parser и exit codes существующих команд |
| Подкоманда `v8unpack-agent-run describe` | отклонён | у команды позиционный `export_root`: подкоманда изменила бы разбор и help |
| Подкоманда с флагом `--json` | отклонён | смешивает каталог с операционным envelope #258 и его версией |
| Отдельный console script | отклонён | новая точка входа расширяет публичную поверхность сверх задачи |

## Каталог

| Поле | Значение |
|---|---|
| `schema_version` | `"1.2"` — добавлены команды редактора (#979). В 1.1 появился `--representation` (#461) |
| `kind` | `"v8unpack-agent.cli-catalog"` |
| `json_contract` | `kind` и `schema_version` envelope `--json` ([cli_json](cli_json.md)); версия каталога с ним не смешивается |
| `usage_error` | `exit_code` 2, `source` `argparse` — общая ошибка разбора для всех команд |
| `commands` | конечные формы команд, сортировка по имени |

Побочные эффекты перечисляются полностью, включая запись в выгрузку:
`v8unpack-agent-run` создаёт, заменяет или удаляет устаревший `skd_queries.json` в `export_root`, если не задан
`--skip-skd` (#428).

Запись команды: `name`, `invocation` (argv-префикс), `parameters`,
`side_effects`, `exit_codes`, `json_mode` (`flag` и `error_codes` либо
`null`, если JSON-режима нет).

Параметр: `name`, `kind` (`positional`/`option`), `required`, `type`
(`path`, `string`, `integer`, `number`, `boolean`), `repeatable`, `choices`
(или `null`), `default`. Справочный текст не включается.

Позиционные параметры следуют в порядке вызова, флаги отсортированы по имени.
Каталог обходит те же парсеры, которые используют runner, поиск и редактор.
Коды выхода и побочные эффекты заданы в типизированных реестрах. Тесты
сверяют их с реальными вызовами команд.

Ошибка разбора общая для всех команд и описана в `usage_error` (код 2).
Для runner и поиска код 2 также означает недопустимый `export_root`.

### Редактор (с версии каталога 1.2)

Поле `invocation` содержит два элемента — `v8unpack-agent` и имя операции.
У всех четырёх операций `json_mode` равен `null`, успешный код равен 0.

- [Операции с формой](ordinary_form_data.md) `restore-ordinary-form`,
  `add-ordinary-form-button` и `remove-ordinary-form-menu-item` читают `data`
  и создают четыре файла в новом каталоге `destination`. Добавление кнопки
  также читает `--handler-body`. Ошибки входных данных и правки дают 2,
  ошибки записи дают 5.
- [Замена запроса](skd_extractor.md#замена-запроса-в-макете-внешнего-отчёта)
  `replace-skd-query` читает `template` и `--query-file` и создаёт файл
  `destination`. Ошибки данных дают 2, ошибки ввода-вывода дают 5.

## Пример для агента

```python
import json
import subprocess

proc = subprocess.run(
    ["v8unpack-agent-run", "--describe-cli"],
    capture_output=True, check=True, text=True, encoding="utf-8",
)
catalog = json.loads(proc.stdout)
assert catalog["schema_version"].split(".")[0] == "1"
run = next(c for c in catalog["commands"] if c["name"] == "v8unpack-agent-run")
required = [p["name"] for p in run["parameters"] if p["required"]]
```

Агент проверяет MAJOR `schema_version`, игнорирует неизвестные поля и не
передаёт в команды пути, которых нет в задаче.

## Совместимость

- Новое необязательное поле, команда или параметр повышают MINOR.
- Удаление или переименование поля, смена типа или смысла — MAJOR,
  отдельной задачей.
- Каталог описывает только публичные команды; внутренний модуль
  `_cli_catalog` публичным API не является.


## Флаги динамического анализа (#217)

Каталог из актуального parser содержит `--dynamic-analysis` и
`--no-dynamic-analysis` как взаимоисключающие boolean-флаги.
Анализ по умолчанию выключен; включение отражается в полном post-run report.
[Контракт, статусы, инварианты и ограничения](dynamic_forms_context.md).
