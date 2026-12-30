"""Production runner пайплайна обработки распакованной выгрузки (issue #198).

Модуль — чистая библиотека: он не разбирает аргументы командной строки, не
пишет отчёт на диск и не завершает процесс. Владение exit code и запись
отчёта относятся к :mod:`v8unpack_agent.cli`.

Состав прогона
--------------

1. Обнаружить формы и собрать предупреждения сканера.
2. Для каждой формы один раз прочитать структуру через ``parse_elem_json``.
3. Использовать этот результат для хеша, контекста и статуса индекса.
4. ``scan_common_modules`` и ``build_common_module_context`` — общие модули.
5. ``extract_all_skd_queries`` — артефакты СКД.
6. ``scan_*_modules`` (issue #208) — опциональный индекс BSL-модулей
   конфигурации, объектов, наборов записей, команд, констант и сервисов;
   по умолчанию выключен (``include_module_index``). В режиме
   ``mode="external"`` к ним добавляется ``scan_external_object_modules``
   (issue #351) — модули объекта внешних обработок и отчётов; группы
   ``module_groups`` на него не действуют.

Границы деградации
------------------

Ошибка отдельного объекта не прерывает прогон и попадает в отчёт как
``partial`` либо ``failed``. Управляемая фатальная ошибка стадии обнаружения
даёт ``completed=false`` и ``fatal_error``. Отсутствие ``object_attributes``,
owner-уровня и BSL у elem-only формы деградацией не считается.

Для индекса модулей (issue #208) деградацию даёт только
``read_error``. Состояния ``empty``, ``whitespace_only`` и ``missing`` — допустимые
состояния выгрузки: модуль учтён в отчёте со статусом ``excluded``
(текста для LLM нет) и не меняют exit code. Сбой сканера или дубль
идентификатора модуля — фатальная ошибка ``modules_failed``.

Пропуск группы объектов (``include_skd``/``include_common_modules``) не
создаёт результатов: обнаружение не выполняется, поэтому в отчёте таких
объектов нет.

Переносимость
-------------

Пути строятся только через :mod:`pathlib`, абсолютные пути и разделители
конкретной ОС в отчёт не попадают. Идентификатор формы берётся из
``FormContext.metadata['form_path']`` — уже относительного posix-пути.

Граница санитизации (issue #142)
--------------------------------

Сообщения исключений и ``RunOutcome.scan_warnings`` проходят через
:func:`~v8unpack_agent._safe_paths.sanitize_diagnostic`. Непредвиденное
исключение в любой точке прогона, в том числе после формирования основных
полей, не выходит из :func:`run_pipeline`: оно становится
``fatal_error`` с кодом ``internal_error`` и санитизированным сообщением.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import TYPE_CHECKING, Literal

from v8unpack_agent._safe_paths import sanitize_diagnostic
from v8unpack_agent.command_modules import scan_command_modules
from v8unpack_agent.common_modules import (
    build_common_module_context,
    scan_common_modules,
)
from v8unpack_agent.configuration_modules import scan_configuration_modules
from v8unpack_agent.elem_parser import parse_elem_json
from v8unpack_agent.extension_modules import apply_extension
from v8unpack_agent.external_object_modules import scan_external_object_modules
from v8unpack_agent.form_context import (
    FormContext,
    _build_form_context,
    to_llm_prompt_fragment,
)
from v8unpack_agent.metadata_modules import scan_metadata_object_modules
from v8unpack_agent.modules import ModuleEntry, ModuleIndex
from v8unpack_agent.record_set_modules import scan_record_set_modules
from v8unpack_agent.reference_resolution import (
    ReferenceResolutionCollector,
    ReferenceResolutionSummary,
)
from v8unpack_agent.run_report import (
    ModuleStatusTable,
    ObjectRunResult,
    PostRunReport,
    RunFatalError,
    RunObjectKind,
    RunObjectStatus,
    RunReportValidationError,
    RunSummary,
    common_module_status,
    module_object_kind,
    module_read_status,
    scan_warning_reason_code,
    skd_status,
    unindexed_reason_code,
)
from v8unpack_agent.scan_forms import (
    SCAN_WARNING_REFERENCE_TYPES_UNRESOLVED,
    FormEntry,
    FormScanIndex,
    _discover_forms,
    _first_incomplete_warning,
    _format_scan_warning,
    _owner_types,
    _structure_digest,
    _structure_directory,
)
from v8unpack_agent.service_modules import scan_service_modules
from v8unpack_agent.skd_extractor import extract_all_skd_queries
from v8unpack_agent.value_manager_modules import scan_value_manager_modules

__all__ = [
    "MODULE_GROUPS",
    "SCHEMA_VERSION",
    "RunOptions",
    "RunOutcome",
    "run_pipeline",
]

SCHEMA_VERSION = 2

# Группы индекса модулей (issue #346): по одной на сканер, порядок фиксирован.
MODULE_GROUPS: tuple[str, ...] = (
    "configuration",
    "metadata",
    "record-sets",
    "commands",
    "value-managers",
    "services",
)

STAGE_SCAN = "scan"
STAGE_BUILD_CONTEXT = "build_context"
STAGE_PARSE_ELEM = "parse_elem"
STAGE_COMMON_MODULES = "common_modules"
STAGE_SKD = "skd"
STAGE_MODULES = "modules"

REASON_CONTEXT_BUILD_ERROR = "context_build_error"
REASON_PROMPT_BUILD_ERROR = "prompt_build_error"
REASON_ELEM_INDEX_UNAVAILABLE = "elem_index_unavailable"
REASON_SCAN_WARNING_UNCLASSIFIED = "scan_warning_unclassified"
REASON_COMMON_MODULE_CONTEXT_ERROR = "common_module_context_error"
REASON_COMMON_MODULE_UNCLASSIFIED = "common_module_unclassified"
REASON_SKD_UNCLASSIFIED = "skd_unclassified"
REASON_MODULE_UNCLASSIFIED = "module_unclassified"

FATAL_SCAN_FAILED = "scan_failed"
FATAL_COMMON_MODULES_FAILED = "common_modules_failed"
FATAL_SKD_FAILED = "skd_failed"
FATAL_REFERENCE_RESOLUTION_FAILED = "reference_resolution_failed"
FATAL_MODULES_FAILED = "modules_failed"
FATAL_INTERNAL_ERROR = "internal_error"
FATAL_ERROR_TYPE_FALLBACK = "runtime_error"

_MACHINE_CODE_RE = re.compile(r"^[a-z][a-z0-9_]*$")
_CAMEL_BOUNDARY_RE = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_NON_CODE_CHARS_RE = re.compile(r"[^a-z0-9_]+")
_UNKNOWN_OBJECT = "unknown_object"
_MESSAGE_LIMIT = 180
_COMMON_MODULE_CONTAINER = "CommonModule"
_COMMON_MODULE_BSL_NAME = "CommonModule.obj.bsl"


if TYPE_CHECKING:
    from v8unpack_agent.common_form_creation import (
        CommonFormIndex,
        _CommonCreationCollector,
    )
    from v8unpack_agent.dynamic_forms_context import _DynamicAnalysisCollector


@dataclass(frozen=True)
class RunOptions:
    """Параметры одного прогона пайплайна.

    Attributes
    ----------
    export_root:
        Корень уже распакованной выгрузки. Распаковка в задачу не входит.
    mode:
        Режим сканирования форм: конфигурация или внешние обработки.
    owner_index:
        Для внешних форм можно передать явный снимок конфигурации владельца
        от ``scan_forms``. Принадлежность проверяет вызывающая сторона.
    include_common_modules:
        ``False`` полностью отключает обнаружение общих модулей.
    include_skd:
        ``False`` полностью отключает извлечение артефактов СКД.
    include_reference_resolution:
        ``True`` (по умолчанию) добавляет в отчёт сводку резолюции
        ссылочных типов (issue #288). На статусы объектов и код возврата
        сводка не влияет.
    max_prompt_chars:
        Лимит длины промпт-фрагмента; ``-1`` — без ограничения.
    include_module_index:
        ``True`` включает индекс BSL-модулей (issue #208). По умолчанию
        выключен: прежние отчёты не меняются.
    module_groups:
        Группы индекса модулей (issue #346), подмножество MODULE_GROUPS.
        ``None`` — все группы. Допустимо только при
        ``include_module_index=True``. После конструирования значение
        нормализовано: без повторов, в фиксированном порядке групп.
        Ошибка значения даёт ``ValueError`` без повтора введённых данных.
    representation:
        Режим представления данных выгрузки в промпт-фрагментах (#461,
        ADR #457): ``"legacy"`` (по умолчанию, прежний вывод) или
        ``"framed"``. Отчёт не меняется; ``prompt_chars`` отражает длину
        фрагментов выбранного режима.
    """

    export_root: Path
    mode: Literal["config", "external"] = "config"
    include_common_modules: bool = True
    include_skd: bool = True
    include_reference_resolution: bool = True
    max_prompt_chars: int = -1
    include_module_index: bool = False
    module_groups: tuple[str, ...] | None = None
    representation: Literal["legacy", "framed"] = "legacy"
    include_dynamic_analysis: bool = False
    include_common_form_creation: bool = False
    common_form_max_depth: int | None = None
    owner_index: FormScanIndex | None = field(default=None, kw_only=True, repr=False, hash=False)

    def __post_init__(self) -> None:
        _owner_types(self.mode, self.owner_index)
        if self.representation not in ("legacy", "framed"):
            raise ValueError("representation: ожидается 'legacy' или 'framed'")
        depth = self.common_form_max_depth
        if depth is not None and (type(depth) is not int or depth < 0 or not self.include_common_form_creation):
            raise ValueError("common_form_max_depth requires opt-in and a nonnegative integer")
        groups = self.module_groups
        if groups is None:
            return
        if not self.include_module_index:
            raise ValueError("module_groups требует include_module_index=True")
        if not isinstance(groups, (tuple, list)) or not groups:
            raise ValueError("module_groups: нужен непустой набор групп")
        valid = all(
            isinstance(item, str) and item in MODULE_GROUPS for item in groups
        )
        if not valid:
            raise ValueError("module_groups: недопустимое имя группы модулей")
        selected = frozenset(groups)
        normalized = tuple(name for name in MODULE_GROUPS if name in selected)
        object.__setattr__(self, "module_groups", normalized)


@dataclass(frozen=True)
class RunOutcome:
    """Результат прогона без побочных эффектов.

    Attributes
    ----------
    report:
        Готовый :class:`~v8unpack_agent.run_report.PostRunReport`.
    scan_warnings:
        Предупреждения уровня прогона: они не привязаны к объекту и в отчёт
        не попадают, но доступны вызывающему коду для журналирования.
    prompt_chars:
        Суммарная длина собранных промпт-фрагментов.
    """

    report: PostRunReport
    scan_warnings: tuple[str, ...] = ()
    prompt_chars: int = 0

    @property
    def completed(self) -> bool:
        """Прогон завершён управляемо, фатальной ошибки нет."""
        return self.report.completed

    @property
    def degraded(self) -> bool:
        """Есть хотя бы один ``partial`` или ``failed`` объект."""
        summary = self.report.summary
        return bool(summary.partial or summary.failed)


def run_pipeline(options: RunOptions) -> RunOutcome:
    """Выполнить полный прогон и вернуть отчёт без записи на диск.

    Функция не бросает исключений пайплайна: управляемая фатальная ошибка
    превращается в ``fatal_error`` отчёта, а ошибка отдельного объекта — в
    ``failed``/``partial`` результат. Непредвиденное исключение вне
    стадийных обработчиков даёт ``fatal_error`` с кодом ``internal_error``
    (issue #142): исходный текст и traceback наружу не выходят.
    """
    started_at = _utc_now()
    try:
        return _run_pipeline(options, started_at)
    except Exception as exc:  # noqa: BLE001 — внешняя fail-closed граница прогона
        return _internal_failure(started_at, exc)


def _internal_failure(started_at: str, error: BaseException) -> RunOutcome:
    """Собрать управляемый отчёт для непредвиденного исключения прогона."""
    report = PostRunReport(
        schema_version=SCHEMA_VERSION,
        completed=False,
        started_at=started_at,
        finished_at=_utc_now(),
        summary=RunSummary.from_objects(()),
        objects=(),
        fatal_error=_fatal_error(FATAL_INTERNAL_ERROR, error),
    )
    return RunOutcome(report=report)


def _run_pipeline(options: RunOptions, started_at: str) -> RunOutcome:
    """Тело прогона; исключения перехватывает :func:`run_pipeline`."""
    export_root = Path(options.export_root)

    objects: list[ObjectRunResult] = []
    scan_warnings: list[str] = []
    prompt_chars = 0
    fatal: RunFatalError | None = None
    module_table: ModuleStatusTable | None = None
    resolution: ReferenceResolutionCollector | None = (
        ReferenceResolutionCollector() if options.include_reference_resolution else None
    )
    resolution_summary: ReferenceResolutionSummary | None = None
    dynamic_collector = None
    if options.include_dynamic_analysis:
        from v8unpack_agent.dynamic_forms_context import _DynamicAnalysisCollector
        dynamic_collector = _DynamicAnalysisCollector()

    common_creation_collector = None
    if options.include_common_form_creation:
        from v8unpack_agent.common_form_creation import _CommonCreationCollector
        common_creation_collector = _CommonCreationCollector()

    try:
        index = _discover_forms(
            export_root,
            mode=options.mode,
            include_elem_only=True,
            owner_index=options.owner_index,
        )
    except Exception as exc:  # noqa: BLE001
        fatal = _fatal_error(FATAL_SCAN_FAILED, exc)
    else:
        scan_warnings.extend(sanitize_diagnostic(w) for w in index.scan_warnings)
        common_form_index = None
        if options.include_common_form_creation and index.forms:
            from v8unpack_agent.common_form_creation import CommonFormIndex
            common_form_index = CommonFormIndex(export_root)
        for entry in index.forms:
            if dynamic_collector is None and common_form_index is None:
                result, fragment_chars = _process_form(
                    entry, export_root, index, options, resolution
                )
            else:
                result, fragment_chars = _process_form(
                    entry, export_root, index, options, resolution, dynamic_collector,
                    common_form_index, common_creation_collector
                )
            objects.append(result)
            prompt_chars += fragment_chars

        if fatal is None and options.include_common_modules:
            fatal = _process_common_modules(export_root, objects)

        if fatal is None and options.include_module_index:
            fatal, module_table = _process_module_index(
                export_root,
                objects,
                options.module_groups,
                mode=options.mode,
            )

        if fatal is None and options.include_skd:
            fatal = _process_skd(export_root, objects)

        if fatal is None and resolution is not None:
            try:
                resolution_summary = resolution.summarize(
                    export_root, index.reference_types
                )
            except Exception as exc:  # noqa: BLE001
                fatal = _fatal_error(FATAL_REFERENCE_RESOLUTION_FAILED, exc)
            else:
                if resolution_summary.unresolved:
                    scan_warnings.append(
                        _format_scan_warning(
                            SCAN_WARNING_REFERENCE_TYPES_UNRESOLVED,
                            "ссылочные типы не резолвлены: "
                            f"{resolution_summary.unresolved} вхождений, "
                            f"{resolution_summary.unresolved_uuids} UUID",
                        )
                    )

    ordered = tuple(objects)
    report = PostRunReport(
        schema_version=SCHEMA_VERSION,
        completed=fatal is None,
        started_at=started_at,
        finished_at=_utc_now(),
        summary=RunSummary.from_objects(ordered),
        objects=ordered,
        fatal_error=fatal,
        modules=module_table,
        reference_resolution=resolution_summary,
        dynamic_analysis=None if dynamic_collector is None else dynamic_collector.summarize(),
        common_form_creation=None if common_creation_collector is None else common_creation_collector.summarize(),
    )
    return RunOutcome(
        report=report,
        scan_warnings=tuple(scan_warnings),
        prompt_chars=prompt_chars,
    )


def _process_form(
    entry: FormEntry,
    export_root: Path,
    index: FormScanIndex,
    options: RunOptions,
    resolution: ReferenceResolutionCollector | None = None,
    dynamic_collector: _DynamicAnalysisCollector | None = None,
    common_form_index: CommonFormIndex | None = None,
    common_creation_collector: _CommonCreationCollector | None = None,
) -> tuple[ObjectRunResult, int]:
    """Обработать одну форму и вернуть результат с длиной фрагмента."""
    object_id = _fallback_form_id(entry, export_root)

    try:
        # Не сохраняем дерево в FormScanIndex: на большой выгрузке одновременно
        # нужны лишь карточки и одна текущая структура.
        form_dir = _structure_directory(entry, export_root)
        parsed = parse_elem_json(form_dir, write_index=False) if form_dir.is_dir() else None
        if parsed is not None:
            entry.elem_sha256, entry.elem_failure = _structure_digest(parsed)
        context = _build_form_context(
            entry, export_root, type_resolver=index.resolve_reference_type,
            elem_result=parsed, include_dynamic_analysis=options.include_dynamic_analysis,
            common_form_index=common_form_index,
            common_form_max_depth=options.common_form_max_depth,
        )
    except Exception as exc:  # noqa: BLE001
        if dynamic_collector is not None:
            dynamic_collector.add(object_id, None)
        if common_creation_collector is not None:
            common_creation_collector.add(object_id, None)
        return (
            _object_result(
                object_id,
                RunObjectKind.FORM,
                RunObjectStatus.FAILED,
                stage=STAGE_BUILD_CONTEXT,
                reason_code=REASON_CONTEXT_BUILD_ERROR,
                error=exc,
            ),
            0,
        )

    if dynamic_collector is not None:
        dynamic_collector.add(object_id, getattr(context, "dynamic_analysis", None))
    if common_creation_collector is not None:
        common_creation_collector.add(object_id, context.common_form_creation)
    object_id = _context_form_id(context, object_id)
    if resolution is not None:
        resolution.add_attributes(getattr(context, "object_attributes", None))

    try:
        if options.representation == "legacy":
            fragment = to_llm_prompt_fragment(context, options.max_prompt_chars)
        else:
            fragment = to_llm_prompt_fragment(
                context, options.max_prompt_chars, representation=options.representation
            )
    except Exception as exc:  # noqa: BLE001
        return (
            _object_result(
                object_id,
                RunObjectKind.FORM,
                RunObjectStatus.FAILED,
                stage=STAGE_BUILD_CONTEXT,
                reason_code=REASON_PROMPT_BUILD_ERROR,
                error=exc,
            ),
            0,
        )

    fragment_chars = len(fragment)
    relative = context.metadata.get("form_path") if parsed is not None else None
    same_source = (
        isinstance(relative, str) and bool(relative)
        and (form_dir == export_root / relative or _resolved(form_dir) == _resolved(export_root / relative))
    )
    if parsed is not None and same_source:
        elem_index_ok, elem_reason_code = _index_status(parsed)
    else:
        elem_index_ok, elem_reason_code = _probe_elem_index(context, export_root)

    if not elem_index_ok:
        return (
            _object_result(
                object_id,
                RunObjectKind.FORM,
                RunObjectStatus.PARTIAL,
                stage=STAGE_PARSE_ELEM,
                reason_code=elem_reason_code,
            ),
            fragment_chars,
        )

    warning = _first_incomplete_warning(entry)
    if warning is not None:
        return (
            _object_result(
                object_id,
                RunObjectKind.FORM,
                RunObjectStatus.PARTIAL,
                stage=STAGE_SCAN,
                reason_code=_scan_reason_code(warning),
            ),
            fragment_chars,
        )

    analysis = getattr(context, 'dynamic_analysis', None)
    if options.include_dynamic_analysis and (analysis is None or analysis.status != 'complete'):
        status = 'failed' if analysis is None else analysis.status
        return (
            _object_result(object_id, RunObjectKind.FORM, RunObjectStatus.PARTIAL,
                           stage='dynamic_analysis', reason_code='dynamic_analysis_' + status),
            fragment_chars,
        )

    return (
        _object_result(object_id, RunObjectKind.FORM, RunObjectStatus.COMPLETE),
        fragment_chars,
    )


def _process_common_modules(
    export_root: Path,
    objects: list[ObjectRunResult],
) -> RunFatalError | None:
    """Обработать общие модули; вернуть фатальную ошибку обнаружения."""
    try:
        index = scan_common_modules(export_root)
    except Exception as exc:  # noqa: BLE001
        return _fatal_error(FATAL_COMMON_MODULES_FAILED, exc)

    for entry in index.modules:
        object_id = _common_module_object_id(entry.bsl_path)
        try:
            context = build_common_module_context(entry, export_root)
        except Exception as exc:  # noqa: BLE001
            objects.append(
                _object_result(
                    object_id,
                    RunObjectKind.COMMON_MODULE,
                    RunObjectStatus.FAILED,
                    stage=STAGE_COMMON_MODULES,
                    reason_code=REASON_COMMON_MODULE_CONTEXT_ERROR,
                    error=exc,
                )
            )
            continue

        status, reason_code = common_module_status(context.read_status)
        if status is RunObjectStatus.COMPLETE:
            objects.append(
                _object_result(object_id, RunObjectKind.COMMON_MODULE, status)
            )
            continue

        objects.append(
            _object_result(
                object_id,
                RunObjectKind.COMMON_MODULE,
                status,
                stage=STAGE_COMMON_MODULES,
                reason_code=_machine_code(
                    reason_code,
                    REASON_COMMON_MODULE_UNCLASSIFIED,
                ),
            )
        )

    return None


def _process_skd(
    export_root: Path,
    objects: list[ObjectRunResult],
) -> RunFatalError | None:
    """Обработать артефакты СКД; вернуть фатальную ошибку обнаружения.

    Порядковый номер позиции в ``SkdBatchResult.results`` позволяет
    не раскрывать путь к макету в отчёте.
    """
    try:
        batch = extract_all_skd_queries(export_root)
    except Exception as exc:  # noqa: BLE001
        return _fatal_error(FATAL_SKD_FAILED, exc)

    for position, result in enumerate(batch.results, start=1):
        object_id = f"skd_artifact_{position:03d}"
        status, reason_code = skd_status(
            skd_extracted=result.skd_extracted,
            status=result.status,
            has_warnings=bool(result.warnings),
        )
        if status is RunObjectStatus.COMPLETE:
            objects.append(
                _object_result(object_id, RunObjectKind.SKD_ARTIFACT, status)
            )
            continue

        objects.append(
            _object_result(
                object_id,
                RunObjectKind.SKD_ARTIFACT,
                status,
                stage=STAGE_SKD,
                reason_code=_machine_code(reason_code, REASON_SKD_UNCLASSIFIED),
            )
        )

    return None


def _module_scanners(
    groups: tuple[str, ...] | None = None,
) -> tuple[Callable[[Path], Iterable[ModuleEntry]], ...]:
    """Сканеры индекса модулей выбранных групп (issue #346).

    Собираются при вызове, чтобы их можно было подменить. Порядок
    фиксирован и не зависит от порядка ``groups``; ``None`` — все группы.
    """
    available: dict[str, Callable[[Path], Iterable[ModuleEntry]]] = {
        "configuration": scan_configuration_modules,
        "metadata": scan_metadata_object_modules,
        "record-sets": scan_record_set_modules,
        "commands": scan_command_modules,
        "value-managers": scan_value_manager_modules,
        "services": scan_service_modules,
    }
    selected = frozenset(MODULE_GROUPS if groups is None else groups)
    return tuple(available[name] for name in MODULE_GROUPS if name in selected)


def _process_module_index(
    export_root: Path,
    objects: list[ObjectRunResult],
    module_groups: tuple[str, ...] | None = None,
    *,
    mode: str = "config",
) -> tuple[RunFatalError | None, ModuleStatusTable | None]:
    """Обработать индекс BSL-модулей (issue #208).

    Записи всех сканеров собираются через :meth:`ModuleIndex.from_entries`:
    дубли ``module_id`` и ``relative_path`` между сканерами дают
    ``modules_failed``. Результаты добавляются в отчёт атомарно: при
    отказе любого сканера частичные записи не попадают, а возвращается
    фатальная ошибка. Таблица статусов возвращается только при успехе.
    В режиме ``mode="external"`` дополнительно работает сканер модулей
    объекта внешних обработок и отчётов (issue #351), вне ``module_groups``.
    """
    results: list[ObjectRunResult] = []
    try:
        entries: list[ModuleEntry] = []
        scanners = (
            _module_scanners()
            if module_groups is None
            else _module_scanners(module_groups)
        )
        for scanner in scanners:
            entries.extend(scanner(export_root))
        if mode == "external":
            entries.extend(scan_external_object_modules(export_root))
        entries = apply_extension(
            export_root,
            entries,
            include_extension_modules=(
                module_groups is None or "configuration" in module_groups
            ),
        )
        module_index = ModuleIndex.from_entries(entries)
        for entry in module_index:
            results.append(_module_result(entry))
    except Exception as exc:  # noqa: BLE001
        return _fatal_error(FATAL_MODULES_FAILED, exc), None

    objects.extend(results)
    return None, ModuleStatusTable.from_entries(module_index)


def _module_result(entry: ModuleEntry) -> ObjectRunResult:
    """Собрать результат одного BSL-модуля; идентификатор — относительный путь."""
    kind = module_object_kind(entry.module_kind)
    status, reason_code = module_read_status(entry.read_status)
    if status is RunObjectStatus.COMPLETE:
        return _object_result(entry.relative_path, kind, status)
    return _object_result(
        entry.relative_path,
        kind,
        status,
        stage=STAGE_MODULES,
        reason_code=_machine_code(reason_code, REASON_MODULE_UNCLASSIFIED),
    )


def _probe_elem_index(context: FormContext, export_root: Path) -> tuple[bool, str]:
    """Определить состояние elem-индекса формы.

    Резервный путь, когда структура не получена или путь из контекста
    отличается от источника разбора. Любая ошибка означает недоступный индекс.
    """
    relative = context.metadata.get("form_path")
    if not isinstance(relative, str) or not relative:
        return False, REASON_ELEM_INDEX_UNAVAILABLE

    form_dir = export_root / PurePosixPath(relative)
    if not form_dir.is_dir():
        return False, REASON_ELEM_INDEX_UNAVAILABLE

    try:
        result = parse_elem_json(form_dir, write_index=False)
    except Exception:  # noqa: BLE001
        return False, REASON_ELEM_INDEX_UNAVAILABLE

    return _index_status(result)


def _index_status(result: object) -> tuple[bool, str]:
    if bool(getattr(result, "elem_index_ok", False)):
        return True, ""

    return False, _elem_reason_code(result)


def _elem_reason_code(result: object) -> str:
    """Получить машинный код причины неиндексации."""
    reason = getattr(result, "unindexed_reason", None)
    if reason is None:
        return REASON_ELEM_INDEX_UNAVAILABLE
    try:
        code = unindexed_reason_code(reason)
    except Exception:  # noqa: BLE001
        return REASON_ELEM_INDEX_UNAVAILABLE
    return _machine_code(code, REASON_ELEM_INDEX_UNAVAILABLE)


def _scan_reason_code(warning: str) -> str:
    """Привести код предупреждения сканера к машинному виду отчёта.

    ``scan_forms`` публикует коды в верхнем регистре как часть отображаемого
    формата предупреждения, а отчёт требует нижний регистр. Нормализация
    выполняется только для кода, распознанного по whitelist сканера; текст
    предупреждения к нижнему регистру не приводится.
    """
    code = scan_warning_reason_code(warning)
    if code is None:
        return REASON_SCAN_WARNING_UNCLASSIFIED
    return _machine_code(code.lower(), REASON_SCAN_WARNING_UNCLASSIFIED)


def _machine_code(value: str | None, fallback: str) -> str:
    """Вернуть значение, только если это корректный машинный код."""
    if value is None:
        return fallback
    return value if _MACHINE_CODE_RE.fullmatch(value) else fallback


def _object_result(
    object_id: str,
    object_kind: RunObjectKind,
    status: RunObjectStatus,
    *,
    stage: str | None = None,
    reason_code: str | None = None,
    error: BaseException | None = None,
) -> ObjectRunResult:
    """Собрать результат объекта, не допуская отказа валидации отчёта.

    Если сообщение не проходит проверку безопасности, результат создаётся без
    сообщения: диагностическая подробность менее важна, чем целостность
    отчёта.
    """
    safe_id = _safe_object_id(object_id)
    message = _safe_message(error) if error is not None else None

    if message is not None:
        try:
            return ObjectRunResult(
                object=safe_id,
                object_kind=object_kind,
                status=status,
                stage=stage,
                reason_code=reason_code,
                message=message,
            )
        except RunReportValidationError:
            pass

    try:
        return ObjectRunResult(
            object=safe_id,
            object_kind=object_kind,
            status=status,
            stage=stage,
            reason_code=reason_code,
        )
    except RunReportValidationError:
        return ObjectRunResult(
            object=_UNKNOWN_OBJECT,
            object_kind=object_kind,
            status=status,
            stage=stage,
            reason_code=reason_code,
        )


def _fatal_error(reason_code: str, error: BaseException) -> RunFatalError:
    """Собрать управляемую фатальную ошибку прогона."""
    error_type = _error_type(error)
    message = _safe_message(error)

    if message is not None:
        try:
            return RunFatalError(
                reason_code=reason_code,
                error_type=error_type,
                message=message,
            )
        except RunReportValidationError:
            pass

    return RunFatalError(reason_code=reason_code, error_type=error_type)


def _error_type(error: BaseException) -> str:
    """Преобразовать имя класса исключения в машинный код."""
    name = _CAMEL_BOUNDARY_RE.sub("_", type(error).__name__).lower()
    normalized = _NON_CODE_CHARS_RE.sub("_", name).strip("_")
    return _machine_code(normalized, FATAL_ERROR_TYPE_FALLBACK)


def _safe_message(error: BaseException | None) -> str | None:
    """Свести санитизированный текст исключения к одной короткой строке."""
    if error is None:
        return None
    text = " ".join(sanitize_diagnostic(error).split())
    if not text:
        text = type(error).__name__
    trimmed = text[:_MESSAGE_LIMIT].strip()
    return trimmed or None


def _safe_object_id(value: str) -> str:
    """Привести идентификатор объекта к относительному posix-виду.

    Корневой префикс и разделители конкретной ОС удаляются, чтобы значение
    прошло проверку безопасности отчёта на любой целевой платформе.
    """
    text = " ".join(str(value).split())
    if not text:
        return _UNKNOWN_OBJECT

    pure = PureWindowsPath(text)
    if pure.anchor:
        pure = pure.relative_to(pure.anchor)

    parts = [part for part in pure.parts if part not in {".", ".."}]
    if not parts:
        return _UNKNOWN_OBJECT

    return PurePosixPath(*parts).as_posix()


def _common_module_object_id(bsl_path: object) -> str:
    """Идентификатор общего модуля без компонентов вне export root (issue #301).

    ``scan_common_modules`` хранит ``bsl_path`` относительно export root —
    такой путь используется как есть. Абсолютный путь в идентификатор не
    переносится: из него берётся только хвост доказанной раскладки
    ``CommonModule/<имя>/CommonModule.obj.bsl``. Если хвост раскладке не
    соответствует, возвращается ``unknown_object``: fail-closed важнее
    подробности. Разбор не зависит от разделителя текущей ОС.
    """
    text = str(bsl_path)
    if not (PurePosixPath(text).is_absolute() or PureWindowsPath(text).anchor):
        return _safe_object_id(Path(text).as_posix())
    segments = [segment for segment in re.split(r"[\\/]+", text) if segment]
    if (
        len(segments) >= 3
        and segments[-3] == _COMMON_MODULE_CONTAINER
        and segments[-1] == _COMMON_MODULE_BSL_NAME
    ):
        return _safe_object_id("/".join(segments[-3:]))
    return _UNKNOWN_OBJECT


def _fallback_form_id(entry: FormEntry, export_root: Path) -> str:
    """Построить идентификатор формы, когда контекст ещё не собран."""
    form_path = Path(entry.form_path)
    for base in (export_root, export_root.resolve()):
        for candidate in (form_path, _resolved(form_path)):
            try:
                return _safe_object_id(candidate.relative_to(base).as_posix())
            except ValueError:
                continue

    name = entry.form_name or form_path.name
    return _safe_object_id(name)


def _context_form_id(context: FormContext, fallback: str) -> str:
    """Взять идентификатор формы из метаданных контекста."""
    relative = context.metadata.get("form_path")
    if isinstance(relative, str) and relative:
        return _safe_object_id(relative)
    return fallback


def _resolved(path: Path) -> Path:
    """Вернуть разрешённый путь, не падая на недоступном пути."""
    try:
        return path.resolve()
    except OSError:
        return path


def _utc_now() -> str:
    """Текущее время UTC в формате отчёта."""
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    return f"{now.isoformat(timespec='microseconds')}Z"
