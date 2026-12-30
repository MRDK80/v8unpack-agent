"""Извлечение запросов СКД из распакованного .erf-файла.

Второй шаг двухэтапной схемы обработки внешних отчётов::

    my_report.erf
      └─► v8unpack.extract() → текстовый слой (BSL виден)
           └─► skd_extractor.extract_skd_queries() → skd_queries.json

При ``skd_extracted=False`` причину показывает ``SkdResult.status`` (issue #287).
Возможны схема без запроса, макет другого вида, ошибка чтения, разбора
или публикации. При отказе записи извлечённые данные остаются в памяти.

Запросы извлекаются из элементов схемы, с учётом вложенных наборов.
Ошибка СКД-шага не влияет на ``extraction_ok`` основного артефакта.
"""
from __future__ import annotations

import json
import os
import struct
import tempfile
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path
from xml.etree import ElementTree as ET

from v8unpack_agent._safe_paths import sanitize_diagnostic

# ---------------------------------------------------------------------------
# Константы
# ---------------------------------------------------------------------------

_TEMPLATE_BIN = "Template.bin"

_UTF8_BOM = b"\xef\xbb\xbf"

_SKD_QUERIES_JSON = "skd_queries.json"

# Машинные статусы результата (issue #287)
STATUS_QUERY_EXTRACTED = "query_extracted"
STATUS_SCHEMA_WITHOUT_QUERY = "schema_without_query"
STATUS_SCHEMA_WITHOUT_DATASETS = "schema_without_datasets"
STATUS_NOT_SCHEMA = "not_schema"
STATUS_ERROR = "error"

_SCHEMA_ROOTS = {"schemafile", "datacompositionschema", "schema"}
_SCHEMA_NS = "http://v8.1c.ru/8.1/data-composition-system/schema"
_XSI_TYPE = "{http://www.w3.org/2001/XMLSchema-instance}type"


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


@dataclass
class SkdResult:
    """Результат попытки извлечения запросов СКД.

    Attributes
    ----------
    skd_extracted:
        ``True`` — извлечён запрос и при включённой записи он сохранён.
    datasets:
        Список словарей ``{"name": str, "query": str}``. Сохраняется при ошибке записи.
    warnings:
        Диагностические сообщения (неполнота, отсутствие файла и т.п.).
    status:
        Машинный статус (issue #287): ``query_extracted``,
        ``schema_without_query`` (валидная СКД, наборы без текста запроса,
        например из объекта), ``schema_without_datasets``, ``not_schema``
        (макет другого вида) или ``error`` (доказанный сбой либо
        нераспознанный случай). Если не задан — выводится из
        ``skd_extracted``.
    template_path:
        Путь к разобранному ``Template.bin`` (``None``, если файл не найден).
    """

    skd_extracted: bool
    datasets: list[dict] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    status: str = ""
    template_path: str | None = None

    def __post_init__(self) -> None:
        if not self.status:
            self.status = STATUS_QUERY_EXTRACTED if self.skd_extracted else STATUS_ERROR

    def _set_status(
        self, status: str, warning: str | None = None, *, datasets: list[dict] | None = None,
    ) -> SkdResult:
        """При отказе публикации сохранить извлечённые данные и прежнюю диагностику."""
        self.status = status
        self.skd_extracted = status == STATUS_QUERY_EXTRACTED
        if warning is not None:
            self.warnings.append(warning)
        if datasets is not None:
            self.datasets = datasets
        return self


@dataclass
class SkdBatchResult:
    skd_extracted: bool
    results: list[SkdResult]
    warnings: list[str] = field(default_factory=list)


def extract_all_skd_queries(
    unpacked_root: str | Path,
    *,
    write_json: bool = True,
) -> SkdBatchResult:
    """Разобрать все ``Template.bin`` под корнем.

    ``write_json=True`` (по умолчанию) пишет ``skd_queries.json`` в корень
    каждого объекта. ``write_json=False`` не создаёт и не изменяет файлов:
    результат доступен только в ``SkdBatchResult`` (issue #335).
    """
    unpacked_root = Path(unpacked_root)
    warnings: list[str] = []
    results: list[SkdResult] = []

    template_paths = sorted(unpacked_root.rglob("Template.bin"))

    if not template_paths:
        warnings.append(sanitize_diagnostic(f"Template.bin не найден в {unpacked_root}"))

    # Каждый Template.bin разбирается сам (issue #287): объект может содержать
    # несколько макетов. skd_queries.json пишется один на корень объекта и
    # объединяет запросы всех его макетов.
    groups: dict[Path, list[SkdResult]] = {}
    for template_path in template_paths:
        report_root = unpacked_root / _guess_report_root(template_path.relative_to(unpacked_root))
        result = _extract_template(template_path)
        groups.setdefault(report_root, []).append(result)
        results.append(result)

    if write_json:
        # После удаления последнего макета его каталог больше не попадёт в groups.
        for previous in sorted(unpacked_root.rglob(_SKD_QUERIES_JSON)):
            owner = previous.parent
            if owner == unpacked_root or owner.parent.name == "Report" or (owner / "Template").is_dir():
                groups.setdefault(owner, [])

    for report_root, group in groups.items():
        if write_json:
            error = _publish_datasets(report_root, group)
            if error and not group:
                # У ошибки удаления больше нет исходного Template.bin для отчёта.
                results.append(SkdResult(False, warnings=[error]))
                warnings.append(sanitize_diagnostic(f"{report_root}: {error}"))
        for r in group:
            if not r.skd_extracted:
                warnings.extend(sanitize_diagnostic(f"{report_root}: {w}") for w in r.warnings)

    return SkdBatchResult(
        skd_extracted=any(r.skd_extracted for r in results),
        results=results,
        warnings=warnings,
    )


def _guess_report_root(template_path: Path) -> Path:
    # Конвенция: Report/<Имя>/Template/<ИмяСКД>/Template.bin
    parts = template_path.parts
    if "Report" in parts:
        i = parts.index("Report")
        if len(parts) > i + 2:
            return Path(*parts[: i + 2])
    # Fallback: <Имя>/Template/<СКД>/Template.bin → корень на 3 уровня выше
    # parents[0] = <СКД>/, parents[1] = Template/, parents[2] = <Имя>/
    if len(template_path.parents) >= 3:
        return template_path.parents[2]
    return template_path.parent


def extract_skd_queries(
    unpacked_root: str | Path,
    *,
    write_json: bool = True,
) -> SkdResult:
    """Извлечь запросы СКД из распакованного .erf.

    Parameters
    ----------
    unpacked_root:
        Корень директории, в которую был распакован .erf-файл.
        Принимает как ``str``, так и ``pathlib.Path``.
    write_json:
        ``True`` (по умолчанию) — записать ``skd_queries.json`` в
        ``unpacked_root``; ``False`` — ничего не записывать (issue #335).

    Returns
    -------
    SkdResult
        Всегда возвращает результат (не бросает исключений).
        При любой ошибке ``skd_extracted=False``, детали — в ``warnings``.
    """
    unpacked_root = Path(unpacked_root)

    try:
        template_path = _find_template_bin(unpacked_root)
    except _TemplateNotFoundError as exc:
        result = SkdResult(False, warnings=[sanitize_diagnostic(exc)])
    else:
        result = _extract_template(template_path)
    if write_json:
        _publish_datasets(unpacked_root, [result])
    return result


def _is_generated_output(path: Path) -> bool:
    """Проверить формат записи экстрактора, включая переносы строк Windows."""
    if not path.is_file():
        return False
    try:
        text = path.read_text(encoding="utf-8")
        rows = json.loads(text)
    except (ValueError, RecursionError):
        return False
    return (
        isinstance(rows, list) and bool(rows)
        and all(
            isinstance(row, dict) and list(row) == ["name", "query"]
            and isinstance(row["name"], str) and isinstance(row["query"], str)
            for row in rows
        )
        and text == json.dumps(rows, ensure_ascii=False, indent=2)
    )


def _publish_datasets(root: Path, group: list[SkdResult]) -> str | None:
    """Заменить результат объекта только данными текущего прохода."""
    datasets = [row for result in group if result.skd_extracted for row in result.datasets]
    target = root / _SKD_QUERIES_JSON
    try:
        if not datasets:
            if not target.is_symlink() and _is_generated_output(target):
                target.unlink()
            return None
        if target.is_symlink() or (target.exists() and not _is_generated_output(target)):
            raise FileExistsError(_SKD_QUERIES_JSON)

        with tempfile.TemporaryDirectory(dir=root) as work:
            staged = Path(work) / _SKD_QUERIES_JSON
            with staged.open("w", encoding="utf-8", newline="\n") as stream:
                json.dump(datasets, stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(staged, target)
    except OSError as exc:
        message = f"Не удалось обновить {_SKD_QUERIES_JSON} ({type(exc).__name__})."
        for result in group:
            if result.skd_extracted or not datasets:
                result._set_status(STATUS_ERROR, message)
        return message
    return None


def _extract_template(template_path: Path) -> SkdResult:
    """Разобрать один Template.bin без записи на диск и классифицировать."""
    result = SkdResult(False, template_path=str(template_path))
    try:
        xml_text = _read_xml_from_v8_container(template_path, result.warnings)
    except Exception as exc:  # noqa: BLE001
        return result._set_status(
            STATUS_ERROR, f"Не удалось прочитать {template_path.name}: {sanitize_diagnostic(exc)}"
        )

    if xml_text is None:
        return result._set_status(STATUS_ERROR)

    if xml_text.lstrip().startswith("{"):
        return result._set_status(STATUS_NOT_SCHEMA, "Макет другого вида (не СКД).")

    try:
        root = ET.fromstring(xml_text)
        if _tag(root) not in _SCHEMA_ROOTS:
            return result._set_status(STATUS_NOT_SCHEMA, "Корень XML не относится к СКД.")
        sets = list(_data_sets(root))
        datasets = _extract_datasets(sets)
    except (ET.ParseError, ValueError, RecursionError):
        return result._set_status(
            STATUS_ERROR, "Некорректная схема СКД: проверьте XML, уникальность имени и запроса внутри набора."
        )
    if datasets:
        return result._set_status(STATUS_QUERY_EXTRACTED, datasets=datasets)
    if not sets:
        return result._set_status(STATUS_SCHEMA_WITHOUT_DATASETS, "Наборы данных СКД не найдены.")
    return result._set_status(STATUS_SCHEMA_WITHOUT_QUERY, "СКД без текстового запроса.")


def _tag(node: ET.Element) -> str:
    namespace, _, local = node.tag.rpartition("}")
    if namespace and namespace != "{" + _SCHEMA_NS:
        return ""
    return local.casefold()


def _data_sets(parent: ET.Element) -> Iterator[ET.Element]:
    """Обход только контейнеров схемы, без настроек, полей и описаний."""
    owner = _tag(parent)
    for child in parent:
        tag = _tag(child)
        if tag == "dataset" or (
            tag == "item" and owner in ("dataset", "item")
            and parent.get(_XSI_TYPE, "").split(":")[-1] == "DataSetUnion"
        ):
            yield child
            yield from _data_sets(child)
        elif (owner == "schemafile" and tag == "datacompositionschema") or (
            owner == "nestedschema" and tag == "schema"
        ) or (owner in _SCHEMA_ROOTS and tag in ("datasets", "nestedschema")):
            yield from _data_sets(child)


def _dataset_name(node: ET.Element) -> str:
    names = [value for key, value in node.attrib.items() if key.casefold() in ("name", "имя")]
    for child in node:
        if _tag(child) == "name":
            if len(child):
                raise ValueError("unexpected markup in dataset name")
            names.append(child.text or "")
    if len(names) != 1 or not names[0].strip():
        raise ValueError("missing or ambiguous dataset name")
    return names[0]


def _extract_datasets(sets: list[ET.Element]) -> list[dict]:
    datasets: list[dict] = []
    for node in sets:
        queries = [child for child in node if _tag(child) == "query"]
        if not queries:
            continue
        if len(queries) != 1 or len(queries[0]):
            raise ValueError("ambiguous query")
        query = queries[0].text or ""
        if not query.strip():
            raise ValueError("empty query")
        name = _dataset_name(node)
        datasets.append({"name": name, "query": query})
    return datasets


# ---------------------------------------------------------------------------
# Внутренние функции
# ---------------------------------------------------------------------------


class _TemplateNotFoundError(FileNotFoundError):
    pass


def _find_template_bin(unpacked_root: Path) -> Path:
    """Рекурсивно найти Template.bin в распакованной директории."""
    if not unpacked_root.is_dir():
        raise _TemplateNotFoundError(
            f"Директория не существует или не является директорией: {unpacked_root}"
        )

    candidates = sorted(unpacked_root.rglob(_TEMPLATE_BIN))
    if not candidates:
        raise _TemplateNotFoundError(
            f"{_TEMPLATE_BIN} не найден в {unpacked_root}"
        )

    return candidates[0]


def _schema_bytes(raw: bytes) -> bytes:
    """Выделить одну схему. Длины секций включают BOM и заданы в байтах."""
    if len(raw) >= 8 and raw[:4] == bytes(4):
        count = struct.unpack_from("<I", raw, 4)[0]
        if count and not raw.startswith((_UTF8_BOM, b"<?xml"), 8):
            start = 8 + 8 * (count + 1)
            if start > len(raw):
                raise ValueError("truncated section header")
            # У старых одночастных выгрузок вместо таблицы длин стоят нули.
            if any(raw[8:start]):
                return _framed_schema(raw, start)

    # Одночастный XML без таблицы длин, в том числе старый заголовок 8 байт.
    bom = raw.find(_UTF8_BOM)
    declaration = raw.find(b"<?xml")
    if declaration >= 0 and (bom < 0 or declaration < bom):
        return raw[declaration:]
    if bom >= 0:
        return raw[bom + len(_UTF8_BOM):]
    raise ValueError("missing schema")


def _framed_schema(raw: bytes, start: int) -> bytes:
    # После схемы и настроек следует секция без собственного поля длины.
    offset = start
    for (size,) in struct.iter_unpack("<Q", raw[8:start]):
        if size <= len(_UTF8_BOM) or not raw.startswith(_UTF8_BOM, offset):
            raise ValueError("invalid section")
        offset += size
        if offset >= len(raw):
            raise ValueError("truncated section")
    if not raw.startswith(_UTF8_BOM, offset) or offset + len(_UTF8_BOM) >= len(raw):
        raise ValueError("missing trailing section")
    schema_size = struct.unpack_from("<Q", raw, 8)[0]
    return raw[start + len(_UTF8_BOM):start + schema_size]


def _read_xml_from_v8_container(path: Path, warnings: list[str]) -> str | None:
    try:
        return _schema_bytes(path.read_bytes()).decode("utf-8")
    except ValueError:
        warnings.append("Не удалось выделить секцию схемы UTF-8 в Template.bin.")
        return None
