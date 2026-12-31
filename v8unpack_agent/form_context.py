"""Компактный LLM-готовый контекст формы (issue #77).

``FormEntry`` из :mod:`v8unpack_agent.scan_forms` — карточка указателей: она
знает, где лежат части формы, но не содержит их содержимого.
:class:`FormContext` материализует содержимое: прочитанный BSL-текст,
построенный :class:`~v8unpack_agent.form_summary.FormSummary`, компактные
метаданные, пригодные для вставки в промпт, а также (issue #NEW) реквизиты
и табличные части объекта метаданных за формой, разрешённые через
``object_decoder`` и ``catalog_resolver``.

Почему нужен ``unpacked_root``
---------------------------------

Семантика путей ``FormEntry`` смешанная (issue #57): ``form_path``,
``bsl_path`` и ``json_path`` абсолютные, а ``elem_json_path`` —
relative-to-root и может быть ``None`` (старые индексы). ``unpacked_root``
резолвит относительные пути, служит базой для обезличенных путей в
``metadata`` и вырезается из текстов предупреждений парсера.

Границы контракта
------------------

* второго пути разбора не вводится: структуру даёт единственный
  ``parse_elem_json``, выжимку — ``build_form_summary_from_elem_index``
  (та же композиция, что внутри ``build_form_summary``);
* отсутствие BSL — штатный ``None``, пустой файл — пустая строка;
* отсутствие ``*.elem.json`` обрабатывает сам ``FormSummary`` — пустые
  бакеты и ``warnings`` парсера;
* привязки здесь не создаются и не догадываются: отсутствующий файл
  никогда не превращается в выдуманные данные;
* то же правило действует и для объекта (issue #NEW): если
  ``object_json_path`` не находит файл объекта, ``object_attributes``
  остаётся ``None`` — это фиксируется предупреждением, а не подменяется
  пустой структурой, похожей на успех;
* ``to_llm_prompt_fragment`` при положительном ``max_chars`` возвращает
  не больше заданного числа символов: символьный режим обрезает префикс
  всего фрагмента, сохраняя целостность строк отрицательного знания #141.
  При переданных ``max_tokens`` и ``count_tokens`` итог обрезается по
  границе целых строк; целостность секций при этом не гарантируется.
  Исключить секцию целиком можно через ``sections`` (#146).

Обезличенность предупреждений
--------------------------------

``parse_elem_json`` формирует часть своих предупреждений с абсолютным путём
каталога формы. Для диагностики локального запуска это полезно, но
``FormContext`` предназначен для промпта и отчётов, поэтому база
``unpacked_root`` из текстов вырезается: остаётся относительный путь.
Содержательная часть предупреждения не меняется и не теряется. То же
правило применяется к предупреждениям ``object_decoder``.

Явное отрицательное знание о ``data_path`` (issue #141)
------------------------------------------------------

Недоказанная привязка не угадывается и не остаётся молчаливым пропуском.
Каноническая структура ``FormContext.unresolved_data_paths`` хранит
``data_path: None`` вместе со стабильными ``status`` и ``reason``; LLM-проекция
выводит строковый маркер в той же строке, что и статус, и обрезка
``max_chars`` не может разделить маркер и статус. Доказанные ``data_path``
по-прежнему живут только в ``summary.relations`` и не меняются. Статус
``not_found`` зарезервирован за доказанным отсутствием целевой сущности;
отсутствие результата разбора таким доказательством не является.

Граница санитизации (issue #142)
--------------------------------

Диагностические части LLM-проекции — заголовок, JSON выжимки с
``warnings`` и строки отрицательного знания — проходят через
:func:`~v8unpack_agent._safe_paths.sanitize_diagnostic` до сборки и
обрезки фрагмента, поэтому лимит ``max_chars`` и атомарность строк #141
сохраняются. ``metadata['warnings']`` проходит ту же границу. Текст BSL и
реквизиты объекта — данные выгрузки, а не диагностика: они не меняются.
``FormContext.unresolved_data_paths`` остаётся канонической структурой без
изменений.

RAG-индексация (#78) и диспетчеризация (#79) в этот модуль не входят.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, Protocol

from v8unpack_agent._form_element_types import DATA_ELEMENT_TYPES
from v8unpack_agent._safe_paths import sanitize_diagnostic
from v8unpack_agent.catalog_resolver import object_json_path, resolve_data_path
from v8unpack_agent.elem_parser import ElemIndexResult, _find_elem_json, parse_elem_json
from v8unpack_agent.form_summary import (
    FormSummary,
    build_form_summary_from_elem_index,
    to_normalized_json,
)
from v8unpack_agent.object_decoder import decode_object_attributes
from v8unpack_agent.reference_resolution import (
    REF_PREFIX,
    UUID_RE,
    is_reference_type,
    iter_named_types,
)
from v8unpack_agent.untrusted_diagnostics import (
    FILE_BOM_BYTES,
    detect_untrusted_chars,
    diag_line,
)
from v8unpack_agent.untrusted_transport import encode_block

if TYPE_CHECKING:
    from v8unpack_agent.common_form_creation import (
        CommonFormCreationAnalysis,
        CommonFormIndex,
    )
    from v8unpack_agent.dynamic_forms_context import DynamicFormAnalysis


__all__ = [
    "FormContext",
    "build_form_context",
    "to_llm_prompt_fragment",
]

#: Маркеры секций фрагмента. Формат стабилен и тестируем.
SUMMARY_MARKER = "## SUMMARY"
OBJECT_ATTRIBUTES_MARKER = "## OBJECT_ATTRIBUTES"
BSL_MARKER = "## BSL"
DYNAMIC_FORM_OPERATIONS_MARKER = "## DYNAMIC_FORM_OPERATIONS"
#: Замена тела модуля, когда BSL отсутствует (elem-only форма).
NO_BSL_PLACEHOLDER = "(модуль формы отсутствует)"
#: Замена секции объекта, когда файл объекта не найден или не декодирован.
NO_OBJECT_PLACEHOLDER = "(реквизиты объекта не найдены)"

#: Имена целых блоков фрагмента для аргумента ``sections`` (issue #146).
#: ``ALL_SECTIONS`` задаёт канонический порядок вывода и полный состав.
SECTION_FORM = "form"
SECTION_SUMMARY = "summary"
SECTION_OBJECT_ATTRIBUTES = "object_attributes"
SECTION_BSL = "bsl"
SECTION_DYNAMIC_FORM_OPERATIONS = "dynamic_form_operations"
ALL_SECTIONS: tuple[str, ...] = (
    SECTION_FORM,
    SECTION_SUMMARY,
    SECTION_OBJECT_ATTRIBUTES,
    SECTION_DYNAMIC_FORM_OPERATIONS,
    SECTION_BSL,
)

#: Резолвер ссылочных типов ``uuid -> имя типа`` (#88); ``None`` означает, что
#: тип неизвестен и значение остаётся ``Ref#<uuid>``. Алиас приватный: в
#: ``object_decoder`` тип задан inline, второй публичный контракт не вводится.
_TypeResolver = Callable[[str], str | None]

#: Статусы недоказанного ``data_path`` (issue #141). Набор конечный.
#: ``unresolved`` — привязка не доказана, причина в ``reason``;
#: ``unknown_layout`` — файл структуры есть, но раскладка не распознана;
#: ``not_found`` — отсутствие целевой сущности доказано. Ни одна текущая
#: диагностическая ветка такого доказательства не даёт, поэтому модуль
#: ``not_found`` не выдаёт: пустой результат разбора — не доказательство.
DATA_PATH_STATUS_UNRESOLVED = "unresolved"
DATA_PATH_STATUS_UNKNOWN_LAYOUT = "unknown_layout"
DATA_PATH_STATUS_NOT_FOUND = "not_found"
DATA_PATH_STATUSES: frozenset[str] = frozenset({
    DATA_PATH_STATUS_UNRESOLVED,
    DATA_PATH_STATUS_UNKNOWN_LAYOUT,
    DATA_PATH_STATUS_NOT_FOUND,
})

#: Стабильные коды причин деградации (issue #141) и их статусы.
DATA_PATH_REASON_FORM_DIR_MISSING = "form_dir_missing"
DATA_PATH_REASON_ELEM_JSON_MISSING = "elem_json_missing"
DATA_PATH_REASON_ELEM_JSON_INVALID = "elem_json_invalid"
DATA_PATH_REASON_LAYOUT_NOT_RECOGNIZED = "layout_not_recognized"
DATA_PATH_REASON_BINDING_NOT_PROVEN = "binding_not_proven"
DATA_PATH_REASONS: dict[str, str] = {
    DATA_PATH_REASON_FORM_DIR_MISSING: DATA_PATH_STATUS_UNRESOLVED,
    DATA_PATH_REASON_ELEM_JSON_MISSING: DATA_PATH_STATUS_UNRESOLVED,
    DATA_PATH_REASON_ELEM_JSON_INVALID: DATA_PATH_STATUS_UNRESOLVED,
    DATA_PATH_REASON_LAYOUT_NOT_RECOGNIZED: DATA_PATH_STATUS_UNKNOWN_LAYOUT,
    DATA_PATH_REASON_BINDING_NOT_PROVEN: DATA_PATH_STATUS_UNRESOLVED,
}

#: Видимые маркеры LLM-проекции. Стабильны и машинно различимы.
DATA_PATH_MARKERS: dict[str, str] = {
    DATA_PATH_STATUS_UNRESOLVED: "<UNRESOLVED: путь не доказан>",
    DATA_PATH_STATUS_UNKNOWN_LAYOUT: "<UNKNOWN_LAYOUT: путь не доказан>",
    DATA_PATH_STATUS_NOT_FOUND: "<NOT_FOUND: отсутствие доказано>",
}
#: Начало строки отрицательного знания в секции ``## SUMMARY``.
DATA_PATH_LINE_PREFIX = "data_path: "

#: issue #289: строка агрегата ссылочных типов формы в ``## SUMMARY`` и
#: признак недоказанного типа у реквизита в ``## OBJECT_ATTRIBUTES``.
REFERENCE_TYPES_LINE_PREFIX = "reference_types: "
TYPE_RESOLVED_KEY = "type_resolved"


class _FormEntryProtocol(Protocol):
    """Структурный контракт записи реестра форм (см. #191).

    Описывает только те поля, которые действительно читает этот модуль.
    Наследование не требуется: ``scan_forms.FormEntry`` и структурно
    совместимые test doubles подходят автоматически. Протокол проверяется
    только статически — runtime-валидации и импорта ``scan_forms`` здесь
    нет, поэтому контракт ленивых импортов (#140) не нарушается.
    """

    @property
    def bsl_path(self) -> Path: ...

    @property
    def bsl_sha256(self) -> str | None: ...

    @property
    def container_name(self) -> str: ...

    @property
    def elem_sha256(self) -> str | None: ...

    @property
    def form_name(self) -> str: ...

    @property
    def form_path(self) -> Path: ...

    @property
    def object_name(self) -> str: ...

    @property
    def object_type(self) -> str: ...

    @property
    def warnings(self) -> list[str]: ...


@dataclass(frozen=True)
class FormContext:
    """Материализованное содержимое одной формы.

    ``bsl_text``
        Содержимое модуля формы, прочитанное как UTF-8. ``None`` — файла
        нет (штатная ситуация для elem-only форм). Пустая строка отличается
        от ``None``: файл есть, но пуст.
    ``summary``
        Семантическая выжимка структуры формы с обезличенными warnings.
    ``metadata``
        Отобранные поля ``FormEntry`` без дублирования всей карточки;
        пути — только относительные posix-строки.
    ``object_attributes``
        Реквизиты и табличные части объекта метаданных за формой
        (issue #NEW), нормализованные ``object_decoder.decode_object_attributes``.
        ``None`` — файл объекта не найден или не декодирован; это отличается
        от пустой структуры и не подменяется на неё. Наличие результата
        проверяется напрямую через ``is not None`` — отдельный ключ в
        ``metadata`` для этого не вводится, чтобы не ломать существующий
        строгий контракт точного набора ключей ``metadata``.
    ``resolved_relations``
        Обогащение ``summary.relations`` (только ``kind == "data"``)
        через ``catalog_resolver.resolve_data_path``: тип и синоним
        реквизита, если он найден в файле объекта. Элементы, для которых
        резолюция не удалась, помечаются ``resolved=False`` и не отбрасываются.
    ``unresolved_data_paths``
        Явное отрицательное знание (issue #141): по записи на каждую
        недоказанную привязку. Ключи ``scope`` (``"form"`` или
        ``"element"``), ``element`` (имя элемента либо ``None``),
        ``data_path`` (всегда ``None``), ``status`` и ``reason``.
        Доказанные привязки сюда не попадают и остаются в
        ``summary.relations`` без изменений.

    Датакласс frozen, как и ``FormSummary``: подмена полей запрещена.
    Глубокой неизменяемости у ``metadata``/``object_attributes`` нет — это
    та же комбинация, что уже принята в ``FormSummary`` со списками.
    """

    form_name: str
    container_name: str
    object_type: str
    object_name: str
    bsl_text: str | None
    summary: FormSummary
    metadata: dict[str, Any]
    object_attributes: dict[str, Any] | None = None
    resolved_relations: list[dict[str, Any]] = field(default_factory=list)
    unresolved_data_paths: list[dict[str, Any]] = field(default_factory=list)
    dynamic_analysis: DynamicFormAnalysis | None = None
    common_form_creation: CommonFormCreationAnalysis | None = None


def _common_creation_form_status(metadata_path: Path | None) -> str | None:
    if metadata_path is None:
        return 'form_kind_unavailable'
    from v8unpack_agent.form_evidence import MAX_BYTES
    try:
        with metadata_path.open('rb') as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) <= MAX_BYTES:
            kind = json.loads(raw).get('Тип формы')
            if kind == '1':
                return None
            if kind == '0':
                return 'ordinary_form'
    except (OSError, ValueError, AttributeError):
        pass
    return 'form_kind_unavailable'


def build_form_context(
    form_entry: _FormEntryProtocol,
    unpacked_root: Path,
    *,
    type_resolver: _TypeResolver | None = None,
    include_dynamic_analysis: bool = False,
    common_form_index: CommonFormIndex | None = None,
    common_form_max_depth: int | None = None,
) -> FormContext:
    """Собрать :class:`FormContext` по карточке ``FormEntry``.

    Parameters
    ----------
    form_entry:
        Запись реестра форм (``scan_forms.FormEntry``).
    unpacked_root:
        Корень распакованной выгрузки. Им резолвятся относительные
        пути, вычисляются обезличенные пути для ``metadata`` и
        вырезается база из текстов предупреждения.
    type_resolver:
        Опциональный резолвер ссылочных типов ``uuid -> имя типа``
        (issue #147). Совместим с ``FormScanIndex.resolve_reference_type``
        (#88) и передаётся в ``object_decoder.decode_object_attributes``.
        Без него поведение прежнее: ссылка остаётся ``Ref#<uuid>``.
        Параметр keyword-only, поэтому существующие позиционные вызовы
        ``build_form_context(entry, root)`` не ломаются.

    Ни одна ветка не порождает данные, которых нет на диске.
    """
    return _build_form_context(
        form_entry, unpacked_root, type_resolver=type_resolver,
        include_dynamic_analysis=include_dynamic_analysis, common_form_index=common_form_index,
        common_form_max_depth=common_form_max_depth,
    )


def _build_form_context(
    form_entry: _FormEntryProtocol,
    unpacked_root: Path,
    *,
    type_resolver: _TypeResolver | None = None,
    include_dynamic_analysis: bool = False,
    common_form_index: CommonFormIndex | None = None,
    common_form_max_depth: int | None = None,
    elem_result: ElemIndexResult | None = None,
) -> FormContext:
    """Внутри runner структура живёт ровно до окончания обработки одной формы."""
    if common_form_max_depth is not None and common_form_index is None:
        raise ValueError('common_form_max_depth requires common_form_index')
    root = Path(unpacked_root)

    bsl_path = _resolve(form_entry.bsl_path, root)
    bsl_text = (_read_bsl(bsl_path, preserve_newlines=True) if include_dynamic_analysis or common_form_index is not None
                else _read_bsl(bsl_path))

    # Старые индексы форм могут не содержать это поле: толерантный доступ — часть контракта, а не долг.
    elem_json_path = getattr(form_entry, "elem_json_path", None)
    form_dir = _form_dir(form_entry, elem_json_path, root)
    summary, unresolved_data_paths = _build_summary(form_dir, root, elem_result)

    object_attributes, object_warnings, object_json = _build_object_attributes(
        form_entry, root, type_resolver=type_resolver
    )
    resolved_relations = _resolve_relations(summary, object_json)

    metadata: dict[str, Any] = {
        "form_path": _relative_str(form_entry.form_path, root),
        "elem_json_path": _relative_str(elem_json_path, root),
        "bsl_sha256": form_entry.bsl_sha256,
        "elem_sha256": form_entry.elem_sha256,
        "has_bsl": bsl_text is not None,
        "warnings": [
            sanitize_diagnostic(_strip_root(str(item), root))
            for item in (form_entry.warnings or [])
        ]
        + [sanitize_diagnostic(_strip_root(item, root)) for item in object_warnings],
    }

    dynamic_analysis = None
    if include_dynamic_analysis:
        from v8unpack_agent.dynamic_forms_context import analyze_dynamic_form

        dynamic_analysis = analyze_dynamic_form(
            bsl_text, _relative_str(form_entry.bsl_path, root) or 'Module.bsl',
            _resolve(getattr(form_entry, 'json_path', None), root),
            _resolve(elem_json_path, root),
        )

    common_creation = None
    if common_form_index is not None:
        relative_bsl = _relative_str(form_entry.bsl_path, root) or 'Module.bsl'
        metadata_path = _resolve(getattr(form_entry, 'json_path', None), root)
        metadata_status = _common_creation_form_status(metadata_path)
        if metadata_status is None:
            common_creation = common_form_index.analyze(bsl_text, relative_bsl, max_depth=common_form_max_depth)
        else:
            from v8unpack_agent.common_form_creation import CommonFormCreationAnalysis
            common_creation = CommonFormCreationAnalysis(
                common_form_max_depth, diagnostics=((metadata_status, 1),),
            )

    return FormContext(
        form_name=str(form_entry.form_name or ""),
        container_name=str(form_entry.container_name or ""),
        object_type=str(form_entry.object_type or ""),
        object_name=str(form_entry.object_name or ""),
        bsl_text=bsl_text,
        summary=summary,
        metadata=metadata,
        object_attributes=object_attributes,
        resolved_relations=resolved_relations,
        unresolved_data_paths=unresolved_data_paths,
        dynamic_analysis=dynamic_analysis,
        common_form_creation=common_creation,
    )


def _to_llm_prompt_fragment_chars(
    context: FormContext,
    max_chars: int = -1,
    *,
    sections: frozenset[str] | None = None,
) -> str:
    """Компактное текстовое представление для вставки в промпт.

    Порядок фиксирован: заголовок формы, ``## SUMMARY``,
    ``## OBJECT_ATTRIBUTES``, затем ``## BSL``. При жёстком лимите
    сохраняется префикс всего выбранного фрагмента: обрезка может затронуть
    любой блок, кроме атомарных строк отрицательного знания #141.

    ``max_chars=-1`` отключает обрезку и возвращает полный контекст.
    Нулевой и остальные отрицательные лимиты дают пустую строку.
    При положительном лимите результат детерминирован и всегда не длиннее
    ``max_chars``.

    Недоказанные ``data_path`` (issue #141) выводятся в секции
    ``## SUMMARY`` сразу после JSON выжимки — по одной строке на запись,
    маркер идёт первым, статус и причина — в той же строке. Строка
    атомарна относительно обрезки: если лимит попадает внутрь неё, она
    отбрасывается целиком. Без недоказанных привязок фрагмент совпадает
    с прежним форматом.

    ``sections`` (issue #146) — уже проверенный набор имён блоков;
    ``None`` означает полный состав. Выбор применяется до обрезки,
    исключённый блок не оставляет ни маркера, ни разделителя.
    """
    if max_chars == 0 or max_chars < -1:
        return ""

    header = "# FORM " + "/".join(
        part
        for part in (
            context.object_type,
            context.object_name,
            context.container_name,
            context.form_name,
        )
        if part
    )

    body = context.bsl_text if context.bsl_text is not None else NO_BSL_PLACEHOLDER

    if context.object_attributes is not None:
        object_block = _object_attributes_to_json(
            context.object_attributes, context.resolved_relations
        )
    else:
        object_block = NO_OBJECT_PLACEHOLDER

    # issue #142: диагностические части санитизируются до сборки и обрезки.
    header = sanitize_diagnostic(header)
    summary_block = sanitize_diagnostic(to_normalized_json(context.summary))
    status_lines = [
        sanitize_diagnostic(_data_path_status_line(entry))
        for entry in context.unresolved_data_paths
    ]
    # issue #289: агрегат идёт первой атомарной строкой после JSON выжимки,
    # до блока BSL, поэтому сохраняется при обрезке хвоста.
    if context.object_attributes is not None:
        status_lines.insert(0, _reference_types_line(context.object_attributes))

    # issue #146: блоки собираются в каноническом порядке ALL_SECTIONS;
    # при полном составе список строк совпадает с прежним символ в символ.
    blocks: dict[str, tuple[str, ...]] = {
        SECTION_FORM: (header,),
        SECTION_SUMMARY: (SUMMARY_MARKER, summary_block, *status_lines),
        SECTION_OBJECT_ATTRIBUTES: (OBJECT_ATTRIBUTES_MARKER, object_block),
        SECTION_BSL: (BSL_MARKER, body),
    }
    if context.dynamic_analysis is not None or context.common_form_creation is not None:
        blocks[SECTION_DYNAMIC_FORM_OPERATIONS] = (
            DYNAMIC_FORM_OPERATIONS_MARKER, _dynamic_projection_json(context)
        )
    selected = frozenset(ALL_SECTIONS) if sections is None else sections
    lines: list[str] = []
    status_start: int | None = None
    dynamic_start: int | None = None
    for name in ALL_SECTIONS:
        if name not in selected or name not in blocks:
            continue
        if name == SECTION_DYNAMIC_FORM_OPERATIONS:
            dynamic_start = len(lines)
        if name == SECTION_SUMMARY:
            status_start = len(lines) + 2
        lines.extend(blocks[name])
    fragment = "\n".join(lines)
    if dynamic_start is not None and max_chars > 0:
        start = sum(len(line) + 1 for line in lines[:dynamic_start])
        end = start + len(DYNAMIC_FORM_OPERATIONS_MARKER) + 1 + len(lines[dynamic_start + 1])
        if start < max_chars < end:
            max_chars = start

    if max_chars == -1 or status_start is None:
        return fragment if max_chars == -1 else fragment[:max_chars]

    # issue #141: обрезка не оставляет маркер без статуса — строка
    # отрицательного знания либо входит целиком, либо не входит вовсе.
    offset = sum(len(line) + 1 for line in lines[:status_start])
    for line in status_lines:
        end = offset + len(line)
        if offset < max_chars < end:
            return fragment[:offset]
        offset = end + 1
    return fragment[:max_chars]


def _data_path_status_line(entry: dict[str, Any]) -> str:
    """Строка LLM-проекции для одной записи отрицательного знания.

    Маркер стоит первым и в одной строке со ``status`` и ``reason``.
    Неизвестный статус не маскируется под доказанный: fail-closed
    выводится маркер ``unresolved``.
    """
    status = str(entry.get("status") or DATA_PATH_STATUS_UNRESOLVED)
    marker = DATA_PATH_MARKERS.get(
        status, DATA_PATH_MARKERS[DATA_PATH_STATUS_UNRESOLVED]
    )
    parts = [
        f'{DATA_PATH_LINE_PREFIX}"{marker}"',
        f"status: {status}",
        f"reason: {entry.get('reason')}",
        f"scope: {entry.get('scope')}",
    ]
    element = entry.get("element")
    if element is not None:
        parts.append("element: " + json.dumps(str(element), ensure_ascii=False))
    return "; ".join(parts)


def _reference_types_line(object_attributes: dict[str, Any]) -> str:
    """Стабильная строка агрегата ссылочных вхождений формы (issue #289)."""
    applicable = resolved = 0
    for _name, type_name, _section in iter_named_types(object_attributes):
        if not is_reference_type(type_name):
            continue
        applicable += 1
        if not _is_unresolved_ref(type_name):
            resolved += 1
    return (
        f"{REFERENCE_TYPES_LINE_PREFIX}applicable: {applicable}; "
        f"resolved: {resolved}; unresolved: {applicable - resolved}"
    )


def _is_unresolved_ref(type_name: Any) -> bool:
    if not isinstance(type_name, str) or not type_name.startswith(REF_PREFIX):
        return False
    return bool(UUID_RE.match(type_name[len(REF_PREFIX):]))


def _mark_unresolved_types(node: Any) -> Any:
    """Копия с ``type_resolved: false`` рядом с ``Ref#<uuid>`` (issue #289).

    Значение типа не меняется; у доказанных типов ключ не добавляется.
    """
    if isinstance(node, list):
        return [_mark_unresolved_types(item) for item in node]
    if not isinstance(node, dict):
        return node
    marked = {key: _mark_unresolved_types(value) for key, value in node.items()}
    type_value = node.get("Type") or node.get("type")
    if _is_unresolved_ref(type_value):
        marked[TYPE_RESOLVED_KEY] = False
    return marked


def _object_attributes_to_json(
    object_attributes: dict[str, Any], resolved_relations: list[dict[str, Any]]
) -> str:
    """Детерминированное JSON-представление реквизитов объекта."""
    payload = {
        "Properties": _mark_unresolved_types(object_attributes.get("Properties", [])),
        "TabularSections": _mark_unresolved_types(
            object_attributes.get("TabularSections", [])
        ),
        "ResolvedRelations": resolved_relations,
    }
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2)


def _build_object_attributes(
    form_entry: _FormEntryProtocol,
    root: Path,
    *,
    type_resolver: _TypeResolver | None = None,
) -> tuple[dict[str, Any] | None, list[str], Path | None]:
    """Найти и декодировать реквизиты объекта метаданных за формой.

    Best-effort, как и остальной модуль: отсутствие файла объекта или
    ошибка декодирования дают ``(None, [...], None)``, а не выдуманную
    структуру. ``type_resolver`` (issue #147) пробрасывается в декодер
    как есть: известный UUID превращается в читаемое имя типа,
    неизвестный остаётся безопасным ``Ref#<uuid>``. Догадок о типе
    метаданных модуль по-прежнему не делает и своего индекса не строит —
    источником имён служит вызывающий, обычно
    ``FormScanIndex.resolve_reference_type`` (#88).
    """
    object_json = object_json_path(form_entry)
    if object_json is None:
        # issue #172: отличаем «владельца нет по layout» от «файл не найден».
        # Читаем form_entry: в FormContext object_name нормализуется через
        # `or ""`, и None там уже не отличим от пустой строки.
        if form_entry.object_name == "":
            warning = "object_context: объект-владелец отсутствует по layout"
        else:
            warning = "object_context: файл объекта метаданных не найден"
        return None, [warning], None

    decode_result = decode_object_attributes(
        object_json,
        type_resolver=type_resolver,
    )
    warnings = list(decode_result.warnings)
    if not decode_result.ok:
        return None, warnings, object_json

    return decode_result.data, warnings, object_json


def _resolve_relations(
    summary: FormSummary, object_json: Path | None
) -> list[dict[str, Any]]:
    """Обогатить ``data``-связи ``summary.relations`` типом/синонимом.

    Только связи ``kind == "data"`` резолвятся через ``catalog_resolver``:
    это единственные связи с ``data_path``, для которых резолюция по
    файлу объекта имеет смысл. Связи ``kind == "event"`` не трогаются.
    Если ``object_json`` не найден, все data-связи возвращаются как
    нерезолвленные — без обращения к диску.
    """
    resolved: list[dict[str, Any]] = []
    for relation in summary.relations:
        if relation.get("kind") != "data":
            continue
        data_path = str(relation.get("target") or "")
        if not data_path:
            continue
        if object_json is None:
            resolved.append({
                "data_path": data_path,
                "object_type": "",
                "attribute_name": data_path.rsplit(".", 1)[-1],
                "value_type": None,
                "synonym": None,
                "resolved": False,
            })
            continue
        binding = resolve_data_path(data_path, object_json)
        resolved.append({
            "data_path": binding.data_path,
            "object_type": binding.object_type,
            "attribute_name": binding.attribute_name,
            "value_type": binding.value_type,
            "synonym": binding.synonym,
            "resolved": binding.resolved,
        })
    return resolved


def _resolve(value: str | Path | None, root: Path) -> Path | None:
    """Привести путь к абсолютному виду относительно ``root``.

    ``FormEntry`` содержит и абсолютные (``form_path``, ``bsl_path``), и
    относительные (``elem_json_path``) пути — обрабатываются оба случая.
    """
    if value is None:
        return None
    path = Path(value)
    return path if path.is_absolute() else root / path


def _read_bsl(bsl_path: Path | None, *, preserve_newlines: bool = False) -> str | None:
    """Прочитать модуль формы явно в UTF-8.

    Отсутствие файла — штатный ``None`` (у elem-only форм ``bsl_path``
    вообще является заглушкой). Ошибки чтения не глотаются.
    """
    if bsl_path is None or not bsl_path.is_file():
        return None
    if preserve_newlines:
        with bsl_path.open(encoding="utf-8", newline="") as stream:
            return stream.read()
    return bsl_path.read_text(encoding="utf-8")


def _form_dir(
    form_entry: _FormEntryProtocol, elem_json_path: str | Path | None, root: Path
) -> Path | None:
    """Каталог формы для ``build_form_summary``.

    Приоритет у ``elem_json_path``: это подтверждённый реестром источник
    структуры (issue #57). Если поле ``None`` (старые индексы) — берётся
    ``form_path``; ``build_form_summary`` сам найдёт ``*.elem.json`` в каталоге.
    """
    elem_abs = _resolve(elem_json_path, root)
    if elem_abs is not None:
        return elem_abs.parent
    return _resolve(form_entry.form_path, root)


def _build_summary(
    form_dir: Path | None, root: Path, elem_result: ElemIndexResult | None = None,
) -> tuple[FormSummary, list[dict[str, Any]]]:
    """Выжимка структуры формы единственным парсером проекта.

    Каталога формы может не быть вовсе — например, индекс старше
    выгрузки. Тогда возвращается пустая выжимка с предупреждением:
    вызывать парсер по несуществующему пути нет смысла, а глотать
    произвольные исключения нельзя.

    Вторым элементом возвращается явное отрицательное знание о
    ``data_path`` (issue #141). Оно выводится из структурных фактов
    (каталог, файл структуры, флаг ``elem_index_ok``, привязки), а не из
    текста ``warnings``.
    """
    if form_dir is None or not form_dir.is_dir():
        location = _relative_str(form_dir, root) or "неизвестно"
        summary = FormSummary(
            warnings=[f"каталог формы не найден: {location}"]
        )
        return summary, [_form_status(DATA_PATH_REASON_FORM_DIR_MISSING)]

    if elem_result is None:
        elem_result = parse_elem_json(form_dir, write_index=False)
    summary = _anonymize_summary(
        build_form_summary_from_elem_index(elem_result), root
    )
    if not elem_result.elem_index_ok:
        return summary, [_form_status(_unindexed_reason(form_dir))]
    return summary, _element_statuses(summary)


def _status_entry(reason: str, scope: str, element: str | None) -> dict[str, Any]:
    """Каноническая запись отрицательного знания (issue #141)."""
    return {
        "scope": scope,
        "element": element,
        "data_path": None,
        "status": DATA_PATH_REASONS[reason],
        "reason": reason,
    }


def _form_status(reason: str) -> dict[str, Any]:
    """Отрицательное знание для всей формы: элементы не прочитаны."""
    return _status_entry(reason, "form", None)


def _unindexed_reason(form_dir: Path) -> str:
    """Причина, по которой структура формы не прочитана.

    Файл ищется тем же локатором, что и в ``parse_elem_json``. Проверка
    ``json.loads`` лишь различает «файл не является JSON» и «JSON есть, но
    раскладка не распознана»; структуру она не разбирает.
    """
    elem_path = _find_elem_json(form_dir)
    if elem_path is None:
        return DATA_PATH_REASON_ELEM_JSON_MISSING
    try:
        json.loads(Path(elem_path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return DATA_PATH_REASON_ELEM_JSON_INVALID
    return DATA_PATH_REASON_LAYOUT_NOT_RECOGNIZED


def _element_statuses(summary: FormSummary) -> list[dict[str, Any]]:
    """Элементы данных без доказанной привязки.

    Учитываются только типы из ``coverage_metric.DATA_ELEMENT_TYPES``:
    у служебных элементов привязки нет по определению. Доказанной считается
    привязка, которую уже выдал парсер (``relations`` с ``kind == "data"``).
    Порядок повторяет ``summary.elements``, дубликаты имён схлопываются.
    """
    proven = {
        str(relation.get("element") or "")
        for relation in summary.relations
        if relation.get("kind") == "data" and relation.get("target")
    }
    statuses: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in summary.elements:
        if item.get("kind") not in DATA_ELEMENT_TYPES:
            continue
        name = str(item.get("name") or "")
        if name in proven or name in seen:
            continue
        seen.add(name)
        statuses.append(
            _status_entry(DATA_PATH_REASON_BINDING_NOT_PROVEN, "element", name)
        )
    return statuses


def _anonymize_summary(summary: FormSummary, root: Path) -> FormSummary:
    """Убрать базу ``root`` из текстов предупреждения выжимки.

    Предупреждения ``parse_elem_json`` могут содержать абсолютный путь
    каталога формы, а ``FormContext`` идёт в промпт и в отчёты. Парсер не
    меняется: текст только обезличивается здесь, на границе контекста.
    Если менять нечего, возвращается тот же объект.
    """
    original = list(summary.warnings)
    cleaned = [_strip_root(str(item), root) for item in original]
    if cleaned == original:
        return summary
    return replace(summary, warnings=cleaned)


def _strip_root(text: str, root: Path) -> str:
    """Вырезать префикс ``root`` из произвольного текста.

    Сначала убирается более длинная форма базы, чтобы символические
    ссылки не оставляли хвостов. Разделитель после базы тоже убирается,
    чтобы остался именно относительный путь.
    """
    for base in _root_bases(root):
        if not base:
            continue
        for separator in ("/", "\\"):
            text = text.replace(base + separator, "")
        text = text.replace(base, "")
    return text


def _root_bases(root: Path) -> tuple[str, ...]:
    """Формы записи корня, от длинной к короткой."""
    bases = {str(root)}
    try:
        bases.add(str(root.resolve()))
    except OSError:
        pass
    return tuple(sorted(bases, key=len, reverse=True))


def _relative_str(value: str | Path | None, root: Path) -> str | None:
    """Обезличенный относительный posix-строка или ``None``.

    Абсолютные локальные пути в публичные метаданные не попадают.
    Если путь лежит вне ``root``, остаётся только имя последнего сегмента.
    """
    if value is None:
        return None

    path = Path(value)
    if not path.is_absolute():
        return path.as_posix()

    for base in (root, root.resolve()):
        for candidate in (path, path.resolve()):
            try:
                return candidate.relative_to(base).as_posix()
            except ValueError:
                continue

    return path.name


# --- issue #125: token budget ---

_TOKEN_BUDGET_PAIRING_ERROR = (
    "to_llm_prompt_fragment: max_tokens и count_tokens передаются только вместе"
)


def _split_complete_lines(text: str) -> list[str]:
    parts = text.split("\n")
    lines = [part + "\n" for part in parts[:-1]]
    if parts[-1]:
        lines.append(parts[-1])
    return lines


def _line_prefix(lines: list[str], char_cap: int) -> list[str]:
    kept: list[str] = []
    total = 0
    for line in lines:
        if total + len(line) > char_cap:
            break
        kept.append(line)
        total += len(line)
    return kept


def _safe_token_count(count_tokens: Callable[[str], int], text: str) -> int | None:
    try:
        value = count_tokens(text)
    except Exception:  # noqa: BLE001 - сбой внешнего счётчика не роняет промпт
        return None
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return value


# --- issue #146: section selection ---

_SECTIONS_ALLOWED_TEXT = ", ".join(ALL_SECTIONS)


def _normalize_sections(sections: Iterable[str]) -> frozenset[str]:
    """Проверить ``sections`` и вернуть множество допустимых имён.

    Строка целиком отклоняется: иначе ``"form"`` молча разобралась бы на
    символы. Неизвестные имена перечисляются в отсортированном виде, текст
    сообщения проходит границу #142.
    """
    if isinstance(sections, (str, bytes)):
        raise TypeError(
            "to_llm_prompt_fragment: sections — набор имён секций, а не строка"
        )
    selected: set[str] = set()
    unknown: set[str] = set()
    for name in sections:
        if not isinstance(name, str):
            raise TypeError("to_llm_prompt_fragment: имя секции должно быть str")
        if name in ALL_SECTIONS:
            selected.add(name)
        else:
            unknown.add(name)
    if unknown:
        names = ", ".join(repr(name) for name in sorted(unknown))
        raise ValueError(sanitize_diagnostic(
            f"to_llm_prompt_fragment: неизвестные секции: {names}; "
            f"допустимые: {_SECTIONS_ALLOWED_TEXT}"
        ))
    if selected and SECTION_FORM not in selected:
        raise ValueError(
            "to_llm_prompt_fragment: непустой sections должен включать "
            f"{SECTION_FORM!r}: заголовок # FORM идентифицирует форму"
        )
    return frozenset(selected)


# --- issue #460: режим framed (ADR #457) ---

_FRAMED_BOM = chr(0xFEFF)


def _dynamic_projection_json(context: FormContext) -> str:
    projection = {} if context.dynamic_analysis is None else context.dynamic_analysis.projection()
    if context.common_form_creation is not None:
        projection['common_form_creation'] = context.common_form_creation.to_dict()
    return json.dumps(projection, ensure_ascii=False,
                      sort_keys=True, separators=(',', ':'), allow_nan=False)


def _framed_sections(
    context: FormContext, selected: frozenset[str]
) -> list[tuple[str, str, str, str | None]]:
    """Секции нового режима: (имя, служебная строка, канон, kind блока|None).

    Канон заголовка, выжимки и реквизитов санитизируется так же, как в
    прежнем режиме (#142), затем кодируется как недоверенный текст.
    """
    name = "/".join(
        part
        for part in (
            context.object_type,
            context.object_name,
            context.container_name,
            context.form_name,
        )
        if part
    )
    summary_lines = [sanitize_diagnostic(to_normalized_json(context.summary))]
    if context.object_attributes is not None:
        summary_lines.append(_reference_types_line(context.object_attributes))
    summary_lines.extend(
        sanitize_diagnostic(_data_path_status_line(entry))
        for entry in context.unresolved_data_paths
    )
    if context.object_attributes is not None:
        attributes: str | None = _object_attributes_to_json(
            context.object_attributes, context.resolved_relations
        )
    else:
        attributes = None
    items: list[tuple[str, str, str, str | None]] = [
        (SECTION_FORM, "# FORM", sanitize_diagnostic(name), "name"),
        (SECTION_SUMMARY, SUMMARY_MARKER, "\n".join(summary_lines), "text"),
        (
            SECTION_OBJECT_ATTRIBUTES,
            OBJECT_ATTRIBUTES_MARKER,
            NO_OBJECT_PLACEHOLDER if attributes is None else attributes,
            None if attributes is None else "text",
        ),
        (
            SECTION_BSL,
            BSL_MARKER,
            NO_BSL_PLACEHOLDER if context.bsl_text is None else context.bsl_text,
            None if context.bsl_text is None else "bsl",
        ),
    ]
    if context.dynamic_analysis is not None or context.common_form_creation is not None:
        items.insert(-1, (SECTION_DYNAMIC_FORM_OPERATIONS,
                         DYNAMIC_FORM_OPERATIONS_MARKER,
                         _dynamic_projection_json(context), "text"))
    return [item for item in items if item[0] in selected]


def _framed_fragment(
    context: FormContext,
    selected: frozenset[str],
    fits: Callable[[str], bool],
    *, char_cap: int = -1,
) -> str:
    """Собрать фрагмент нового режима в пределах бюджета ``fits``.

    Секции идут в каноническом порядке. Частично включается только блок
    BSL — по целым строкам, с ``truncated=1`` и ``omitted`` в заголовке;
    остальные блоки атомарны: невместившаяся секция и все следующие
    отбрасываются. Если не помещается даже первая секция — пустая строка.
    """
    items = _framed_sections(context, selected)
    rendered: list[str] = []
    number = 0
    for _name, label, canon, kind in items:
        if kind is None:
            piece = f"{label}\n{canon}\n"
            if not fits("".join(rendered) + piece):
                break
            rendered.append(piece)
            continue
        number += 1
        if kind != "bsl":
            piece = label + "\n" + encode_block(canon, n=number, kind=kind)
            if not fits("".join(rendered) + piece):
                break
            rendered.append(piece)
            continue
        raw = FILE_BOM_BYTES if canon.startswith(_FRAMED_BOM) else b""
        diag = diag_line(detect_untrusted_chars(canon, raw=raw))
        lines = _split_complete_lines(canon)
        prefix = "".join(rendered)

        def bsl_piece(
            count: int, label: str = label, lines: list[str] = lines,
            number: int = number, diag: str = diag,
        ) -> str:
            return label + "\n" + encode_block(
                "".join(lines[:count]), n=number, kind="bsl",
                total_lines=len(lines), diag=diag,
            )

        first = len(lines)
        full_piece = None
        if char_cap > 0:
            full_piece = bsl_piece(first)
            if len(prefix) + len(full_piece) > char_cap:
                # Truncated prefixes grow monotonically in encoded characters.
                # Full blocks are separate: dropping `omitted` can make them shorter.
                low, high, first = 0, len(lines) - 1, -1
                while low <= high:
                    middle = (low + high) // 2
                    if len(prefix) + len(bsl_piece(middle)) <= char_cap:
                        first = middle
                        low = middle + 1
                    else:
                        high = middle - 1
        accepted = None
        for count in range(first, -1, -1):
            piece = full_piece if count == len(lines) and full_piece is not None else bsl_piece(count)
            # Keep descending token checks: user counters need not be monotonic.
            if fits(prefix + piece):
                accepted = piece
                break
        if accepted is None:
            break
        rendered.append(accepted)
    return "".join(rendered)


def _framed_prompt_fragment(
    context: FormContext,
    selected: frozenset[str],
    max_chars: int,
    max_tokens: int | None,
    count_tokens: Callable[[str], int] | None,
) -> str:
    if max_chars == 0 or max_chars < -1 or (max_tokens is not None and max_tokens <= 0):
        return ""

    def chars_fit(text: str) -> bool:
        return max_chars == -1 or len(text) <= max_chars

    if max_tokens is None or count_tokens is None:
        return _framed_fragment(context, selected, chars_fit, char_cap=max_chars)
    limit = max_tokens
    counter = count_tokens
    failed = False

    def both_fit(text: str) -> bool:
        nonlocal failed
        if not chars_fit(text):
            return False
        tokens = _safe_token_count(counter, text)
        if tokens is None:
            failed = True
            return False
        return tokens <= limit

    result = _framed_fragment(context, selected, both_fit, char_cap=max_chars)
    if failed:
        return _framed_fragment(context, selected, chars_fit, char_cap=max_chars)
    return result


def to_llm_prompt_fragment(
    context: FormContext,
    max_chars: int = -1,
    *,
    max_tokens: int | None = None,
    count_tokens: Callable[[str], int] | None = None,
    sections: Iterable[str] | None = None,
    representation: Literal["legacy", "framed"] = "legacy",
) -> str:
    """Фрагмент для промпта с символьным и опциональным токенным бюджетом.

    Без ``max_tokens`` и ``count_tokens`` результат бит-в-бит совпадает с
    символьным режимом (#77). Контракт токенного режима (#125):

    - ``max_tokens`` и ``count_tokens`` передаются только вместе, иначе
      ``ValueError``;
    - ``max_tokens <= 0`` даёт пустую строку;
    - итог — префикс из целых строк санитизированного фрагмента, для
      которого одновременно ``len(result) <= max_chars`` (по семантике
      символьного режима) и ``count_tokens(result) <= max_tokens``;
    - исключение или некорректный результат ``count_tokens`` (не ``int``,
      ``bool`` или отрицательное число) — fail-safe fallback на символьный
      бюджет с той же границей целых строк, исходное исключение не
      пробрасывается.

    Выбор блоков (#146): ``sections=None`` — полный состав, результат
    бит-в-бит прежний. Иначе выводятся только выбранные целые блоки в
    каноническом порядке :data:`ALL_SECTIONS`; порядок и дубликаты в
    ``sections`` на результат не влияют. Пустой набор даёт пустую строку.
    Непустой набор обязан включать :data:`SECTION_FORM`, неизвестное имя —
    ``ValueError``. Оба бюджета считаются по уже отфильтрованному тексту.

    ``representation="framed"`` (#460, ADR #457): имя формы — блок
    ``kind=name``, выжимка и реквизиты — блоки ``kind=text``, BSL — блок
    ``kind=bsl`` со строкой ``<<<UNTRUSTED_DIAG …>>>``; бюджеты применяются к
    итоговому тексту, частично входит только блок BSL (целыми строками).
    Сбой ``count_tokens`` — fallback на символьный бюджет, как в прежнем
    режиме. По умолчанию ``legacy``: вывод бит-в-бит прежний.
    """
    if representation not in ("legacy", "framed"):
        raise ValueError("to_llm_prompt_fragment: representation — 'legacy' или 'framed'")
    selected = None if sections is None else _normalize_sections(sections)
    if representation == "framed":
        if (max_tokens is None) != (count_tokens is None):
            raise ValueError(_TOKEN_BUDGET_PAIRING_ERROR)
        if max_tokens is not None and (
            isinstance(max_tokens, bool) or not isinstance(max_tokens, int)
        ):
            raise TypeError("to_llm_prompt_fragment: max_tokens должен быть int")
        if count_tokens is not None and not callable(count_tokens):
            raise TypeError("to_llm_prompt_fragment: count_tokens должен быть callable")
        chosen = frozenset(ALL_SECTIONS) if selected is None else selected
        return _framed_prompt_fragment(
            context, chosen, max_chars, max_tokens, count_tokens
        )

    def chars(limit: int) -> str:
        if selected is None:
            return _to_llm_prompt_fragment_chars(context, limit)
        return _to_llm_prompt_fragment_chars(context, limit, sections=selected)

    if max_tokens is None and count_tokens is None:
        return chars(max_chars)
    if max_tokens is None or count_tokens is None:
        raise ValueError(_TOKEN_BUDGET_PAIRING_ERROR)
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int):
        raise TypeError("to_llm_prompt_fragment: max_tokens должен быть int")
    if not callable(count_tokens):
        raise TypeError("to_llm_prompt_fragment: count_tokens должен быть callable")
    if max_tokens <= 0:
        return ""

    char_limited = chars(max_chars)
    if not char_limited:
        return ""
    full = chars(-1)
    lines = _line_prefix(_split_complete_lines(full), len(char_limited))

    def fits(count: int) -> bool | None:
        tokens = _safe_token_count(count_tokens, "".join(lines[:count]))
        if tokens is None:
            return None
        return tokens <= max_tokens

    low, high = 0, len(lines)
    while low < high:
        mid = (low + high + 1) // 2
        verdict = fits(mid)
        if verdict is None:
            result = "".join(lines)
            return chars(len(result)) if isinstance(context, FormContext) and (context.dynamic_analysis is not None or context.common_form_creation is not None) else result
        if verdict:
            low = mid
        else:
            high = mid - 1
    result = "".join(lines[:low])
    return chars(len(result)) if isinstance(context, FormContext) and (context.dynamic_analysis is not None or context.common_form_creation is not None) else result
