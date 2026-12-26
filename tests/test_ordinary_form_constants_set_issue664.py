"""Resolve a constant inside a set without losing its public type and binding."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_SET = "dcfc3784-a14f-4786-ac7b-c82db5ba275f"
_VALUE = "e415c6ef-e96d-4c48-b075-995ce909260d"
_CONTEXT = "f536c1a8-c1de-4fe9-8be1-f4eaa3a3fcf4"
_CATALOG_OBJECT = "1bf01246-9e90-4266-aa5b-37c97e9f77e1"


def _metadata(folder):
    constants = folder / "Constants"
    constants.mkdir()
    (constants / "Enabled.xml").write_text(f"""
    <MetaDataObject>
        <Constant uuid="{_VALUE}">
            <Properties><Name>Enabled</Name><Type><Type>xs:boolean</Type></Type></Properties>
        </Constant>
    </MetaDataObject>""", encoding="utf-8")
    catalogs = folder / "Catalogs"
    catalogs.mkdir()
    (catalogs / "Example.xml").write_text(f"""
    <MetaDataObject>
        <Catalog>
            <InternalInfo><GeneratedType name="CatalogObject.Example">
                <TypeId>{_CATALOG_OBJECT}</TypeId>
            </GeneratedType></InternalInfo>
            <Properties><Name>Example</Name></Properties>
            <ChildObjects><Attribute uuid="{_CONTEXT}">
                <Properties><Name>Settings</Name><Type><Type>cfg:ConstantsSet</Type></Type></Properties>
            </Attribute></ChildObjects>
        </Catalog>
    </MetaDataObject>""", encoding="utf-8")


def _source(folder, domain, binding):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Constants", "size": [180, 110], "module": "module.bsl",
        "mainAttribute": "Root",
        "attributes": [{"name": "Root", "type": domain}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "checkBox", "name": "Flag", "title": "Enabled", "attribute": binding, "rect": [10, 10, 150, 40]},
        ]}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize(("domain", "binding", "root_uuid", "parts", "context"), [
    ({"typeId": _SET.upper()}, "Root.enabled", _SET, [["0", _VALUE]], [_SET]),
    ("cfg:ConstantsSet", {"root": "Root", "path": [{"uuid": _VALUE}]}, _SET, [["0", _VALUE]], [_SET]),
    ({"kind": "reference", "name": "CatalogObject.Example"}, "Root.Settings.Enabled", _CATALOG_OBJECT,
     [["0", _CONTEXT], ["0", _VALUE]], [_CATALOG_OBJECT, _SET]),
])
def test_constant_type_and_nested_binding_round_trip(tmp_path, domain, binding, root_uuid, parts, context):
    _metadata(tmp_path)
    artifact = generate(_source(tmp_path, domain, binding), tmp_path / "out", tmp_path)
    repeat = artifact.parent / "repeat"
    form = repeat / "Form/MainForm"
    elems = json.loads((form / "Form.elem.json").read_bytes())
    attr = next(item for item in elems["props"] if item["name"] == "Root")
    assert attr["raw"][-1] == ['"Pattern"', ['"#"', root_uuid]]
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    assert layout[2][0] == [attr["id"]]
    flag = elems["data"]["Main/Flag"]["id"]
    assert layout[2][3] == ["1", [flag, [str(len(parts) + 1), [attr["id"]], *parts]]]
    mappings = json.loads((repeat / "ExternalDataProcessor.json").read_bytes())["copyinfo"][0][3]
    assert mappings[-len(parts):] == [[part, parent, part] for part, parent in zip(parts, context, strict=True)]


def test_unknown_named_constant_rejected(tmp_path):
    _metadata(tmp_path)
    with pytest.raises(ValueError, match=r"unknown constant 'Missing'"):
        generate(_source(tmp_path, "cfg:ConstantsSet", "Root.Missing"), tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()
