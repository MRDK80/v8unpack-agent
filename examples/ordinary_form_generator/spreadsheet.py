"""Read a standalone spreadsheet document to populate a TableField."""
from pathlib import Path

from v8unpack.json_container_decoder import (  # type: ignore[import-untyped]
    JsonContainerDecoder,
)

from examples.ordinary_form_hello.create_from_scratch import quoted

from .widgets import empty_spreadsheet


def read_document(value, directory: Path, path: str) -> list:
    if isinstance(value, dict) and set(value) == {"grid"} and isinstance(value["grid"], dict):
        return _grid(value["grid"], path + ".grid")
    if not isinstance(value, dict) or set(value) != {"file"}:
        raise ValueError(f"{path}: expected a spreadsheet document file or grid")
    name = value["file"]
    if not isinstance(name, str) or not name or name in {".", ".."} or any(c in name for c in "/\\:\0"):
        raise ValueError(f"{path}.file: expected a filename alongside the description")
    with (directory / name).open(encoding="utf-8-sig", newline="") as stream:
        try:
            records = JsonContainerDecoder().decode_file(stream)
        except Exception as error:
            raise ValueError(f"{path}.file: invalid serialized spreadsheet document") from error
    value_header = ['"#"', "e603103e-a318-4edc-a014-b1c6cf94d49f"]
    if (len(records) != 1 or not isinstance(records[0], list) or len(records[0]) != 3
            or records[0][:2] != value_header or not isinstance(records[0][2], list) or not records[0][2]):
        raise ValueError(f"{path}.file: expected a standalone SpreadsheetDocument value")
    return records[0][2]


def _grid_formats(sizes, unit: int, code: int, formats: dict, path: str) -> dict[int, int]:
    if not isinstance(sizes, list):
        raise TypeError(f"{path}: expected an array of sizes or null")
    indices = {}
    for i, size in enumerate(sizes):
        if size is None:
            continue
        if type(size) not in (int, float) or size < 0:
            raise ValueError(f"{path}[{i}]: expected a nonnegative size")
        scaled = size * unit
        if isinstance(scaled, float) and not scaled.is_integer():
            raise ValueError(f"{path}[{i}]: expected a finite size in increments of 1/{unit}")
        key = (code, int(scaled))
        indices[i] = formats.setdefault(key, len(formats) + 1)
    return indices


def _grid(value: dict, path: str) -> list:
    if value.keys() - {"rowHeights", "columnWidths", "defaultColumnWidth", "cells", "language"}:
        raise ValueError(f"{path}: unsupported grid property")
    if "defaultColumnWidth" in value and value["defaultColumnWidth"] != "auto":
        raise ValueError(f"{path}.defaultColumnWidth: expected auto")
    language = value.get("language", "ru")
    if not isinstance(language, str) or not language or "\0" in language:
        raise ValueError(f"{path}.language: expected a language identifier")
    lang = quoted(language)
    formats: dict[tuple[int, int], int] = {}
    rows = _grid_formats(value.get("rowHeights", []), 4, 64, formats, path + ".rowHeights")
    cols = _grid_formats(value.get("columnWidths", []), 8, 128, formats, path + ".columnWidths")
    cells = value.get("cells", [])
    if not isinstance(cells, list):
        raise TypeError(f"{path}.cells: expected an array")
    by_row: dict[int, dict[int, str]] = {}
    for n, cell in enumerate(cells):
        if not isinstance(cell, dict) or cell.keys() != {"row", "column", "text"}:
            raise ValueError(f"{path}.cells[{n}]: expected row, column and text")
        r, c, text = cell["row"], cell["column"], cell["text"]
        if type(r) is not int or r < 0 or type(c) is not int or c < 0 or not isinstance(text, str) or "\0" in text:
            raise ValueError(f"{path}.cells[{n}]: expected zero-based cell indices and text")
        row = by_row.setdefault(r, {})
        if c in row:
            raise ValueError(f"{path}.cells[{n}]: duplicate cell")
        row[c] = text
    row_numbers = sorted(rows.keys() | by_row.keys())
    row_records: list = [len(row_numbers)]
    last_column = max(cols, default=-1)
    for r in row_numbers:
        contents = by_row.get(r, {})
        row_records.extend([r, rows.get(r, 0), len(contents)])
        for c, text in sorted(contents.items()):
            row_records.extend([c, [16, 0, [1, 1, [lang, quoted(text)]], 0]])
            last_column = max(last_column, c)
    doc = empty_spreadsheet()
    doc[3] = [lang, lang, 1, 1, lang, lang, lang, 1]
    if "defaultColumnWidth" in value:
        doc[4] = [0]
    # Version 8 spreadsheet layout: format definitions, sparse columns, then rows.
    doc[43:44] = [len(formats), *[list(key) for key in formats]]
    doc[17] = max(row_numbers, default=-1) + 1
    doc[16] = [last_column + 1, 0, doc[16][2], len(cols), *[part for pair in cols.items() for part in pair]]
    doc[15:16] = row_records
    return doc
