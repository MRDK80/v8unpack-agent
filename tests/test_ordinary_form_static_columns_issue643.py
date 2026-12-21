"""Screen columns round-trip separately from an ordinary table's data columns."""

import json
import zlib
from base64 import b64decode
from io import StringIO

import pytest
from v8unpack.json_container_decoder import JsonContainerDecoder

from examples.ordinary_form_generator.generate import generate

MODULE = "// Test form\n"
_INPUT_FIELD = "381ed624-9217-4e63-85db-c4c3cb87daae"
_NAMED = "737535a4-21e6-4971-8513-3e3173a9fedd"
_VALUE_LIST = "fbacf851-e6ff-4107-9e08-4302dda1d14d"
_SECTION = "c2cf1953-2796-4fe2-b78c-ff84140b124e"
_LIST = "48a6ebc3-fcc8-4f8f-b399-459fb32aa46b"
_ZERO = "00000000-0000-0000-0000-000000000000"
_TYPE = "d5269a84-46c1-450c-bc43-0ead82bbfb88"
_MEMBER = "17978d69-0000-477f-809b-1b4b97bf97e4"


def _column(**fields):
    return {"name": "Shown", "title": "Видимая колонка", "width": 35, **fields}


def _source(folder, static_columns, *, domain="valueTable", module=MODULE, **extra):
    control = {
        "kind": "table", "name": "Grid", "attribute": "Rows", "rect": [10, 10, 390, 170],
        "staticColumns": static_columns, **extra,
    }
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Таблица", "size": [400, 180], "module": "form.bsl",
        "attributes": [{"name": "Rows", "type": domain}],
        "pages": [{"name": "Main", "title": "", "controls": [control]}],
    }, ensure_ascii=False), encoding="utf-8")
    (folder / "form.bsl").write_text(module, encoding="utf-8")
    return source


def _recovered(artifact):
    form = artifact.parent / "repeat/Form/MainForm"
    grid = json.loads((form / "Form.elem.json").read_bytes())["data"]["Main/Grid"]["raw"]
    return grid[2][2][1][23], (form / "Form.obj.bsl").read_text(encoding="utf-8-sig")


def test_column_editor_class_is_independent_of_value_pattern(tmp_path):
    source = _source(tmp_path, [
        _column(name="Ordinary", data="Flag", valueType="boolean"),
        _column(name="Check", data="Flag", checkData="Marked", editorKind="checkBox", valueType="boolean"),
        _column(name="Select", data="Selection", editorKind="selectField", editorType=[], valueType=[],
                editorChoices={"items": [{"value": "a", "presentation": "A"}]}),
        _column(name="PlainSelect", data="Selection", editorKind="selectField"),
    ])
    block, _ = _recovered(generate(source, tmp_path / "out"))
    ordinary, checkbox, select, plain_select = (record[1][1][1] for record in block[1:])
    select_id = "64483e7f-3833-48e2-8c75-2c31aac49f6e"
    assert [header[38] for header in (ordinary, checkbox, select, plain_select)] == [
        _INPUT_FIELD, "35af3d93-d7c7-4a2e-a8eb-bac87a1a3f26", select_id, select_id,
    ]
    assert ordinary[35] == checkbox[35] == ['"Pattern"', ['"B"']]
    assert select[35] == ['"Pattern"']
    assert block[2][1][2:4] == ['"Flag"', '"Marked"']
    recovered = []
    for header in (checkbox, select, plain_select):
        compressed = b64decode(header[39][0][0].removeprefix("#base64:"))
        framed = zlib.decompress(compressed[18:], -15)
        assert int.from_bytes(framed[:8], "little") == len(framed) - 8
        config, = JsonContainerDecoder().decode_file(StringIO(framed[8:].decode("utf-8-sig")))
        recovered.append(config)
    assert [config[0] for config in recovered] == ["1", "2", "2"]
    assert recovered[1][1][25] == "1"
    assert recovered[1][1][26][2][6][2][3] == ['"S"', '"a"']
    assert recovered[2][1][25] == "0"


@pytest.mark.parametrize(("options", "error"), [
    ({"editorKind": "unknown"}, "expected field, checkBox or selectField"),
    ({"editorKind": "checkBox", "editorType": "string"}, "use valueType"),
    ({"editorChoices": {"items": []}}, "requires a selectField editor"),
])
def test_invalid_column_editor_options_are_rejected(tmp_path, options, error):
    source = _source(tmp_path, [_column(**options)])
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()
def test_standalone_catalog_table_keeps_provider_and_columns_without_binding(tmp_path):
    owner = tmp_path / "Catalogs" / "Sample.xml"
    owner.parent.mkdir()
    owner.write_text(f"""<MetaDataObject>
      <Catalog><InternalInfo><GeneratedType name="CatalogList.Sample">
        <TypeId>{_TYPE}</TypeId>
      </GeneratedType></InternalInfo><Properties><Name>Sample</Name></Properties>
      <ChildObjects><Attribute uuid="{_MEMBER}"><Properties><Name>Marked</Name></Properties></Attribute></ChildObjects>
      </Catalog>
    </MetaDataObject>""", encoding="utf-8")
    source = _source(tmp_path, [
        _column(name="Icon", title="", systemColumn=True, editorType=None),
        _column(name="Code", data=-2, valueType="string"),
        _column(name="Description", data=-3, valueType="string"),
        _column(name="Score", data={"uuid": _MEMBER}, valueType="number"),
        _column(name="Mark", checkData={"uuid": _MEMBER}, editorType=None),
    ], provider="CatalogList.Sample")
    document = json.loads(source.read_text(encoding="utf-8"))
    document["attributes"].clear()
    document["pages"][0]["controls"][0].pop("attribute")
    source.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")

    artifact = generate(source, tmp_path / "out", metadata_root=tmp_path)
    form = artifact.parent / "repeat/Form/MainForm"
    elements = json.loads((form / "Form.elem.json").read_bytes())
    entry = elements["data"]["Main/Grid"]
    assert not entry.get("prop")
    assert [prop["name"] for prop in elements["props"]] == ["ОбработкаОбъект"]
    raw = entry["raw"]
    assert raw[2][1] == ['"Pattern"', ['"#"', _TYPE]]
    assert raw[2][3][0] == "99f52caa-7b96-4bd4-a649-aedbd230a555"
    block, module = _recovered(artifact)
    assert block[0] == "5"
    assert all(record[0] == _LIST for record in block[1:])
    assert block[4][1][1][2] == ["0", _MEMBER]
    assert block[5][1][1][3] == ["0", _MEMBER]
    assert module == MODULE


@pytest.mark.parametrize(("provider", "bound", "error"), [
    ("CatalogList.Sample", True, "exactly one of attribute and provider"),
    ("valueTree", False, "expected CatalogList"),
    (None, False, "expected CatalogList"),
])
def test_standalone_table_rejects_unsupported_provider_or_binding(tmp_path, provider, bound, error):
    source = _source(tmp_path, [_column()], provider=provider)
    if not bound:
        description = json.loads(source.read_text(encoding="utf-8"))
        description["pages"][0]["controls"][0].pop("attribute")
        source.write_text(json.dumps(description), encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out")


@pytest.mark.parametrize(("options", "encoded"), [
    ({}, "1"), ({"checkMarkStyle": 0}, "0"), ({"checkMarkStyle": 1}, "1"), ({"checkMarkStyle": 2}, "2"),
])
def test_check_mark_style_preserves_checkbox_binding(tmp_path, options, encoded):
    source = _source(tmp_path, [_column(data="Label", checkData="Marked", **options)])
    block, _ = _recovered(generate(source, tmp_path / "out"))
    column = block[1][1]
    assert column[1][1][25] == encoded
    assert column[2:4] == ['"Label"', '"Marked"']


@pytest.mark.parametrize("invalid", [None, True, "1", -1, 3])
def test_check_mark_style_rejects_non_native_codes(tmp_path, invalid):
    source = _source(tmp_path, [_column(checkMarkStyle=invalid)])
    with pytest.raises(ValueError, match=r"checkMarkStyle: expected 0, 1 or 2"):
        generate(source, tmp_path / "out")


def test_native_column_patterns_keep_header_and_input_editor_types_separate(tmp_path):
    type_description = "f5c65050-3bbb-11d5-b988-0050bae0a95d"
    sort_direction = "8acd280e-c29c-4543-8be7-7f78cad52c06"
    dimension_type = "90d4887a-f541-490b-b51b-c8a00bb332de"
    description = _source(tmp_path, [
        _column(name="Domain", data="Value", valueType=["null", {"typeId": type_description.upper()}],
                editorType="typeDescription"),
        _column(name="Order", data="Order", valueType="sortDirection",
                editorType={"typeId": dimension_type}),
        _column(name="Empty", data="Empty", valueType=[], editorType=[]),
    ])

    records, module = _recovered(generate(description, tmp_path / "out"))
    domain, order, empty = (record[1][1][1] for record in records[1:])
    assert domain[35] == ['"Pattern"', ['"L"'], ['"#"', type_description]]
    assert order[35] == ['"Pattern"', ['"#"', sort_direction]]
    assert empty[35] == ['"Pattern"']
    for header, editor_pattern in ((domain, ['"#"', type_description]), (order, ['"#"', dimension_type])):
        compressed = b64decode(header[39][0][0].removeprefix("#base64:"))
        framed = zlib.decompress(compressed[18:], -15)
        config, = JsonContainerDecoder().decode_file(StringIO(framed[8:].decode("utf-8-sig")))
        assert config[1] == ['"Pattern"', editor_pattern]
    assert module == MODULE


@pytest.mark.parametrize(("options", "error"), [
    ({"valueType": ["typeDescription", {"typeId": "f5c65050-3bbb-11d5-b988-0050bae0a95d"}]},
     "repeated type alternative"),
    ({"editorType": {"typeId": "00000000-0000-0000-0000-000000000001"}}, "unknown platform type UUID"),
    ({"valueType": {"nativeTypeCode": "L", "qualifiers": []}}, "unsupported type or qualifiers"),
])
def test_native_column_pattern_keeps_type_validation(tmp_path, options, error):
    description = _source(tmp_path, [_column(**options)])
    with pytest.raises(ValueError, match=error):
        generate(description, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_typed_data_initializer_keeps_native_columns_and_does_not_replace_rows(tmp_path):
    module = """// @DeclaredTables

Процедура Track(Элемент)
КонецПроцедуры

InitializeDeclaredTables();
"""
    description = _source(tmp_path, [
        _column(name="Имя на экране", data="Key", checkData="Marked", pictureData="Badge"),
        _column(name="Details", title="", width=-1, pixelWidth=189.5, data="Detail",
                enabled=False, visible=False, readOnly=True, editorType=None, valueType="boolean"),
    ], module=module, columns=[
        {"name": "Key", "title": "Key in data", "type": "string", "onChange": "Track"},
        {"name": "Detail", "title": "Detail in data", "type": "boolean"},
    ])
    raw, bsl = _recovered(generate(description, tmp_path / "out"))
    count, (first_type, first), (second_type, second) = raw
    assert (count, first_type, second_type) == ("2", _NAMED, _NAMED)
    assert first[2:] == ['"Key"', '"Marked"', '"Badge"', "0"]
    assert second[2:] == ['"Detail"', '""', '""', "0"]
    first_props, second_props = first[1][1], second[1][1]
    assert [first_props[i] for i in (4, 5, 30, 32, 38)] == ["245", "0", '"Имя на экране"', "35", _INPUT_FIELD]
    assert [second_props[i] for i in (1, 4, 5, 9, 32, 35, 38)] == [
        ["1", "0"], "189.5", "1", str(0xC01802), "-1", ['"Pattern"', ['"B"']], _ZERO,
    ]
    assert len(second_props) == 39
    editor_b64 = first_props[39][0][0].removeprefix("#base64:")
    editor = zlib.decompress(b64decode(editor_b64)[18:], -15)
    assert int.from_bytes(editor[:8], "little") == len(editor) - 8
    assert '{"Pattern",\r\n{"S"}' in editor[8:].decode("utf-8-sig")
    assert 'Если ТипЗнч(Rows) <> Тип("ТаблицаЗначений") Тогда\n        Rows = Новый ТаблицаЗначений;' in bsl
    assert 'Если Rows.Колонки.Найти("Key") = Неопределено Тогда' in bsl
    assert "ТаблицаФормы.ТолькоПросмотр = Ложь;" in bsl
    assert "ТаблицаФормы.ИзменятьСоставСтрок = Истина;" in bsl
    assert "СоздатьКолонки" not in bsl
    assert 'Колонки["Имя на экране"].ЭлементУправления.УстановитьДействие' in bsl


@pytest.mark.parametrize(("domain", "column", "guid", "selectors"), [
    ("valueTree", _column(data="NodeText"), _NAMED, ['"NodeText"', '""', '""', "0"]),
    ("valueList", _column(data="Представление", checkData="Пометка", pictureData=3),
     _VALUE_LIST, [["1"], ["2"], ["3"]]),
])
def test_prebound_providers_compile_columns_without_module_changes(tmp_path, domain, column, guid, selectors):
    desc = _source(tmp_path, [column], domain=domain)
    raw, module = _recovered(generate(desc, tmp_path / "out"))
    assert module == MODULE
    assert raw[0] == "1"
    assert raw[1][0] == guid
    assert raw[1][1][2:] == selectors


@pytest.mark.parametrize(("family", "guid", "owner", "path", "member_node", "system"), [
    ("InformationRegisterList", _LIST, "InformationRegister", "InformationRegisters/Rules.xml", "Dimension", True),
    ("InformationRegisterRecordSet", _SECTION, "InformationRegister", "InformationRegisters/Rules.xml", "Resource", False),
])
def test_metadata_providers_resolve_named_members_and_explicit_selectors(
    tmp_path, family, guid, owner, path, member_node, system,
):
    metadata = tmp_path / path
    metadata.parent.mkdir()
    metadata.write_text(f"""<MetaDataObject>
      <{owner}><InternalInfo><GeneratedType name="{family}.Rules">
        <TypeId>{_TYPE}</TypeId></GeneratedType></InternalInfo>
        <Properties><Name>Rules</Name></Properties>
        <ChildObjects><{member_node} uuid="{_MEMBER}"><Properties><Name>Count</Name>
          <Type><Type>xs:decimal</Type></Type>
        </Properties></{member_node}></ChildObjects>
      </{owner}>
    </MetaDataObject>""", encoding="utf-8")
    columns = [
        _column(data="Count", checkData={"uuid": _MEMBER}, pictureData=-2),
        _column(name="Картинка", title="", width=5, systemColumn=system, editorType=None),
    ]
    desc = _source(tmp_path, columns, domain={"kind": "reference", "name": family + ".Rules"})
    raw, module = _recovered(generate(desc, tmp_path / "out", tmp_path))
    assert module == MODULE
    assert raw[1][0] == raw[2][0] == guid
    record = raw[1][1][1]
    assert record[2:] == [["0", _MEMBER], ["0", _MEMBER], ["-2"]]
    assert record[1][35] == ['"Pattern"', ['"N"']]
    assert raw[2][1][1][2:] == [["-1"], ["-1"], ["-1"]]
    assert raw[2][1][2:] == (["1"] if system else ["0", "0"])


def test_whitespace_caption_survives_as_a_localized_header(tmp_path):
    desc = _source(tmp_path, [_column(title=" "), _column(name="Empty", title="")])
    raw, _ = _recovered(generate(desc, tmp_path / "out"))
    actual = [record[1][1][1][1] for record in raw[1:]]
    assert actual[0] == ["1", "2", ['"en"', '" "'], ['"ru"', '" "']]
    assert actual[1] == ["1", "0"]


@pytest.mark.parametrize(("columns", "error"), [
    ([_column(width=True)], r"width: expected"),
    ([_column(title="\0")], r"title: expected a string without NUL"),
    ([_column(width=-1)], r"width: expected"),
    ([_column(pixelWidth=float("inf"))], r"pixelWidth: expected"),
    ([_column(data={"uuid": _MEMBER})], r"data: expected an identifier"),
    ([_column(visible=0)], r"visible: expected a boolean"),
    ([_column(systemColumn=True)], r"systemColumn: requires a metadata list"),
    ([_column(), _column(name="SHOWN")], r"name: expected a unique"),
])
def test_invalid_static_column_fails_before_build(tmp_path, columns, error):
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, columns), tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_row_picture_sheet_is_independent_of_picture_data(tmp_path):
    bmp = bytes.fromhex(
        "424d3a00000000000000360000002800000001000000010000000100180000000000"
        "04000000000000000000000000000000000000000033ff00"
    )
    (tmp_path / "rows.bmp").write_bytes(bmp)
    pictures = {"file": "rows.bmp", "transparentPixel": [0, 0]}
    columns = [
        _column(name="Decorated", pictureData="Index", rowPictures=pictures),
        _column(name="Unbound", rowPictures=pictures),
        _column(name="Control", pictureData="Index"),
    ]
    block, _ = _recovered(generate(_source(tmp_path, columns), tmp_path / "out"))
    decorated, unbound, unchanged = (record[1] for record in block[1:])
    assert decorated[4] == unchanged[4] == '"Index"'
    assert unbound[4] == '""'
    row_pictures = decorated[1][1][11]
    assert unbound[1][1][11] == row_pictures
    assert row_pictures[0:2] == ["4", "3"]
    assert row_pictures[4:7] == ["0", "0", "1"]
    assert b64decode(row_pictures[7][0][0].removeprefix("#base64:")) == bmp
    assert unchanged[1][1][11][1] == "0"
