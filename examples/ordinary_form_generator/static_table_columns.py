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

from .events import set_editor_events
from .layout_records import check_box_record, select_field_record
from .selection_choices import ChoiceList
from .table_providers import ColumnProvider
from .type_patterns import Domain, wire_pattern

_NO_EDITOR = "00000000-0000-0000-0000-000000000000"
_EDITOR_STREAM = bytes.fromhex("0201534b6ff4888dc14ea0d5ebb6bda0a70d")
_LIST_COLUMN = "48a6ebc3-fcc8-4f8f-b399-459fb32aa46b"
_SECTION_COLUMN = "c2cf1953-2796-4fe2-b78c-ff84140b124e"
_NAMED_COLUMN = "737535a4-21e6-4971-8513-3e3173a9fedd"
_VALUE_LIST_COLUMN = "fbacf851-e6ff-4107-9e08-4302dda1d14d"
COLUMN_POSITIONS = {"newColumn": 0, "nextRow": 1, "sameColumn": 2}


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
    editor_kind: str = "field"
    editor_choices: ChoiceList | None = None
    editor_events: tuple[tuple[str, str], ...] = ()
    show_hierarchy: bool = False
    row_pictures: list | None = None
    check_mark_style: int = 1
    position: int = 0
    editor_mask: str = ""
    editor_choice_button: bool | None = None
    editor_clear_button: bool | None = None
    editor_open_button: bool | None = None


def _column_editor(column: ScreenColumn, style: list) -> tuple[str, list]:
    if column.editor_kind == "checkBox":
        raw = check_box_record(style, [], "", "0", "")
    elif column.editor_kind == "selectField":
        raw = select_field_record(style, [], "", "0", column.editor_choices)
    else:
        assert column.editor_type is not None
        raw = field_record(
            style, [], "", "0", wire_pattern(column.editor_type), mask=column.editor_mask,
            choice_button=column.editor_choice_button, clear_button=column.editor_clear_button,
            open_button=column.editor_open_button,
        )
    if column.editor_events:
        set_editor_events(raw, column.editor_kind, column.editor_events)
    return raw[0], raw[2]


def _editor_configuration(config: list) -> list:
    text = JsonContainerDecoder().encode_object(wire(config))
    payload = text.replace("\n", "\r\n").encode("utf-8-sig")
    framed = len(payload).to_bytes(8, "little") + payload
    compressor = zlib.compressobj(wbits=-15)
    data = _EDITOR_STREAM + compressor.compress(framed) + compressor.flush()
    return [["#base64:" + b64encode(data).decode("ascii")], 0]


def _column_header(column: ScreenColumn, index: int, style: list, initial_column: str | None) -> list:
    color = [3, 4, [0]]
    font = [6, 3, 0, 1]
    picture = [3, 0, [0], '""', -1, -1, 1, 0]
    flags = (0xC01800 | (int(column.visible) << 10) | (int(column.enabled) << 9)
             | (int(column.read_only) << 1) | int(column.show_hierarchy)
             | (0x2000 if column.name == initial_column else 0))
    pattern = wire_pattern(column.value_type)
    header = [
        16, localized(column.title) if column.title else [1, 0], [1, 0], [1, 0],
        column.pixel_width, index, -1, -1, -1, flags, picture, column.row_pictures or picture, picture, 16, 16,
        "d2314b5d-8da4-4e0f-822b-45e7500eae09", color, color, color, color, color, color,
        font, font, font, column.check_mark_style, column.position, 0, 4, 0, quoted(column.name), [""], column.width, 0,
        [1, 0], pattern, 0, 1,
    ]
    if column.editor_type is None:
        return [*header, _NO_EDITOR]
    editor_class, config = _column_editor(column, style)
    return [*header, editor_class, _editor_configuration(config)]


def _column_record(column: ScreenColumn, index: int, provider: ColumnProvider, style: list,
                   initial_column: str | None) -> list:
    header = _column_header(column, index, style, initial_column)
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
                       provider: ColumnProvider, style: list, *, initial_column: str | None = None) -> None:
    raw[2][2][1][23] = [len(columns), *(
        _column_record(column, index, provider, style, initial_column)
        for index, column in enumerate(columns)
    )]
