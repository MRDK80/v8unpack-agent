"""Compile nested metadata and current-row bindings, including forward references."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

OBJECT = "abbb4970-c6a1-4d3e-860f-d63ce4df93dc"
ROWS = "67d5353e-8273-4431-92d8-cad58b00bfd4"
SECTION = "31fa4692-af49-41cf-b345-7dfd8c29dd83"
FLAG = "c50a20ea-4714-44bb-8c31-370a93692000"


def _form(tmp_path):
    folder = tmp_path / "Catalogs"
    folder.mkdir()
    (folder / "Demo.xml").write_text(f"""
    <MetaDataObject><Catalog><InternalInfo><GeneratedType name="CatalogObject.Demo">
    <TypeId>{OBJECT}</TypeId></GeneratedType></InternalInfo><Properties><Name>Demo</Name>
    <CodeType>String</CodeType><CodeLength>8</CodeLength><CodeAllowedLength>Fixed</CodeAllowedLength>
    </Properties><ChildObjects><TabularSection uuid="{SECTION}"><InternalInfo>
    <GeneratedType name="CatalogTabularSection.Demo.Rows" category="TabularSection">
    <TypeId>{ROWS}</TypeId></GeneratedType></InternalInfo><Properties><Name>Rows</Name></Properties>
    <ChildObjects><Attribute uuid="{FLAG}"><Properties><Name>Flag</Name><Type><Type>xs:boolean</Type>
    </Type></Properties></Attribute></ChildObjects></TabularSection></ChildObjects></Catalog></MetaDataObject>""")
    (tmp_path / "module.bsl").write_text("// Synthetic fixture.\n")
    controls = [
        {"name": "RowFlag", "kind": "checkBox", "title": "Flag", "attribute": {
            "currentRow": "grid", "path": [{"owner": "Catalog.Demo", "member": "Rows.Flag"}]}},
        {"name": "Code", "kind": "field", "attribute": "header.Code"},
        {"name": "Grid", "kind": "table", "attribute": "Header.Rows"},
        {"name": "Numbered", "kind": "label", "title": "Value", "attribute": {
            "root": "Header", "path": [-60001, {"uuid": FLAG}, 0, 9],
            "parentTypeIds": [None, ROWS, OBJECT, ROWS]}},
        {"name": "Proxy", "kind": "field", "attribute": {"root": "Header", "path": [{"uuid": SECTION}, "Flag"]}},
    ]
    for i, control in enumerate(controls):
        control["rect"] = [5, 5 + i * 22, 100, 25 + i * 22]
    return {"version": 1, "title": "Paths", "size": [180, 160], "module": "module.bsl",
            "attributes": [{"name": "Header", "type": {"kind": "reference", "name": "CatalogObject.Demo"}}],
            "pages": [{"name": "Main", "title": "", "controls": controls}]}


def _build(tmp_path, spec):
    path = tmp_path / "demo.json"
    path.write_text(json.dumps(spec))
    return generate(path, tmp_path / "built", tmp_path)


def test_build_and_reextract_nested_bindings(tmp_path):
    epf = _build(tmp_path, _form(tmp_path))
    folder = epf.parent / "repeat/Form/MainForm"
    form = json.loads((folder / "Form.json").read_bytes())["form"][0][0]
    data = json.loads((folder / "Form.elem.json").read_bytes())["data"]
    assert form[2][3] == ["5",
        ["2", ["4", ["-2"], ["4"], ["0"], ["0", FLAG]]],
        ["3", ["2", ["2"], ["-2"]]],
        ["4", ["2", ["2"], ["0", SECTION]]],
        ["5", ["5", ["2"], ["-60001"], ["0", FLAG], ["0"], ["9"]]],
        ["6", ["3", ["2"], ["0", SECTION], ["0", FLAG]]],
    ]
    header = json.loads((epf.parent / "repeat/ExternalDataProcessor.json").read_bytes())
    properties = header["copyinfo"][0][3]
    assert properties[0] == str(len(properties) - 1)
    assert properties.count([["0", FLAG], ROWS, ["0", FLAG]]) == 1
    assert [["-2"], OBJECT, ["-2"]] in properties
    assert [["0", SECTION], OBJECT, ["0", SECTION]] in properties
    assert [["9"], ROWS, ["9"]] in properties
    assert "prop" not in data["Main/RowFlag"]
    assert data["Main/Grid"]["prop"] == "Header"
    assert data["Main/Grid"]["raw"][2][3] == ["51d1e122-c0f3-496f-901e-806df8206ba9", ["2", "1", ["0", "1"]]]
    assert data["Main/Code"]["raw"][2][1] == ['"Pattern"', ['"S"', "8", "0"]]
    assert data["Main/Proxy"]["raw"][2][1] == ['"Pattern"', ['"B"']]


@pytest.mark.parametrize(("binding", "message"), [
    ({"root": "Header", "currentRow": "Grid", "path": [0]}, "exactly one"),
    ({"currentRow": "Code", "path": [9], "type": "boolean"}, "table control"),
    ({"currentRow": "Absent", "path": [9], "type": "boolean"}, "table control"),
    ({"currentRow": "Grid", "path": []}, "nonempty"),
    ({"root": "Header", "path": [True]}, "selector"),
    ({"root": "Header", "path": [{"uuid": "bad"}]}, "UUID"),
    ({"root": "Header", "path": [{"owner": "Document.Demo", "member": "Flag"}]}, "owner"),
    ({"root": "Header", "path": ["Rows"], "type": "boolean"}, "terminal metadata"),
    ({"root": "Header", "path": [3, 0]}, "parentTypeIds"),
    ({"root": "Header", "path": [3], "parentTypeIds": [ROWS]}, "property context"),
    ({"root": "Header", "path": [3], "parentTypeIds": ["bad"]}, "UUID"),
    ({"root": "Header", "path": [3], "parentTypeIds": []}, "per path segment"),
    ("Header.Unknown", "unknown or ambiguous"),
])
def test_bad_nested_binding_before_build(tmp_path, binding, message):
    spec = _form(tmp_path)
    spec["pages"][0]["controls"][0]["attribute"] = binding
    with pytest.raises(ValueError, match=message):
        _build(tmp_path, spec)
    assert not (tmp_path / "built").exists()
