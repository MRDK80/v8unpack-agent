"""Pack screen columns of an ordinary table, independently of its data initialization."""

import zlib
from base64 import b64encode
from dataclasses import dataclass

from v8unpack.json_container_decoder import (  # type: ignore[import-untyped]
    JsonContainerDecoder,
)

from examples.ordinary_form_hello.contract_containers import localized
from examples.ordinary_form_hello.contract_field import field_record
from examples.ordinary_form_hello.create_from_scratch import quoted, wire

from .table_providers import ColumnProvider
from .type_patterns import Domain, wire_pattern

_INPUT_FIELD = "381ed624-9217-4e63-85db-c4c3cb87daae"
_NO_EDITOR = "00000000-0000-0000-0000-000000000000"
_EDITOR_STREAM = bytes.fromhex("0201534b6ff4888dc14ea0d5ebb6bda0a70d")
_LIST_COLUMN = "48a6ebc3-fcc8-4f8f-b399-459fb32aa46b"
_SECTION_COLUMN = "c2cf1953-2796-4fe2-b78c-ff84140b124e"
_NAMED_COLUMN = "737535a4-21e6-4971-8513-3e3173a9fedd"
_VALUE_LIST_COLUMN = "fbacf851-e6ff-4107-9e08-4302dda1d14d"


@dataclass(frozen=True)
class ScreenColumn:
    name: str
    title: str
    width: int
    pixel_width: str
    # String column names live outside the common record on ValueTable and ValueTree.
    selectors: tuple[str | tuple[str, ...], ...]
    value_type: Domain
    editor_type: Domain | None
    read_only: bool
    visible: bool
    enabled: bool
    system_column: bool


def _editor_configuration(style: list, pattern: list) -> list:
    config = field_record(style, [], "", "0", pattern)[2]
    text = JsonContainerDecoder().encode_object(wire(config))
    payload = text.replace("\n", "\r\n").encode("utf-8-sig")
    framed = len(payload).to_bytes(8, "little") + payload
    compressor = zlib.compressobj(wbits=-15)
    data = _EDITOR_STREAM + compressor.compress(framed) + compressor.flush()
    return [["#base64:" + b64encode(data).decode("ascii")], 0]


def _column_header(column: ScreenColumn, position: int, style: list) -> list:
    color = [3, 4, [0]]
    font = [6, 3, 0, 1]
    picture = [3, 0, [0], '""', -1, -1, 1, 0]
    flags = 0xC01800 | (int(column.visible) << 10) | (int(column.enabled) << 9) | (int(column.read_only) << 1)
    pattern = wire_pattern(column.value_type)
    header = [
        16, localized(column.title) if column.title else [1, 0], [1, 0], [1, 0],
        column.pixel_width, position, -1, -1, -1, flags, picture, picture, picture, 16, 16,
        "d2314b5d-8da4-4e0f-822b-45e7500eae09", color, color, color, color, color, color,
        font, font, font, 1, 0, 0, 4, 0, quoted(column.name), [""], column.width, 0,
        [1, 0], pattern, 0, 1,
    ]
    if column.editor_type is None:
        return [*header, _NO_EDITOR]
    return [*header, _INPUT_FIELD, _editor_configuration(style, wire_pattern(column.editor_type))]


def _column_record(column: ScreenColumn, position: int, provider: ColumnProvider, style: list) -> list:
    header = _column_header(column, position, style)
    if provider == "named":
        names = [quoted(selector) for selector in column.selectors]
        return [_NAMED_COLUMN, [8, [8, header, [-1], [-1], [-1]], *names, 0]]
    selectors = [list(selector) for selector in column.selectors]
    if provider == "valueList":
        return [_VALUE_LIST_COLUMN, [8, header, *selectors]]
    common = [8, header, *selectors]
    if provider == "section":
        return [_SECTION_COLUMN, [1, common, 0, 0]]
    return [_LIST_COLUMN, [4, common, int(column.system_column)]]


def set_static_columns(raw: list, columns: tuple[ScreenColumn, ...],
                       provider: ColumnProvider, style: list) -> None:
    raw[2][2][1][23] = [len(columns), *(
        _column_record(column, index, provider, style) for index, column in enumerate(columns)
    )]
