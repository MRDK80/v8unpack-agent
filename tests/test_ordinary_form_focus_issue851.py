"""Preserve keyboard-navigation settings for ordinary forms."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path):
    catalogs = tmp_path / "Catalogs"
    catalogs.mkdir()
    (catalogs / "Sample.xml").write_text("""
<MetaDataObject><Catalog><InternalInfo>
  <GeneratedType name="CatalogList.Sample">
    <TypeId>f84179a4-4f4f-4be0-b5c5-d214446cf81c</TypeId>
  </GeneratedType>
</InternalInfo><Properties><Name>Sample</Name></Properties></Catalog></MetaDataObject>
""", encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    source = tmp_path / "description.json"
    controls = [
        {"kind": "image", "name": "Picture", "rect": [10, 10, 80, 40]},
        {"kind": "table", "name": "List", "attribute": "Rows", "rect": [10, 45, 80, 100],
         "staticColumns": [
             {"name": "Code", "title": "Code", "width": 8, "data": -2},
             {"name": "Name", "title": "Name", "width": 15, "data": -3},
         ]},
        {"kind": "table", "name": "Filter", "attribute": "Builder.Отбор", "rect": [95, 10, 220, 100],
         "staticColumns": [
             {"name": "Field", "title": "Field", "width": 8, "data": 1},
             {"name": "Comparison", "title": "Comparison", "width": 12, "data": 2,
              "valueType": {"typeId": "b1b064f3-ae38-49bf-8c6d-390c65fd94af"}},
         ]},
    ]
    doc = {
        "version": 1, "title": "Focus", "size": [240, 120], "module": "module.bsl",
        "attributes": [
            {"name": "Rows", "type": {"kind": "reference", "name": "CatalogList.Sample"}},
            {"name": "Builder", "type": "cfg:ReportBuilder"},
        ],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }
    return source, doc


def _records(source, doc, output):
    source.write_text(json.dumps(doc), encoding="utf-8")
    epf = generate(source, output, source.parent)
    elements = epf.parent / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(elements.read_bytes())["data"]
    return {f"Main/{name}": data[f"Main/{name}"]["raw"] for name in ("Picture", "List", "Filter")}


def test_picture_hyperlink_and_initial_columns_round_trip(tmp_path):
    source, doc = _source(tmp_path)
    baseline = _records(source, doc, tmp_path / "base")
    picture, listing, report_filter = doc["pages"][0]["controls"]
    picture["hyperlink"] = True
    picture["tabStop"] = False
    listing["initialColumn"] = "Name"
    report_filter["initialColumn"] = "Field"
    amended = _records(source, doc, tmp_path / "amended")

    restored = deepcopy(amended)
    picture_properties = restored["Main/Picture"][2][1]
    assert picture_properties[3] == "1"
    assert picture_properties[6] == "0"
    picture_properties[3] = "0"
    picture_properties[6] = "1"
    for table, index in (("Main/List", 2), ("Main/Filter", 1)):
        header = restored[table][2][2][1][23][index][1][1][1]
        assert int(header[9]) & 0x2000
        header[9] = str(int(header[9]) & ~0x2000)
    assert restored == baseline


def test_picture_hyperlink_requires_boolean(tmp_path):
    source, doc = _source(tmp_path)
    doc["pages"][0]["controls"][0]["hyperlink"] = 1
    source.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match=r"hyperlink: expected true or false"):
        generate(source, tmp_path / "invalid", tmp_path)
