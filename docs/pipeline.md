# Контракт пайплайна

Документ фиксирует фактический входной контракт библиотечного пайплайна,
ответственность распаковщика и границы пакета. Описаны только существующие
публичные сущности.

## Чего в пакете нет

- Функции `index_cf()` не существует. Единой точки входа, которая сама
  выполняет опись, распаковку, индексацию и проверку дрейфа, пакет не
  предоставляет.
- Функции `rag.rebuild()` нет, и конвейер пакета RAG-индекс не строит.
  Векторный индекс `FormRagIndex` ([form_rag](form_rag.md)) и
  `FormDispatcher` ([form_router](form_router.md)) вызывающая сторона
  использует отдельно, передавая собственный эмбеддер.
- Production-адаптера одиночного `Form.bin` пакет не содержит: реализацию
  распаковщика инъектирует вызывающая сторона.

## Два уровня входа

Уровни не смешиваются.

1. **Подготовка дерева.** Контейнер конфигурации (`.cf` и родственные)
   раскладывает в дерево файлов upstream-инструмент `v8unpack`: целый
   контейнер — его штатная точка входа. Поштучный `Form.bin` документированным
   upstream-входом не является.
2. **Библиотечная обработка.** `v8unpack-agent` получает уже подготовленный
   `dump_root` — корень файлового дерева выгрузки, а не путь к контейнеру.
   Автоматической распаковки контейнера пакет не выполняет.

## Фактические сигнатуры

```python
discover_form_sources(dump_root: Path) -> list[FormBinSource]

unpack_all_forms(
    dump_root: Path,
    unpacked_root: Path,
    unpacker: FormUnpacker,
    *,
    form_ids: Iterable[str] | None = None,
    form_names: Iterable[str] | None = None,
) -> list[FormArtifact]

unpack_erf(
    erf_path: Path,
    unpacked_root: Path,
    unpacker: ErfUnpacker,
) -> FormArtifact

update_forms_index(
    dump_root: Path,
    unpacked_root: Path,
    artifacts: Iterable[FormArtifact],
    *,
    index: FormsIndex | None = None,
) -> FormsIndex
```

Отбор по `form_ids` каноничен. Параметр `form_names` оставлен для
совместимости и не является надёжной идентичностью: одноимённые формы разных
владельцев различаются только по `form_id`. При неоднозначном имени отбор
поднимает `AmbiguousFormNameError`.

`update_forms_index()` берёт источник из самого артефакта, поэтому повторное
обнаружение форм не выполняется и потеря записи по имени невозможна (#226).
Ключ записи — `form_id`. В индекс пишутся только относительные POSIX-пути,
поэтому файл остаётся обезличенным и одинаковым на POSIX и NT.

## Канонический вызов

Цепочка всегда одна: обнаружение источников, распаковка по `FormBinSource`,
обновление индекса по артефактам.

```python
from pathlib import Path

from v8unpack_agent import unpack_all_forms, update_forms_index
from v8unpack_agent.form_artifact import FormArtifact
from v8unpack_agent.form_identity import FormBinSource, discover_form_sources
from v8unpack_agent.form_router import form_paths

dump_root = Path("unpacked_cf")
unpacked_root = Path("text_layer")


def unpack_one(source: FormBinSource, root: Path) -> FormArtifact:
    """Минимальный распаковщик под канонический контракт."""
    # Перед проверкой вызовите здесь реальное извлечение из source.bin_path.
    # Без него этот шаблон вернёт частичный результат.
    paths = form_paths(root, source.form_id)
    if paths["object_module"].exists():
        return FormArtifact.for_source(root, source)
    return FormArtifact.for_source(
        root,
        source,
        extraction_ok=False,
        extraction_warnings=["модуль формы не извлечён"],
    )


sources = discover_form_sources(dump_root)
artifacts = unpack_all_forms(dump_root, unpacked_root, unpack_one)
index = update_forms_index(dump_root, unpacked_root, artifacts)
index.save(Path("forms_index.json"))
```

Вызывать `discover_form_sources()` вручную нужно только тогда, когда требуется
собственный отбор или диагностика источников: `unpack_all_forms()` выполняет
обнаружение самостоятельно.

## Контракт FormUnpacker

```python
FormUnpacker = Callable[[FormBinSource, Path], FormArtifact]
```

Это callable-псевдоним типа, а не класс и не `Protocol`.

- Первый аргумент — канонический источник формы: `form_id`, имя формы, путь к
  `Form.bin` и метаданные владельца.
- Второй аргумент — корень текстового слоя (`unpacked_root`).
- Каталог результата определяется безопасным `form_id`, а не именем формы;
  разрешение пути защищено от выхода за корень.
- Результат — `FormArtifact` с той же идентичностью и источником.
- Реализация обязана явно сообщить неполноту через `extraction_ok=False` и
  непустой `extraction_warnings`; скрывать частичный результат запрещено.
- Конкретной реализацией владеет вызывающая сторона.

## Legacy-контракт

```python
LegacyFormUnpacker = Callable[[Path, Path, str], FormArtifact]
```

Подключается только через `adapt_legacy_unpacker()`. Адаптер выдаёт
`DeprecationWarning`. Новые интеграции пишутся сразу под `FormBinSource`.
Legacy-функция `discover_form_bins()` возвращает карту `dict[str, Path]` по
имени формы и остаётся совместимым shim, а не каноническим API обнаружения:
неоднозначные имена не должны использоваться как идентичность. Срок удаления
legacy-слоя не объявлен.

Подключение существующего legacy-распаковщика:

```python
from v8unpack_agent.form_identity import adapt_legacy_unpacker


def legacy_unpack(bin_path: Path, root: Path, form_name: str) -> FormArtifact:
    ...


artifacts = unpack_all_forms(
    dump_root,
    unpacked_root,
    adapt_legacy_unpacker(legacy_unpack),
)
```

Передавать трёхаргументную функцию напрямую в `unpack_all_forms()` нельзя:
пайплайн вызывает распаковщик как `unpacker(source, unpacked_root)`.

## Версии схем

В пакете три независимые версии схем. Они не связаны между собой и не должны
сравниваться друг с другом.

| Артефакт | Версия | Каноническое описание |
|---|---:|---|
| карта актуальности `FormsIndex` | 2 | этот документ |
| индекс сканирования `FormScanIndex` | 2 | [`scan_forms`](scan_forms.md) |
| post-run report | 1 | [`run_report`](run_report.md) |

Индекс сканирования дополнительно принимает legacy-версию `1` при чтении;
запись всегда ведётся в текущей версии.

## Полный и частичный результат

`FormArtifact` — frozen dataclass со следующими полями:

| Поле | Смысл |
|---|---|
| `name` | имя формы, как в выгрузке |
| `paths` | пути текстов формы: `object_module`, `ext_module`, `metadata` |
| `extraction_ok` | `True` — распаковка полная, `False` — частичная |
| `extraction_warnings` | диагностика неполноты, при `extraction_ok=False` непуста |
| `skd_extracted` | только для `.erf`: запросы СКД извлечены |
| `elem_index_ok` | структура формы извлечена из `elem.json`, best-effort |
| `form_id` | канонический идентификатор формы (#226) |
| `source` | исходный `FormBinSource` или `None` |

Правила чтения результата:

- `extraction_ok=False` — не отказ пайплайна, а сигнал «видна только часть,
  не делай выводов о полноте»;
- инвариант конструктора запрещает `extraction_ok=False` без предупреждений,
  поэтому тихая частичная распаковка невозможна;
- `elem_index_ok` и `skd_extracted` — best-effort и на `extraction_ok` не
  влияют: агент может видеть BSL-модуль без структуры формы или без СКД;
- полей вида `status` или `reason` в артефакте нет;
- канонический пайплайн всегда заполняет `form_id` и `source`, хотя сам
  dataclass допускает пустые значения для совместимости.

### Диагностика внешнего отчёта (#944)

`unpack_erf()` сохраняет значение `extraction_ok` распаковщика. В
`extraction_warnings` сначала идут его сообщения в исходном порядке,
затем сообщения экстрактора с префиксом `[skd=<status>]`. Обе группы
проходят [санитизацию](diagnostic_sanitizer.md). Если запрос не извлечён
и пояснений нет, остаётся одна отметка статуса.

Например, `[skd=schema_without_query]` обозначает штатную схему без
текстового запроса. При `[skd=error]` пояснение различает отсутствие
`Template.bin` и ошибку разбора. Все [статусы СКД](skd_extractor.md)
относятся к текущему вызову, как и флаг `skd_extracted`.

## Примеры и тестовые распаковщики

Распаковщик из `examples/basic_usage.py` и распаковщики в тестах —
заглушки. Они не читают бинарный формат и не являются production-адаптерами;
копировать их в интеграцию нельзя. Работающий пример доказывает контракт
orchestration, но не декодирование `Form.bin`.

## Граница пакета

Пакет заканчивается на `FormArtifact` и `FormsIndex`. Результаты могут быть
переданы внешнему индексатору или RAG-системе, но сама индексация находится
вне scope `v8unpack-agent`, и заглушки `rag` в пакете нет.

## Практический разбор полноты

Пять уровней проверки конвейера, результаты до и после roadmap #157 и
границы обработки `Form.bin` разобраны в статье
[«Конвейер форм 1С отчитался зелёным. Верим?»](https://infostart.ru/1c/articles/2794715/).
