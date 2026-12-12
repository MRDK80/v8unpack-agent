"""Known platform UUIDs, platform collections and mixed ordinary form Patterns."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.type_patterns import parse_domain, wire_pattern
from v8unpack_agent.platform_reference_types import (
    PLATFORM_REFERENCE_TYPES,
    PLATFORM_TYPES_WITHOUT_XDTO_NAME,
)

LIST = "4772b3b4-f4a3-49c0-a1a5-8cb5961511a3"
TREE = "e603c0f2-92fb-4d47-8f38-a44a381cf235"
DOC_REF = "38bfd075-3e63-4aaa-a93e-94521380d579"
SHORT = {"kind": "string", "length": 30, "mode": "variable"}


def test_platform_names_and_known_raw_type_ids_agree():
    for uid, name in PLATFORM_REFERENCE_TYPES.items():
        explicit = parse_domain({"typeId": uid.upper()}, None, "type")
        assert explicit == parse_domain(name, None, "type")
        assert wire_pattern(explicit) == ['"Pattern"', ['"#"', uid]]
    for uid in PLATFORM_TYPES_WITHOUT_XDTO_NAME:
        assert wire_pattern(parse_domain({"typeId": uid}, None, "type")) == ['"Pattern"', ['"#"', uid]]


def test_collection_attributes_editors_and_providers_round_trip(tmp_path):
    mixed = ["cfg:DocumentRef", "valueList", SHORT, {"typeId": TREE.upper()}]
    spec = {
        "version": 1, "title": "Sample", "size": [180, 90], "module": "demo.bsl",
        "attributes": [
            {"name": "Mixed", "type": mixed}, {"name": "Items", "type": {"typeId": LIST}},
            {"name": "Hierarchy", "type": "v8:ValueTree"},
        ],
        "pages": [{"name": "Main", "title": "Main", "controls": [
            {"name": "Choices", "kind": "table", "attribute": "Items", "rect": [1, 1, 175, 20]},
            {"name": "Nodes", "kind": "table", "attribute": "Hierarchy", "rect": [1, 21, 175, 50]},
            {"name": "Edit", "kind": "field", "attribute": "Mixed", "editorType": mixed, "rect": [1, 52, 175, 75]},
        ]}],
    }
    source = tmp_path / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "demo.bsl").write_text("// Synthetic types\n", encoding="utf-8")
    epf = generate(source, tmp_path / "build")
    form = epf.parent / "repeat/Form/MainForm/Form.elem.json"
    result = json.loads(form.read_text(encoding="utf-8-sig"))
    props = {p["name"]: p["raw"][-1] for p in result["props"]}
    expected = ['"Pattern"', ['"#"', DOC_REF], ['"#"', LIST], ['"S"', "30", "1"], ['"#"', TREE]]
    assert props["Mixed"] == expected
    assert expected in result["data"]["Main/Edit"]["raw"][2]
    items = result["data"]["Main/Choices"]["raw"][2]
    hierarchy = result["data"]["Main/Nodes"]["raw"][2]
    assert items[1] == props["Items"] == ['"Pattern"', ['"#"', LIST]]
    assert hierarchy[1] == props["Hierarchy"] == ['"Pattern"', ['"#"', TREE]]
    assert items[3] == ["1a8e49a1-4dad-4421-8145-6b379f9935c7", ["2", ['"Pattern"'], "1"]]
    assert hierarchy[3] == ["9ab3fa70-d2e0-4e44-baac-730682272ed2", ["4", "1", "1", ["0"]]]


@pytest.mark.parametrize(("spec", "error"), [
    (["valueList", {"typeId": LIST}], "repeated type alternative"),
    (["valueTree", "v8:ValueTree"], "repeated type alternative"),
    ({"typeId": "00000000-0000-0000-0000-000000000001"}, "unknown platform type UUID"),
    ({"typeId": None}, "unknown platform type UUID"),
    ({"typeId": LIST, "name": "valueList"}, "unsupported type or qualifiers"),
])
def test_bad_type_atoms(spec, error):
    with pytest.raises(ValueError, match=error):
        parse_domain(spec, None, "type")


def test_owner_attribute_uses_platform_types_in_xml_order(tmp_path):
    from examples.ordinary_form_generator.type_patterns import owner_domain

    folder = tmp_path / "Documents"
    folder.mkdir()
    (folder / "Demo.xml").write_text(
        "<MetaDataObject><Document><Properties><Name>Demo</Name></Properties>"
        "<ChildObjects><Attribute><Properties><Name>Mixed</Name><Type>"
        "<TypeSet>cfg:DocumentRef</TypeSet><Type>v8:ValueListType</Type>"
        "<Type>xs:string</Type><StringQualifiers><AllowedLength>Variable</AllowedLength>"
        "<Length>30</Length></StringQualifiers></Type></Properties></Attribute>"
        "</ChildObjects></Document></MetaDataObject>", encoding="utf-8",
    )
    assert owner_domain("Document.Demo", "Mixed", tmp_path, "source") == parse_domain(
        ["cfg:DocumentRef", "valueList", SHORT], None, "type",
    )
