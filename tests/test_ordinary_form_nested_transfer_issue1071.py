"""Transfer confirmed native widget bindings through the ordinary form generator."""

import json

import pytest

from examples.ordinary_form_generator.bindings import BindingResolver
from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.generated_types import MetadataExport
from examples.ordinary_form_generator.type_patterns import parse_domain

CATALOG = "abbb4970-c6a1-4d3e-860f-d63ce4df93dc"
REPORT = "67d5353e-8273-4431-92d8-cad58b00bfd4"
VARIANTS = "c50a20ea-4714-44bb-8c31-370a93692000"
SELECTION = "4652c4ec-1d1d-4af4-b835-e33fcb43af8c"
SELECTION_ITEM = "3bffcd36-90c6-4cac-958f-ee9b65288c98"
CASES = [
    ("checkBox", "CatalogList.Demo", ["4", ["0"], ["-60001"], ["-5"], ["-3"]],
     [CATALOG, SELECTION, SELECTION_ITEM], "boolean"),
    ("listField", "ReportObject.Demo", ["2", ["9"], ["0", VARIANTS]],
     [REPORT], "valueList"),
]


@pytest.fixture
def metadata(tmp_path):
    (tmp_path / "Catalog.xml").write_text(f"""
    <MetaDataObject><Catalog><InternalInfo><GeneratedType name="CatalogList.Demo">
    <TypeId>{CATALOG}</TypeId></GeneratedType></InternalInfo><Properties><Name>Demo</Name>
    <Owners><Item>Catalog.Parent</Item></Owners></Properties></Catalog></MetaDataObject>""")
    (tmp_path / "Report.xml").write_text(f"""
    <MetaDataObject><Report><InternalInfo><GeneratedType name="ReportObject.Demo">
    <TypeId>{REPORT}</TypeId></GeneratedType></InternalInfo><Properties><Name>Demo</Name></Properties>
    <ChildObjects><Attribute uuid="{VARIANTS}"><Properties><Name>Variants</Name>
    <Type><Type>v8:ValueListType</Type></Type></Properties></Attribute></ChildObjects></Report></MetaDataObject>""")
    return MetadataExport(tmp_path)


@pytest.mark.parametrize(("kind", "reference", "wire", "parents", "terminal"), CASES)
def test_transfer_and_reextract_nested_control(tmp_path, metadata, kind, reference, wire, parents, terminal):
    root_type = {"kind": "reference", "name": reference}
    resolver = BindingResolver({"Root": parse_domain(root_type, metadata, "Root")}, metadata, [])
    binding = resolver.transfer_native_widget(kind, "Root", wire[1][0], wire, "Widget.attribute")
    assert binding is not None
    resolved = resolver.resolve(binding, "Widget.attribute")
    assert resolved.domain == parse_domain(terminal, metadata, "Widget.attribute")
    assert resolved.parents == tuple((owner,) for owner in parents)

    control = {"kind": kind, "name": "Widget", "rect": [3, 5, 120, 25], "attribute": binding}
    if kind == "checkBox":
        control["title"] = "Widget"
    spec = {"version": 1, "title": "", "size": [180, 90], "module": "module.bsl",
            "attributes": [{"name": "Root", "type": root_type}],
            "pages": [{"name": "Main", "title": "", "controls": [control]}]}
    module = "// Synthetic transfer\n"
    (tmp_path / "module.bsl").write_text(module)
    description = tmp_path / "description.json"
    description.write_text(json.dumps(spec))
    artifact = generate(description, tmp_path / "generated", metadata)
    output = artifact.parent / "repeat"
    form_dir = output / "Form/MainForm"
    form = json.loads((form_dir / "Form.json").read_bytes())["form"][0][0]
    table = json.loads((form_dir / "Form.elem.json").read_bytes())
    [root] = [prop for prop in table["props"] if prop["name"] == "Root"]
    actual = dict(form[2][3][1:])[table["data"]["Main/Widget"]["id"]]
    assert actual == [wire[0], [root["id"]], *wire[2:]]
    properties = json.loads((output / "ExternalDataProcessor.json").read_bytes())["copyinfo"][0][3]
    for selector, parent in zip(wire[2:], parents):
        assert [selector, parent, selector] in properties
    assert (form_dir / "Form.obj.bsl").read_text(encoding="utf-8-sig") == module

    control["attribute"] = dict(binding, type="string")
    description.write_text(json.dumps(spec))
    message = "checkBox requires a boolean attribute" if kind == "checkBox" else "terminal metadata member"
    with pytest.raises(ValueError, match=message):
        generate(description, tmp_path / "invalid", metadata)
    assert not (tmp_path / "invalid").exists()


@pytest.mark.parametrize(("kind", "reference", "wire", "root_id"), [
    ("checkBox", "CatalogList.Demo", ["4", ["0"], ["-60001"], ["-5"], ["-3"]], "1"),
    ("checkBox", "CatalogList.Demo", ["4", ["0"], ["-60001"], ["-5"], ["-2"]], "0"),
    ("checkBox", "ReportObject.Demo", ["4", ["0"], ["-60001"], ["-5"], ["-3"]], "0"),
    ("listField", "ReportObject.Demo", ["2", ["9"], ["0", CATALOG]], "9"),
    ("listField", "ReportObject.Demo", ["1", ["9"]], "9"),
    ("field", "ReportObject.Demo", ["2", ["9"], ["0", VARIANTS]], "9"),
])
def test_leave_unconfirmed_bindings_to_caller(metadata, kind, reference, wire, root_id):
    root = parse_domain({"kind": "reference", "name": reference}, metadata, "Root")
    resolver = BindingResolver({"Root": root}, metadata, [])
    assert resolver.transfer_native_widget(kind, "Root", root_id, wire, "Widget.attribute") is None
