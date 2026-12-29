"""Round-trip a table bound directly to an accumulation register record set."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_RECORD_SET = "4f19f9dc-4cd8-4e28-b5fb-6218efb5b033"
_RECORD_SET_TYPE = {"kind": "reference", "name": "AccumulationRegisterRecordSet.Demo"}
_RECORD_TYPE = {"kind": "reference", "name": "AccumulationRegisterRecord.Demo"}


@pytest.fixture
def register_metadata(tmp_path):
    metadata = tmp_path / "metadata"
    metadata.mkdir()
    (metadata / "Demo.xml").write_text(
        '<MetaDataObject><AccumulationRegister><Properties><Name>Demo</Name></Properties>'
        '<InternalInfo><GeneratedType name="AccumulationRegisterRecordSet.Demo">'
        f'<TypeId>{_RECORD_SET}</TypeId></GeneratedType>'
        '<GeneratedType name="AccumulationRegisterRecord.Demo">'
        '<TypeId>f04e7b80-5d49-4ec1-9ae0-1abc770869f7</TypeId></GeneratedType></InternalInfo>'
        '</AccumulationRegister></MetaDataObject>', encoding="utf-8",
    )
    return metadata


def _description(folder, data_type):
    source = folder / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Accumulation register", "size": [180, 90], "module": "module.bsl",
        "attributes": [{"name": "Records", "type": data_type}],
        "pages": [{"name": "Main", "title": "", "controls": [{
            "kind": "table", "name": "Grid", "rect": [4, 4, 175, 85], "attribute": "Records",
        }]}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source


def test_accumulation_record_set_preserves_binding_type_and_provider(tmp_path, register_metadata):
    artifact = generate(_description(tmp_path, _RECORD_SET_TYPE), tmp_path / "out", register_metadata)
    repeat = artifact.parent / "repeat/Form/MainForm"
    elements = json.loads((repeat / "Form.elem.json").read_bytes())
    layout = json.loads((repeat / "Form.json").read_bytes())["form"][0][0]
    table = elements["data"]["Main/Grid"]
    root, = (prop for prop in elements["props"] if prop["name"] == "Records")
    assert dict(layout[2][3][1:])[table["id"]] == ["1", [root["id"]]]
    assert table["raw"][2][1] == root["raw"][-1] == ['"Pattern"', ['"#"', _RECORD_SET]]
    assert table["raw"][2][3] == ["ab2ec9e3-2af6-11d6-a3c7-0050bae0a776", ["6", "0", "1", ["0", "1"]]]


@pytest.mark.parametrize("data_type", [_RECORD_TYPE, [_RECORD_SET_TYPE, "string"]], ids=["record", "union"])
def test_accumulation_table_rejects_record_and_union_types(tmp_path, register_metadata, data_type):
    with pytest.raises(ValueError, match=r"attribute: no ordinary table provider for this type"):
        generate(_description(tmp_path, data_type), tmp_path / "out", register_metadata)
    assert not (tmp_path / "out").exists()
