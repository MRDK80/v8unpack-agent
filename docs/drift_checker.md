# Контроль дрейфа (drift_checker)

`check_drift()` сравнивает текущее состояние выгрузки на диске с ранее
сохранённым `forms_scan_index.json` и возвращает `DriftReport` — отчёт о
расхождениях.

`DriftReport.save_to(path)` и `check_drift(save_to=path)` заменяют отчёт
через временный файл. [Правила записи и ограничения](derived_files.md).

## Использование

### Config-layout (конфигурация 1С)

```python
from pathlib import Path
from v8unpack_agent import check_drift

report = check_drift(
    cf_export_root=Path("/path/to/cf_export"),
    index_path=Path("forms_scan_index.json"),
    save_to=Path("drift_report.json"),   # опционально
)

if report.has_drift:
    print("Добавлены:",          report.added)
    print("Удалены:  ",          report.removed)
    print("Изменены (код): ",    report.modified)
    print("Изменены (разм.):",   report.structure_modified)
    print("Разметка не проверена:", report.structure_unavailable)
    print("Stale BSL:",          report.stale_extractions)
else:
    print("Дрейфа нет, индекс актуален")
```

### External-layout (внешние обработки и отчёты, issue #73)

```python
from pathlib import Path
from v8unpack_agent.scan_forms import scan_forms
from v8unpack_agent.drift_checker import check_drift

external_root = Path("/path/to/external_unpacked")
baseline = Path("/path/to/external_baseline.json")

# Шаг 1 — создать baseline
idx = scan_forms(external_root, mode="external", include_elem_only=False)
idx.save(baseline)

# Шаг 2 — проверять дрейф, передав тот же mode
report = check_drift(external_root, baseline, mode="external")

if report.has_drift:
    print("modified:", report.modified)
    print("added:   ", report.added)
    print("removed: ", report.removed)
```

> **Важно**: `mode` в `check_drift()` должен совпадать с `mode`, использованным
> при создании baseline через `scan_forms()`. Смешивать нельзя.

## DriftReport

| Поле | Тип | Значение |
|---|---|---|
| `added` | list[str] | Ключи новых модулей, включая первый модуль ранее известной формы |
| `removed` | list[str] | Ключи исчезнувших модулей, включая формы с оставшейся разметкой. Elem-only формы не включаются — у них нет BSL по дизайну (issue #58) |
| `modified` | list[str] | Ключи форм с изменившимся содержимым BSL-файла (код формы). При наличии `bsl_sha256` в baseline — hash-based; при отсутствии (старый индекс) — legacy fallback через `bsl_mtime` с допуском 1 сек. (issue #38). Elem-only формы не включаются |
| `structure_modified` | list[str] | Ключи форм с изменившимся деревом элементов (issue #40, #58). Включает **как обычные, так и elem-only формы** при изменении структуры, появлении или удалении разметки. Независимый сигнал от `modified` |
| `stale_extractions` | list[str] | Формы из индекса, чей `bsl_path` не существует на диске. **Elem-only формы исключены** — отсутствие BSL у них не признак stale (issue #58) |
| `structure_unavailable` | dict[str, str] | Ключ формы и причина, по которой не удалось проверить ранее известную разметку |
| `has_drift` | bool | `True` при изменениях или неполной проверке разметки |
| `checked_at` | str | ISO 8601 метка времени проверки |

**Ключ формы** имеет вид `"ObjectType/ObjectName/ContainerName/FormName"`.
Для CommonForm: `"CommonForm//CommonForm/ФормаИмя"`.
Для внешних объектов: `"ExternalDataProcessor/ext__Акт.epf/Form/Форма"`.

## Параметры check_drift()

| Параметр | Тип | По умолчанию | Описание |
|---|---|---|---|
| `cf_export_root` | Path | — | Корень выгрузки |
| `index_path` | Path | — | Путь к `forms_scan_index.json` |
| `save_to` | Path \| None | `None` | Сохранить `DriftReport` в JSON |
| `mode` | `"config"` \| `"external"` | `"config"` | Режим обхода диска (issue #73). Должен совпадать с режимом создания baseline |

## Исключения

### NotADirectoryError (issue #91)

`check_drift()` бросает `NotADirectoryError`, если `cf_export_root` не является
существующей директорией — передан несуществующий путь или файл вместо директории:

```python
from pathlib import Path
from v8unpack_agent.drift_checker import check_drift

baseline = Path("forms_index.json")

# ❌ Опечатка: передан файл вместо директории — до фикса #91 давал ложный дрейф
try:
    r = check_drift(baseline, index_path=baseline)
except NotADirectoryError as e:
    print(e)  # cf_export_root must be an existing directory: forms_index.json

# ✅ Правильно
r = check_drift(Path("/path/to/cf_export"), index_path=baseline)
```

### Предупреждение о нулевом скане

Если `cf_export_root` — существующая директория, но скан вернул ноль форм
(пустая директория или неожиданный layout), `check_drift()` выдаёт
`logger.WARNING` через стандартный Python `logging`. Исключение не бросается —
возвращается обычный `DriftReport`.

## Алгоритм детекции

### modified (код формы, issue #38)

- Если baseline-запись содержит `bsl_sha256`: пересчитывается SHA-256 текущего
  `bsl_path`, сравнивается с сохранённым. Изменение только `mtime` при
  неизменном содержимом **не** помечает форму как `modified`.
- Если `bsl_sha256 = null` (старый индекс): legacy fallback — сравнение
  `bsl_mtime` с допуском 1 сек.
- Elem-only формы (без `.obj.bsl`) **не участвуют** в `modified` / `removed` /
  `stale_extractions` — только в `structure_modified`.

### structure_modified (разметка формы, issue #40, #58)

- Если baseline-запись содержит `elem_sha256`: пересчитывается хэш
  нормализованного `form_elements_index` (только структурно значимые поля;
  косметика — координаты, цвета, шрифты, GUID — исключена), сравнивается
  с сохранённым.
- Сохранённый путь или хеш подтверждает исходное наличие разметки.
  Исчезновение файла попадает в `structure_modified`, даже при удалении всей формы.
  Для формы с кодом и явным `elem_json_path: null` без хеша фиксируется
  первое появление файла. При отсутствии обоих полей в старом индексе
  состояние неизвестно, сравнение разметки пропускается.
- Для форм без кода действуют те же правила сравнения разметки.

### Недоступная разметка (#925)

При потере возможности сравнить ранее вычисленный хеш проверка продолжается.
Вместо подтверждённого изменения в `structure_modified` отчёт указывает
причину в `structure_unavailable`. Возможны `read_error` (ошибка чтения),
`invalid_json` (повреждённый JSON), `empty_structure` (пустое дерево),
`unsupported_format` (разбор не дал элементов) и `not_scanned` (файл
остался на диске, но скан не дал результата). В таких случаях `has_drift`
равен `True`, даже если остальные формы совпадают. При загрузке старого
отчёта словарь по умолчанию пуст. Схема сохранённого индекса не меняется.

### elem-only формы (issue #57, #58)

Наличие модуля на момент сканирования определяют по сохранённому
`bsl_sha256` (включая хеш пустого файла) или ненулевому `bsl_mtime`.
Сам путь `bsl_path` встречается и у форм без кода. Если обоих признаков нет,
запись с `elem_json_path` считаем формой без кода. Для старых записей без
сведений о разметке сохраняется прежнее сравнение по BSL. Это правило
для неоднозначных данных не зависит от того, существует ли файл сегодня.

- **Не порождают** `removed` / `stale_extractions` — отсутствие BSL штатно.
- **Участвуют** в `structure_modified` при наличии `elem_sha256` в baseline.
- На живых данных (конфигурация УТ 10.3): 49 elem-only форм из 2 216 всего.

## Типичные сценарии

| Действие | `modified` | `structure_modified` |
|---|---|---|
| Правка кода формы (BSL), разметка не тронута | ✓ | — |
| Добавление/удаление элемента на форме, BSL не тронут | — | ✓ |
| Одновременная правка кода и разметки | ✓ | ✓ |
| Косметика формы (координаты, цвета) без смысловых изменений | — | — |
| Повторная полная распаковка неизменённого `.cf` | — | — |
| Elem-only форма, разметка изменилась | — | ✓ |
| Elem-only форма, разметка не тронута | — | — |

[Таблица читателей индекса](scan_forms.md#чтение-сохранённого-индекса-965)
описывает различия между полной карточкой и минимальным baseline,
версии и правила разрешения путей.

## Поведение при отсутствии индекса

При первом запуске без файла индекса `added` содержит все формы с BSL.
Если их нет, `has_drift=False`. Для существующего индекса ошибка чтения
передаётся вызывающему коду как `OSError`, повреждённый JSON вызывает
`json.JSONDecodeError`, неподдерживаемая версия или неверная структура
данных вызывают `ValueError`. Отчёт в этих случаях не создаётся.
Для `save_to` нужен отдельный файл, совпадение с индексом вызывает `ValueError`.

## Сохранение и загрузка отчёта

```python
from v8unpack_agent import DriftReport

report = DriftReport.load_from(Path("drift_report.json"))
print(report.checked_at, report.has_drift)
```

## Один вызов scan_forms (#928)

`_disk_snapshot` получает один `FormScanIndex` в выбранном режиме и
строит по нему два словаря. В первый попадают только модули, во второй
входит и разметка форм без кода. Для индекса без сведений о разметке
и при первом запуске используется `include_elem_only=False`.
Сам поиск форм без модуля внутри `scan_forms` остаётся отдельной стадией.
Повторно разбирать код и разметку для второго словаря не требуется.

## Ленивый корневой экспорт (issue #131)

`import v8unpack_agent` не загружает `drift_checker`: символы `check_drift` и
`DriftReport` отдаются ленивой группой `__getattr__` и подтягивают модуль при
первом обращении. Оба способа импорта работают и дают один и тот же объект:

```python
from v8unpack_agent import check_drift, DriftReport          # ленивый путь
from v8unpack_agent.drift_checker import check_drift          # прямой путь
```

Составной ключ формы собирается публичной функцией `form_key` (issue #134):

```python
from v8unpack_agent.drift_checker import form_key

key = form_key("Catalog", "Товары", "Forms", "ФормаЭлемента")
# 'Catalog/Товары/Forms/ФормаЭлемента'
```

Приватное имя `_form_key` сохранено как тонкий алиас той же функции
(`_form_key is form_key`), поэтому существующий код продолжает работать без
правок. Формат составного ключа и разделитель `/` не менялись.

`FormRouter.reindex` использует публичное имя и импортирует его внутри метода,
чтобы корневой импорт пакета не тянул `logging`, `hashlib` и `datetime`.
В корневой `__all__` функция намеренно не выносится: единственный внешний
потребитель импортирует её из подмодуля напрямую, а eager-экспорт нарушил бы
гарантию ленивости из #131.

## Разрешение путей baseline (issue #239)

Начиная со схемы 2 индекс хранит относительные пути, поэтому `check_drift()`
разрешает их относительно `cf_export_root`. Это касается следующих проверок:

- legacy-fallback по `bsl_mtime`, когда в записи нет `bsl_sha256`;
- проверки наличия ранее сохранённого пути к BSL для `stale_extractions`;
- подтверждения исчезновения файла разметки.

Следствия:

- одинаковое дерево под разными корнями не даёт ложный drift;
- реальное изменение файла по-прежнему обнаруживается;
- baseline legacy-схемы с абсолютными путями читается без изменений.

`FormRouter` принимает необязательный `scan_root`. Он нужен, когда в
`reindex()` передаются записи свежего `scan_forms()` с абсолютными путями:
без корня портируемый индекс записать нельзя.

## Матрица переходов (#927)

В `tests/test_drift_matrix_issue927.py` одни и те же 17 переходов проверяются
для формы каталога, общей формы, обработки EPF и отчёта ERF. Сравниваются
все поля отчёта, кроме значения времени запуска. Для общей формы без
модуля сканер может оставить тип объекта пустым. При сравнении такой
записи применяется ключ `CommonForm//CommonForm/Имя`, как у формы с кодом.
Функция `form_key` и формат сохранённых записей остаются прежними.
