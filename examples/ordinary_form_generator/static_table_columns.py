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

from .bindings import ACCOUNTING_SUBCONTO_SELECTORS
from .events import set_editor_events
from .layout_records import check_box_record, select_field_record
from .selection_choices import ChoiceList
from .table_providers import ColumnProvider
from .type_patterns import Domain, wire_pattern

_ZERO_UUID = "00000000-0000-0000-0000-000000000000"
_REFERENCE_FORMAT = "8585207b-9ca7-425b-9385-e8fd67c4e148"
_ACCOUNT_FORMAT = "16ab4ef5-818b-4f8a-a958-51ed44e07bda"
_RECORDER_FORMAT = "11fe1b25-97c5-4d25-ab3f-8c9a5655122e"
_SUBCONTO_FORMAT = "30ee7b7c-8dac-4e20-b58e-e7f7742ae8d8"
_GROUP_SELECTION = {"items": 0, "groupsAndItems": 2}
COLUMN_EDITOR_ALIGNMENTS = {"left": 0, "auto": 4}
_EDITOR_STREAM = bytes.fromhex("0201534b6ff4888dc14ea0d5ebb6bda0a70d")
_LIST_COLUMN = "48a6ebc3-fcc8-4f8f-b399-459fb32aa46b"
_SECTION_COLUMN = "c2cf1953-2796-4fe2-b78c-ff84140b124e"
_NAMED_COLUMN = "737535a4-21e6-4971-8513-3e3173a9fedd"
_VALUE_LIST_COLUMN = "fbacf851-e6ff-4107-9e08-4302dda1d14d"
COLUMN_POSITIONS = {"newColumn": 0, "nextRow": 1, "sameColumn": 2}


@dataclass(frozen=True)
class ColumnInputFormat:
    kind: str
    group_selection: str | None = None

    def wire_record(self) -> list:
        recorder = [_RECORDER_FORMAT, [3, _ZERO_UUID]]
        if self.kind == "reference":
            assert self.group_selection is not None
            mode = _GROUP_SELECTION[self.group_selection]
            return [1, [_REFERENCE_FORMAT, [5, 0, mode, _ZERO_UUID, [1, 0]]]]
        if self.kind == "accountingAccount":
            return [1, [_ACCOUNT_FORMAT, [1, 0, _ZERO_UUID, [1, 0]]]]
        if self.kind == "recorder":
            return [1, recorder]
        assert self.kind == "subconto"
        return [3, [_REFERENCE_FORMAT, [5, 0, 2, _ZERO_UUID, [1, 0]]],
                [_SUBCONTO_FORMAT, [1, 1, _ZERO_UUID]], recorder]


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
    editor_input_format: ColumnInputFormat | None = None
    compact_editor_appearance: bool = False
    editor_auto_wrap: bool | None = None
    editor_alignment: str | None = None
    editor_appearance_position_22: int | None = None
    editor_appearance_position_32: int | None = None


def _compact_editor_appearance(config: list, kind: str) -> None:
    """Render the observed compact presentation records for column editors."""
    presentation = config[2][0] if kind == "field" else config[1][0]
    # The version-10 widget header uses the short font and system-color records.
    common = presentation[0][:13]
    common[0], common[4], common[6] = 10, [6, 3, 0, 1], [3, 3, [-22]]
    presentation[0] = common
    if kind == "checkBox":
        config[1] = [[common, 4, [1, 0], *presentation[3:6]], 1, 0, 0]
        return

    presentation[1] = 21
    for index in (28, 29):
        # The short picture records omit the final string.
        picture = presentation[index]
        presentation[index] = [3, *picture[1:8]]
    pattern = config[1]
    if len(pattern) == 2:
        atom = pattern[1]
        # Native compact text editors duplicate the declared length when there is no mask.
        if len(atom) == 3 and atom[0] == '"S"' and presentation[21] == '""':
            presentation[14] = atom[1]
    # Native compact editors for full Date (date and time) carry this flag.
    if pattern == ['"Pattern"', ['"D"']]:
        presentation[30] = 2
    del presentation[39:]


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
        if column.editor_auto_wrap is not None:
            raw[2][2][0][4] = int(column.editor_auto_wrap)
        if column.editor_alignment is not None:
            raw[2][2][0][17] = COLUMN_EDITOR_ALIGNMENTS[column.editor_alignment]
        if column.editor_appearance_position_22 is not None:
            raw[2][2][0][22] = column.editor_appearance_position_22
        if column.editor_appearance_position_32 is not None:
            raw[2][2][0][32] = column.editor_appearance_position_32
        if column.editor_input_format is not None:
            raw[2][3] = column.editor_input_format.wire_record()
            data_selector = column.selectors[0]
            if (column.compact_editor_appearance and column.editor_input_format.kind == "subconto"
                    and len(column.editor_type) > 1
                    and all(item.kind == "reference" for item in column.editor_type)
                    and isinstance(data_selector, tuple) and len(data_selector) == 2
                    and data_selector[1] in ACCOUNTING_SUBCONTO_SELECTORS.values()):
                # The native compact editor uses 10 for this compound-reference selector.
                raw[2][2][0][14] = 10
    if column.compact_editor_appearance:
        _compact_editor_appearance(raw[2], column.editor_kind)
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
        return [*header, _ZERO_UUID]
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
