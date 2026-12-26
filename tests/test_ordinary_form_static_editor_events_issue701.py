"""Preserve actions inside all three static screen-column editor classes."""

import json
import zlib
from base64 import b64decode
from dataclasses import replace
from io import StringIO

import pytest
from v8unpack.json_container_decoder import JsonContainerDecoder

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.static_table_columns import (
    ColumnInputFormat,
    ScreenColumn,
    _column_editor,
)
from examples.ordinary_form_generator.type_patterns import ValueType
from examples.ordinary_form_hello.create_from_scratch import appearance

_MODULE = """// @DeclaredTables
Процедура Change(Элемент)
КонецПроцедуры
Процедура Pick(Элемент)
КонецПроцедуры
Процедура Legacy(Элемент)
КонецПроцедуры
InitializeDeclaredTables();
"""


def _source(folder, static_columns, module=_MODULE):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Grid", "size": [500, 180], "module": "module.bsl",
        "attributes": [{"name": "Rows", "type": "valueTable"}],
        "pages": [{"name": "Main", "title": "", "controls": [{
            "kind": "table", "name": "Grid", "attribute": "Rows", "rect": [10, 10, 490, 170],
            "columns": [
                {"name": "Key", "title": "Key", "type": "string", "onChange": "Legacy"},
                {"name": "Flag", "title": "Flag", "type": "boolean"},
                {"name": "Variant", "title": "Variant", "type": "string"},
            ],
            "staticColumns": static_columns,
        }]}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text(module, encoding="utf-8")
    return source


def _column(name, data, **extra):
    return {"name": name, "title": name, "width": 20, "data": data, **extra}


def _unpack(artifact):
    form = artifact.parent / "repeat/Form/MainForm"
    grid = json.loads((form / "Form.elem.json").read_bytes())["data"]["Main/Grid"]["raw"]
    return grid[2][2][1][23][1:], (form / "Form.obj.bsl").read_text(encoding="utf-8-sig")


def _editor_config(record):
    header = record[1][1][1]
    compressed = b64decode(header[39][0][0].removeprefix("#base64:"))
    framed = zlib.decompress(compressed[18:], -15)
    assert int.from_bytes(framed[:8], "little") == len(framed) - 8
    config, = JsonContainerDecoder().decode_file(StringIO(framed[8:].decode("utf-8-sig")))
    return header[38], config


def _editor(record, slot):
    editor_class, config = _editor_config(record)
    count, *actions = config[slot]
    assert int(count) == len(actions)
    return editor_class, [(ordinal, name[1]) for ordinal, _, name in actions]


def test_static_editor_actions_preserve_classes_ordinals_and_fallback(tmp_path):
    field_events = {
        "onChange": "Change", "onBeginChoiceFromList": "Pick", "onBeginChoice": "Pick",
        "onClear": "Pick", "onAdjust": "Pick", "onOpen": "Pick", "onChoice": "Pick",
        "onEndTextInput": "Pick", "onAutoCompleteText": "Pick",
    }
    selection_events = {
        "onChange": "Change", "onBeginChoiceFromList": "Pick", "onClear": "Pick",
        "onOpen": "Pick", "onChoice": "Pick",
    }
    columns = [
        _column("Text", "Key", events=field_events),
        _column("Check", "Flag", editorKind="checkBox", valueType="boolean",
                events={"onChange": "Change"}),
        _column("Selection", "Variant", editorKind="selectField", valueType="string",
                editorChoices={"items": [{"value": "A", "presentation": "A"}]}, events=selection_events),
        _column("Legacy", "Key"),
    ]
    records, module = _unpack(generate(_source(tmp_path, columns), tmp_path / "out"))
    assert [record[0] for record in records] == ["737535a4-21e6-4971-8513-3e3173a9fedd"] * 4
    assert [_editor(record, slot)[0] for record, slot in zip(records, (4, 2, 2, 4), strict=True)] == [
        "381ed624-9217-4e63-85db-c4c3cb87daae",
        "35af3d93-d7c7-4a2e-a8eb-bac87a1a3f26",
        "64483e7f-3833-48e2-8c75-2c31aac49f6e",
        "381ed624-9217-4e63-85db-c4c3cb87daae",
    ]
    assert [_editor(record, slot)[1] for record, slot in zip(records, (4, 2, 2, 4), strict=True)] == [
        [(code, '"Change"' if index == 0 else '"Pick"') for index, code in enumerate(
            ("2147483647", "1", "2", "3", "4", "5", "7", "10", "11"))],
        [("2147483647", '"Change"')],
        [(code, '"Change"' if index == 0 else '"Pick"') for index, code in enumerate(
            ("2147483647", "1", "3", "5", "7"))],
        [],
    ]
    assert 'Колонки["Text"].ЭлементУправления.УстановитьДействие' not in module
    assert 'Колонки["Legacy"].ЭлементУправления.УстановитьДействие' in module
    assert 'Новый Действие("Legacy")' in module


@pytest.mark.parametrize(("options", "message"), [
    ({"editorType": None, "events": {"onChange": "Change"}}, "requires an editor"),
    ({"editorKind": "checkBox", "events": {"onOpen": "Change"}}, "unsupported keys: onOpen"),
    ({"events": {"onChange": "Missing"}}, "missing from BSL module"),
])
def test_invalid_static_editor_events_are_rejected(tmp_path, options, message):
    source = _source(tmp_path, [_column("Text", "Key", **options)])
    with pytest.raises(ValueError, match=message):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_column_editor_mask_roundtrips_in_style_and_input_format(tmp_path):
    column = _column("Text", "Key", editorMask="@@@.@@.@")
    records, _ = _unpack(generate(_source(tmp_path, [column]), tmp_path / "out"))
    _, config = _editor_config(records[0])
    assert config[2][0][21] == config[3][1][1][4] == '"@@@.@@.@"'


@pytest.mark.parametrize("editor", [{"editorType": None}, {"editorKind": "checkBox"}, {"editorMask": 123}])
def test_column_editor_mask_rejects_incompatible_values(tmp_path, editor):
    column = _column("Text", "Key", **({"editorMask": "@@@"} | editor))
    with pytest.raises(ValueError, match=r"\.editorMask:"):
        generate(_source(tmp_path, [column]), tmp_path / "out")


def test_column_editor_buttons_roundtrip(tmp_path):
    column = _column("Text", "Key", editorButtons={
        "choiceButton": True, "clearButton": True, "openButton": False,
    })
    records, _ = _unpack(generate(_source(tmp_path, [column]), tmp_path / "out"))
    _, config = _editor_config(records[0])
    style = config[2][0]
    assert [style[index] for index in (7, 8, 10)] == ["1", "1", "0"]


@pytest.mark.parametrize("editor", [
    {"editorKind": "checkBox"},
    {"editorType": None},
    {"editorButtons": {"choiceButton": 1}},
])
def test_column_editor_buttons_reject_incompatible_settings(tmp_path, editor):
    options = {"editorButtons": {"choiceButton": True}} | editor
    with pytest.raises(ValueError, match=r"\.editorButtons"):
        generate(_source(tmp_path, [_column("Text", "Key", **options)]), tmp_path / "out")


def test_column_editor_input_format_roundtrips(tmp_path):
    catalog = tmp_path / "Catalogs" / "Sample.xml"
    catalog.parent.mkdir()
    catalog.write_text(
        "<MetaDataObject><Catalog><InternalInfo>"
        "<GeneratedType name='CatalogRef.Sample'><TypeId>11111111-1111-4111-8111-111111111111</TypeId>"
        "</GeneratedType></InternalInfo><Properties><Name>Sample</Name></Properties>"
        "</Catalog></MetaDataObject>", encoding="utf-8",
    )
    reference = {"kind": "reference", "name": "CatalogRef.Sample"}
    columns = [
        _column("Items", "Key", editorType=reference,
                editorInputFormat={"kind": "reference", "groupSelection": "items"}),
        _column("Groups", "Key", editorType=reference,
                editorInputFormat={"kind": "reference", "groupSelection": "groupsAndItems"}),
        _column("Account", "Key", editorType=reference, editorInputFormat={"kind": "accountingAccount"}),
        _column("Recorder", "Key", editorType=reference, editorInputFormat={"kind": "recorder"}),
        _column("Subconto", "Key", editorType=reference, editorInputFormat={"kind": "subconto"}),
    ]
    source = _source(tmp_path, columns)
    records, _ = _unpack(generate(source, tmp_path / "out", tmp_path))
    formats = [_editor_config(record)[1][3] for record in records]
    assert [entry[0] for entry in formats] == ["1", "1", "1", "1", "3"]
    assert formats[0][1][1][2] == "0"
    assert formats[1][1][1][2] == "2"
    assert [entry[1][0] for entry in formats] == [
        "8585207b-9ca7-425b-9385-e8fd67c4e148", "8585207b-9ca7-425b-9385-e8fd67c4e148",
        "16ab4ef5-818b-4f8a-a958-51ed44e07bda", "11fe1b25-97c5-4d25-ab3f-8c9a5655122e",
        "8585207b-9ca7-425b-9385-e8fd67c4e148",
    ]
    assert formats[4][1] == formats[1][1]
    assert formats[4][2][0] == "30ee7b7c-8dac-4e20-b58e-e7f7742ae8d8"
    assert formats[4][3] == formats[3][1]


@pytest.mark.parametrize(("extra", "message"), [
    ({"editorType": None}, "requires a field editor"),
    ({"editorMask": "@"}, "conflicts with editorMask"),
    ({}, "requires a metadata reference"),
])
def test_column_editor_input_format_rejects_incompatible_editor(tmp_path, extra, message):
    column = _column("Text", "Key", editorInputFormat={"kind": "recorder"}, **extra)
    with pytest.raises(ValueError, match=message):
        generate(_source(tmp_path, [column]), tmp_path / "out")


def test_compact_column_editor_appearance_roundtrips(tmp_path):
    columns = [
        _column("Compact", "Key", editorAppearance="compact", editorMask="@@@", events={"onChange": "Change"}),
        _column("Check", "Flag", editorKind="checkBox", editorAppearance="compact",
                valueType="boolean", events={"onChange": "Change"}),
        _column("Default", "Key"),
    ]
    records, _ = _unpack(generate(_source(tmp_path, columns), tmp_path / "out"))
    field, check, default = [_editor_config(record)[1] for record in records]
    appearance = field[2][0]
    assert (len(appearance[0]), appearance[0][0], appearance[1], len(appearance)) == (13, "10", "21", 39)
    assert appearance[0][4] == ["6", "3", "0", "1"]
    assert appearance[0][6] == ["3", "3", ["-22"]]
    assert [len(appearance[index]) for index in (28, 29)] == [8, 8]
    assert appearance[21] == field[3][1][1][4] == '"@@@"'
    assert check[1][0][0][0] == "10"
    assert check[1][0][1:] == ["4", ["1", "0"], "1", "0", "1"]
    assert check[1][1:] == ["1", "0", "0"]
    assert default[2][0][0][0] == "16"
    assert _editor(records[0], 4)[1] == _editor(records[1], 2)[1] == [("2147483647", '"Change"')]


@pytest.mark.parametrize("extra", [
    {"editorAppearance": "unknown"}, {"editorType": None}, {"editorKind": "selectField"},
])
def test_compact_column_editor_appearance_rejects_other_modes(tmp_path, extra):
    options = {"editorAppearance": "compact"} | extra
    with pytest.raises(ValueError, match=r"\.editorAppearance:"):
        generate(_source(tmp_path, [_column("Text", "Key", **options)]), tmp_path / "out")


def test_compact_column_editor_wrap_and_alignment_roundtrip(tmp_path):
    columns = [
        _column("Left", "Key", editorAppearance="compact", editorAutoWrap=False, editorAlignment="left"),
        _column("Auto", "Key", editorAppearance="compact", editorAutoWrap=True, editorAlignment="auto"),
        _column("Number", "Key", editorAppearance="compact", editorType="number", editorAlignment="auto"),
        _column("Default", "Key", editorAppearance="compact"),
    ]
    records, _ = _unpack(generate(_source(tmp_path, columns), tmp_path / "out"))
    styles = [_editor_config(record)[1][2][0] for record in records]
    assert [(style[4], style[17]) for style in styles] == [
        ("0", "0"), ("1", "4"), ("0", "4"), ("1", "4"),
    ]


def test_compact_column_editor_uses_unmasked_string_length(tmp_path):
    compact = {"editorAppearance": "compact"}
    variable = {"kind": "string", "length": 120, "mode": "variable"}
    fixed = {"kind": "string", "length": 5, "mode": "fixed"}
    unbounded = {"kind": "string", "length": 0, "mode": "variable"}
    columns = [
        _column("Variable", "Key", editorType=variable, **compact),
        _column("Fixed", "Key", editorType=fixed, **compact),
        _column("Unbounded", "Key", editorType=unbounded, **compact),
        _column("Bare", "Key", editorType="string", **compact),
        _column("Masked", "Key", editorType=fixed, editorMask="@@@@@", **compact),
        _column("Mixed", "Key", editorType=[variable, "number"], **compact),
        _column("Standard", "Key", editorType=variable),
    ]
    records, _ = _unpack(generate(_source(tmp_path, columns), tmp_path / "out"))
    styles = [_editor_config(record)[1][2][0] for record in records]
    assert [style[14] for style in styles] == ["120", "5", "0", "0", "0", "0", "0"]
    assert styles[4][21] == '"@@@@@"'


def test_compact_column_editor_uses_native_subconto_presentation():
    references = (
        ValueType("reference", ("00000000-0000-4000-8000-000000000801",)),
        ValueType("reference", ("00000000-0000-4000-8000-000000000802",)),
    )
    debit = ("0", "1ab44b24-3315-40a9-b495-f1f1227ac205")
    credit = ("2", "f77758c9-9fcd-490f-9bbd-1e446541f536")
    column = ScreenColumn(
        name="Analytics", title="Analytics", width=10, pixel_width="10",
        selectors=(debit,), value_type=references, editor_type=references,
        read_only=False, visible=True, enabled=True, system_column=False,
        editor_input_format=ColumnInputFormat("subconto"), compact_editor_appearance=True,
    )
    editors = (
        column,
        replace(column, selectors=(credit,)),
        replace(column, editor_type=references[:1]),
        replace(column, editor_type=(*references, ValueType("string"))),
        replace(column, selectors=("Data",)),
        replace(column, editor_input_format=ColumnInputFormat("recorder")),
        replace(column, compact_editor_appearance=False),
    )
    style = appearance(2)[0]
    assert [int(_column_editor(editor, style)[1][2][0][14]) for editor in editors] == [10, 10, 0, 0, 0, 0, 0]


def test_compact_column_editor_uses_native_full_date_appearance(tmp_path):
    compact = {"editorAppearance": "compact"}
    columns = [
        _column("Full", "Key", editorType="date", **compact),
        _column("DateOnly", "Key", editorType={"kind": "date", "parts": "date"}, **compact),
        _column("TimeOnly", "Key", editorType={"kind": "date", "parts": "time"}, **compact),
        _column("Mixed", "Key", editorType=["date", "string"], **compact),
        _column("Standard", "Key", editorType="date"),
    ]
    records, _ = _unpack(generate(_source(tmp_path, columns), tmp_path / "out"))
    configs = [_editor_config(record)[1] for record in records]
    assert [config[1] for config in configs] == [
        ['"Pattern"', ['"D"']],
        ['"Pattern"', ['"D"', '"D"']],
        ['"Pattern"', ['"D"', '"T"']],
        ['"Pattern"', ['"D"'], ['"S"']],
        ['"Pattern"', ['"D"']],
    ]
    assert [config[2][0][30] for config in configs] == ["2", "0", "0", "0", "0"]


def test_compact_column_editor_preserves_explicit_appearance_position_22(tmp_path):
    columns = []
    for editor_type, default in (("number", 1), ("date", 2)):
        options = {"editorType": editor_type, "editorAppearance": "compact"}
        columns.extend([
            _column(f"{editor_type}Default", "Key", **options),
            _column(f"{editor_type}Zero", "Key", editorAppearancePosition22=0, **options),
            _column(f"{editor_type}Explicit", "Key", editorAppearancePosition22=default, **options),
        ])
    records, _ = _unpack(generate(_source(tmp_path, columns), tmp_path / "out"))
    for start, expected in ((0, "1"), (3, "2")):
        default, zero, explicit = [_editor_config(record) for record in records[start:start + 3]]
        assert default == explicit
        assert default[1][2][0][22] == expected and zero[1][2][0][22] == "0"
        zero[1][2][0][22] = expected
        assert zero == default


@pytest.mark.parametrize("options", [
    {"editorType": "number"},
    {"editorAppearance": "compact", "editorType": "string"},
    {"editorAppearance": "compact", "editorType": ["number", "date"]},
    {"editorAppearance": "compact", "editorType": "number", "editorAppearancePosition22": 2},
    {"editorAppearance": "compact", "editorType": "date", "editorAppearancePosition22": False},
    {"editorAppearance": "compact", "editorType": "date", "editorAppearancePosition22": None},
])
def test_compact_column_editor_rejects_unverified_appearance_position_22(tmp_path, options):
    properties = {"editorAppearancePosition22": 0} | options
    column = _column("Column", "Key", **properties)
    with pytest.raises(ValueError, match=r"\.editorAppearancePosition22:"):
        generate(_source(tmp_path, [column]), tmp_path / "out")


def test_compact_column_editor_preserves_explicit_appearance_position_32(tmp_path):
    options = {"editorType": "string", "editorAppearance": "compact"}
    columns = [
        _column("Default", "Key", **options),
        _column("Zero", "Key", editorAppearancePosition32=0, **options),
        _column("Native", "Key", editorAppearancePosition32=40, **options),
    ]
    records, _ = _unpack(generate(_source(tmp_path, columns), tmp_path / "out"))
    default, zero, native = [_editor_config(record) for record in records]
    assert default == zero
    assert default[1][2][0][32] == "0" and native[1][2][0][32] == "40"
    native[1][2][0][32] = "0"
    assert native == default


@pytest.mark.parametrize("options", [
    {"editorType": "string"},
    {"editorAppearance": "compact", "editorType": "number"},
    {"editorAppearance": "compact", "editorType": "string", "editorAppearancePosition32": 32},
    {"editorAppearance": "compact", "editorType": "string", "editorAppearancePosition32": False},
])
def test_compact_column_editor_rejects_unverified_appearance_position_32(tmp_path, options):
    properties = {"editorAppearancePosition32": 40} | options
    column = _column("Column", "Key", **properties)
    with pytest.raises(ValueError, match=r"\.editorAppearancePosition32:"):
        generate(_source(tmp_path, [column]), tmp_path / "out")


@pytest.mark.parametrize(("options", "error"), [
    ({"editorAlignment": "left"}, "require a compact field editor"),
    ({"editorAppearance": "compact", "editorAutoWrap": 1}, r"editorAutoWrap: expected a boolean"),
    ({"editorAppearance": "compact", "editorAlignment": "center"}, r"editorAlignment: expected left or auto"),
    ({"editorAppearance": "compact", "editorKind": "checkBox", "editorAutoWrap": True},
     "require a compact field editor"),
])
def test_compact_column_editor_layout_rejects_unsupported_options(tmp_path, options, error):
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, [_column("Text", "Key", **options)]), tmp_path / "out")
