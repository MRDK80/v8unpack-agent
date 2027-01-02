"""Round-trip the direct settings paths and accounting record set from BP."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_COMPOSER = "cab0d12b-3c88-4993-8edc-8c3827cadc7d"
_STRUCTURE = "3c72ff56-7e04-4385-bc03-92d4bd6c351c"
_SELECTION = "a549d202-3b0a-420b-ab2b-6b396fd38da2"
_REGISTER = "83ce5d45-1c26-4be5-b96f-ca37b34b7e3a"


@pytest.mark.parametrize(("path", "parents", "type_id", "provider"), [
    ([0, 4], [_COMPOSER, _STRUCTURE], "93de27ad-a2d8-4b10-a82b-483c9b0648fe",
     ["de52c514-c814-4fe9-9ce1-6c80734b7bc2", ["2", "0"]]),
    ([0, 6], [_COMPOSER, _STRUCTURE], "58f85874-8948-4976-b0a6-b1b5fee095ba",
     ["93c7a11a-e116-40d6-a99d-5ef45c7d3ca6", ["1"]]),
    ([0, 2, 0], [_COMPOSER, _STRUCTURE, _SELECTION], "9d9f5b23-a154-4b09-8a43-d8f7cbcff42e",
     ["52443d85-454a-4d26-8c5d-e0fc71a8e23b", ["2", "0"]]),
    ([], [], _REGISTER, ["63a08578-32d4-41fc-ae5b-89b36c2d1302", ["2", "0", "1", ["0", "1"]]]),
])
def test_bp_table_provider_preserves_binding_type_and_copyinfo(tmp_path, path, parents, type_id, provider):
    metadata = tmp_path / "metadata"
    metadata.mkdir()
    (metadata / "Demo.xml").write_text(
        '<MetaDataObject><AccountingRegister><Properties><Name>Demo</Name></Properties>'
        '<InternalInfo><GeneratedType name="AccountingRegisterRecordSet.Demo">'
        f'<TypeId>{_REGISTER}</TypeId></GeneratedType></InternalInfo>'
        '</AccountingRegister></MetaDataObject>', encoding="utf-8",
    )
    root_type = ("dcsset:SettingsComposer" if path else
                 {"kind": "reference", "name": "AccountingRegisterRecordSet.Demo"})
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "BP table", "size": [180, 90], "module": "module.bsl",
        "attributes": [{"name": "Data", "type": root_type}],
        "pages": [{"name": "Main", "title": "", "controls": [{
            "kind": "table", "name": "Grid", "rect": [4, 4, 175, 85],
            "attribute": {"root": "Data", "path": path} if path else "Data",
        }]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    artifact = generate(source, tmp_path / "out", metadata)
    repeat = artifact.parent / "repeat"
    form = repeat / "Form/MainForm"
    elements = json.loads((form / "Form.elem.json").read_bytes())
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    table = elements["data"]["Main/Grid"]
    root, = (prop for prop in elements["props"] if prop["name"] == "Data")
    steps = [[str(step)] for step in path]
    assert dict(layout[2][3][1:])[table["id"]] == [str(1 + len(path)), [root["id"]], *steps]
    assert table["raw"][2][1] == ['"Pattern"', ['"#"', type_id]]
    assert table["raw"][2][3] == provider
    if path:
        copyinfo = json.loads((repeat / "ExternalDataProcessor.json").read_bytes())["copyinfo"][0][3]
        assert all([step, parent, step] in copyinfo for step, parent in zip(steps, parents))
