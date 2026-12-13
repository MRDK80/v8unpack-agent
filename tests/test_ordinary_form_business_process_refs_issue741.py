"""The aggregate business-process reference keeps one native Pattern atom."""

import json

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.type_patterns import (
    owner_domain,
    parse_domain,
    wire_pattern,
)
from v8unpack_agent.scan_forms import FormScanIndex

ALL_REFS = "214fa4d8-6ba4-4748-a5e1-6332b5887780"
ATOM = ['"Pattern"', ['"#"', ALL_REFS]]


def test_name_uuid_and_owner_type_set_match(tmp_path):
    named = parse_domain("cfg:BusinessProcessRef", None, "type")
    explicit = parse_domain({"typeId": ALL_REFS.upper()}, None, "type")
    assert named == explicit
    assert wire_pattern(named) == ATOM
    assert FormScanIndex().resolve_reference_type(ALL_REFS) == "cfg:BusinessProcessRef"

    folder = tmp_path / "Catalogs"
    folder.mkdir()
    (folder / "Demo.xml").write_text(
        "<MetaDataObject><Catalog><Properties><Name>Demo</Name></Properties>"
        "<ChildObjects><Attribute><Properties><Name>Process</Name><Type>"
        "<TypeSet>cfg:BusinessProcessRef</TypeSet>"
        "</Type></Properties></Attribute></ChildObjects></Catalog></MetaDataObject>",
        encoding="utf-8",
    )
    assert owner_domain("Catalog.Demo", "Process", tmp_path, "source") == named


def test_attribute_and_plain_field_round_trip_aggregate_pattern(tmp_path):
    spec = {
        "version": 1,
        "title": "Business process",
        "size": [180, 90],
        "module": "form.bsl",
        "attributes": [{"name": "Process", "type": {"typeId": ALL_REFS}}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"name": "Process", "kind": "field", "attribute": "Process",
             "editorType": "cfg:BusinessProcessRef", "rect": [2, 2, 175, 25]},
        ]}],
    }
    source = tmp_path / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("// No actions\n", encoding="utf-8")
    artifact = generate(source, tmp_path / "out")
    encoded = json.loads((artifact.parent / "source/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    repeated = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8-sig"))
    for form in (encoded, repeated):
        assert next(prop["raw"][-1] for prop in form["props"] if prop["name"] == "Process") == ATOM
        assert ATOM in form["data"]["Main/Process"]["raw"][2]
