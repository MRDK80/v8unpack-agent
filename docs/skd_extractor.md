# Внешние отчёты (.erf) и СКД (skd_extractor)

## Распаковка внешнего отчёта

Для файла `.erf` вызовите [`unpack_erf(erf_path, unpacked_root, unpacker)`](../v8unpack_agent/pipeline.py).
Третий аргумент обязателен. Это функция типа `ErfUnpacker`, которая
принимает два пути (`Path`), создаёт текстовый слой и возвращает
`FormArtifact`. Затем `unpack_erf` сам извлекает запросы СКД.

Пример можно выполнить целиком без 1С. Заглушка принимает только
синтетические файлы, в которых вместо бинарного контейнера лежит XML.
Для настоящего отчёта передайте свой адаптер распаковщика.

```python
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from v8unpack_agent import FormArtifact, unpack_erf
from v8unpack_agent.pipeline import ErfUnpacker


def unpack_demo(source: Path, root: Path) -> FormArtifact:
    template = root / "Template" / "Schema" / "Template.bin"
    template.parent.mkdir(parents=True)
    template.write_bytes(source.read_bytes())
    module = root / "ExternalDataProcessor.obj.bsl"
    module.write_text("// Demo", encoding="utf-8")
    return FormArtifact(source.stem, {"object_module": module}, extraction_ok=True)


unpacker: ErfUnpacker = unpack_demo
with TemporaryDirectory() as work:
    folder = Path(work)
    source = folder / "demo.erf"
    source.write_text(
        "<Schema><dataSet><name>A</name><query>SELECT 1</query></dataSet></Schema>",
        encoding="utf-8-sig",
    )
    root = folder / "demo"
    artifact = unpack_erf(source, root, unpacker)
    assert artifact.extraction_ok and artifact.skd_extracted
    rows = json.loads((root / "skd_queries.json").read_text(encoding="utf-8"))
    assert rows == [{"name": "A", "query": "SELECT 1"}]
    print(artifact.name, rows[0]["query"])

    other = folder / "object.erf"
    other.write_text("<Schema><dataSet/></Schema>", encoding="utf-8-sig")
    no_query = unpack_erf(other, folder / "object", unpacker)
    assert no_query.extraction_ok and not no_query.skd_extracted
    assert not (folder / "object" / "skd_queries.json").exists()
    print(no_query.extraction_warnings[0])
```

Во втором отчёте набор данных не содержит запроса.
`[skd=schema_without_query]` в `extraction_warnings` объясняет, почему
`skd_extracted=False` при успешной распаковке. При `[skd=error]`
проверьте причину сбоя. Если у самого адаптера были предупреждения,
они идут первыми. Подробнее в [диагностике внешнего отчёта](pipeline.md#диагностика-внешнего-отчёта-944).

## Чтение готового каталога

Когда текстовый слой уже есть, вместо `unpack_erf` вызовите
`extract_skd_queries(unpacked_root, write_json=False)` из
[`v8unpack_agent.skd_extractor`](../v8unpack_agent/skd_extractor.py).
Запросы доступны в `result.datasets`, где `result` — возвращённый
`SkdResult`. Состояние чтения отражают `result.status` и `result.warnings`.

## Пакетный режим

Если под корнем несколько отчётов — `extract_skd_queries()` берёт только
первый `Template.bin` в порядке сортировки путей. Для обхода всех используй пакетный вариант:

```python
from pathlib import Path
from v8unpack_agent import extract_all_skd_queries, SkdBatchResult

batch: SkdBatchResult = extract_all_skd_queries(Path("text_layer/Report"))

print(batch.skd_extracted)       # True если хотя бы один отчёт извлёкся
for result in batch.results:
    if result.skd_extracted:
        print(result.datasets[0]["name"], "|", result.datasets[0]["query"][:60])
print(batch.warnings)            # предупреждения по неудачным отчётам
```

Ошибка одного отчёта не прерывает обработку остальных. Каждый
`Template.bin` разбирается отдельно, в том числе когда у объекта несколько
макетов; `skd_queries.json` пишется один на корень объекта и объединяет
запросы всех его макетов.

## Запись `skd_queries.json` (issue #335)

По умолчанию `extract_skd_queries()` и `extract_all_skd_queries()` пишут
`skd_queries.json` в [каталоге своего режима](#конвенция-путей-внешние-отчёты). С `write_json=False` файлы не создаются и
не изменяются, результат доступен только в возвращаемом объекте. Шаг 10
`examples/full_pipeline_walkthrough.py` вызывает пакетный режим с
`write_json=False` и не изменяет выгрузку.

### Повторная обработка

В одиночном режиме файл принадлежит переданному каталогу, в пакетном —
каталогу соответствующего объекта. При наличии запросов новая версия
подготавливается рядом с результатом и публикуется через `os.replace`.
Если часть макетов не прочитана, в файл входят только успешно извлечённые
запросы текущего запуска. Проверяйте статусы всех макетов.

Если запросов больше нет, экстрактор удаляет свою старую публикацию.
После удаления последнего макета пакетный режим ищет оставшийся файл
в корне, в `Report/<имя>` и у объектов с каталогом `Template/`. Нестандартный
объект, потерявший и макеты, и каталог `Template/`, может остаться неопознанным.
Зарезервируйте имя `skd_queries.json` для экстрактора. Признак его результата —
обычный UTF-8 файл с непустым массивом пар строк `name`, `query` в формате
генератора (отступ два пробела, LF или CRLF). Файл с точно таким же содержимым
отличить невозможно. Символические ссылки и файлы другого формата сохраняются.
Не запускайте несколько процессов записи на одном дереве одновременно.

При отказе замены или удаления проверяйте `error` и предупреждения текущего
запуска. Файл на диске может относиться к предыдущему запуску. Если удаление
не удалось и никаких макетов уже нет, в пакете возвращается ошибка с
`template_path=None`. Для чтения без записи и очистки используйте
`write_json=False`. В runner пропустить всю стадию можно через `--skip-skd`.

## Статусы результата (issue #287)

В результате экстрактора `skd_extracted=True` соответствует статусу
`query_extracted`. При `write_json=False` достаточно извлечь текст,
при включённой записи нужна и успешная публикация.

При отказе записи оба режима возвращают для каждого затронутого макета
`status="error"`, `skd_extracted=False` и предупреждение о сбое.
В `datasets` остаются извлечённые запросы. У соседних макетов без запросов
сохраняются результаты разбора. Если не удалось удалить старую публикацию
при отсутствии запросов, ошибка добавляется к прежней диагностике всех
макетов этого объекта. Эти переходы проверены на
[одиночных и смешанных входах](../tests/test_skd_result_issue963.py).

| `status` | Значение | Сбой? |
|---|---|---|
| `query_extracted` | текст запроса извлечён | нет |
| `schema_without_query` | валидная СКД, наборы без текста запроса (из объекта, объединение) | нет |
| `schema_without_datasets` | СКД без наборов данных | нет |
| `not_schema` | макет другого вида (не СКД) | нет |
| `error` | ошибка чтения, разбора, публикации или нераспознанный случай, в том числе тег запроса без распознанного текста | да |

`SkdResult.template_path` — путь к разобранному `Template.bin`. Шаг 10
`examples/full_pipeline_walkthrough.py` считает `degraded` только при
`error`.

## Конвенция путей (внешние отчёты)

Для одного отчёта передайте его корень в `extract_skd_queries`.
Если передать весь каталог `export`, экстрактор возьмёт только первый
макет по порядку путей (здесь A) и запишет результат прямо в `export`.

```text
export/
  Report/One/Template/A/Template.bin
  Report/One/Template/B/Template.bin
  Report/Two/Template/C/Template.bin
  skd_queries.json
```

На таком же входе `extract_all_skd_queries("export")` группирует макеты
по объектам. В файле One сначала идут запросы A, затем B. Каждый элемент
массива содержит только `name` и `query`. Путь к макету доступен в
`template_path` отдельного результата из `batch.results`.

```text
export/
  Report/One/
    Template/A/Template.bin
    Template/B/Template.bin
    skd_queries.json
  Report/Two/
    Template/C/Template.bin
    skd_queries.json
```

В относительном пути вида `Report/<имя>/…/Template.bin` владельцем
служит каталог объекта под первым `Report`. Для остальных путей
берётся третий родитель файла в пределах входного дерева, а если
путь короче, то непосредственно каталог файла.

Команда `v8unpack-agent-run export --report-path post-run.json`
применяет пакетный режим. Сам отчёт runner записывает отдельно.

```text
post-run.json
export/
  Report/One/skd_queries.json
  Report/Two/skd_queries.json
```

С `--skip-skd` runner пропускает извлечение и сохраняет прежние файлы СКД.
Оба вызова Python с `write_json=False` читают макеты без создания, замены
или удаления файлов.

## Формат Template.bin

Для одночастного XML в UTF-8 нужен BOM или декларация `<?xml`. Сохраняется
чтение старых макетов с коротким заголовком или нулевой таблицей длин.
В проверенных многосекционных макетах за двумя 32-битными числами
`0, n` следуют `n + 1` длин в байтах (64 бита, little-endian, включая BOM).
Это схема и `n` секций настроек. Последняя секция не имеет поля длины.
Экстрактор проверяет границы и BOM секций, читает XML только первой.
Повреждённые границы дают `error` для данного макета.

Поддерживаются корни `SchemaFile`, `DataCompositionSchema` и `Schema`
без пространства имён или с пространством имён схемы СКД 1С.
Учитываются `dataSet`, в том числе внутри `dataSets` и `nestedSchema/schema`,
а также `item` в `DataSetUnion`. Порядок соответствует обходу схемы в глубину.
Одинаковые тексты сохраняются у каждого набора. Прямой дочерний `query`
требует одного непустого имени в дочернем `name` или атрибуте `Name` / `Имя`.
Отсутствующее или неоднозначное имя, несколько запросов одного набора,
пустой либо пробельный запрос дают `error` с предупреждением для всего макета.
Набор без узла запроса, например объектный, допустим.

Сохраняется текст после однократного разбора XML, включая CDATA, кавычки,
пробелы и переносы строк по правилам XML. Ограничений по языку и минимальной
длине непустого запроса нет. Синтаксис языка запросов не проверяется.

### Сверка на двух выгрузках (#910)

Синтетическую проверку можно повторить командой
`python -m pytest -q tests/test_skd_matrix_issue910.py`. Для независимой
сверки по каждому макету секции разделили по BOM, проверили длины и прочли
первую секцию через `xml.dom.minidom`. Для каждого элемента запроса взяли
имя из его непосредственного родителя. Полученный список пар сравнили
в порядке документа с результатом `extract_all_skd_queries(..., write_json=False)`.
Отдельно проверили статусы и неизменность SHA-256 исходных макетов.

| Выгрузка | Макетов | С запросами | Пар до (#901, 0a255cb) | Пар после / эталон | Макетов с отличиями по числу пар до / после |
|---|---:|---:|---:|---:|---:|
| 1 | 22 | 19 | 28 | 26 / 26 | 1 / 0 |
| 2 | 32 | 23 | 63 | 39 / 39 | 10 / 0 |

Ранее поиск по всему тексту терял привязку к набору, менял текст и давал
условные имена. Точно совпавших пар было 0 из 65, стало 65 из 65.
В эталоне учтены 10 запросов вложенных схем и два элемента объединения.
Последние позволили сопоставить ещё один макет по сравнению с первичной
оценкой в #901. Из остальных макетов семь содержат наборы без запросов,
два не содержат наборов и три относятся к другим типам. Ошибок,
непроверенных макетов и расхождений статусов нет. Итоги относятся только
к этим выгрузкам.

## Замена запроса в макете внешнего отчёта

Извлеките ERF через `v8unpack.extract`. Выберите `Template.bin` с нужной
схемой компоновки. В `--dataset` передайте точное значение `<name>` из
XML выбранного набора, а в `--query-file` — полный новый текст запроса
в UTF-8.

```bash
v8unpack-agent replace-skd-query Template.bin edited.bin \
  --dataset "НаборДанных1" --query-file query.txt
```

Команда пишет новый файл. Перенесите его под именем `Template.bin` на место
соответствующего макета в копии дерева ERF и вызовите `v8unpack.build`.
Поддерживается проверенный трёхсекционный бинарный макет с одной секцией
настроек и запросом в текстовом узле XML. Меняются только текст запроса и
поле длины схемы. Состав полей, прочие запросы и настройки сохраняются.
Подберите запрос, совместимый с ожидаемыми полями отчёта. Проверка
выполнения запроса происходит в 1С.
