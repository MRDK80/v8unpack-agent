"""Verify catalog tree links are resolved to the generated table ID."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, link, family="CatalogList"):
    metadata = tmp_path / "Catalogs"
    metadata.mkdir(exist_ok=True)
    (metadata / "Sample.xml").write_text("""
<MetaDataObject>
  <Catalog>
    <InternalInfo><GeneratedType name="CatalogList.Sample">
      <TypeId>4fa31cf8-1c96-4f4e-9ff9-3a4b9cd8acbf</TypeId>
    </GeneratedType></InternalInfo>
    <Properties><Name>Sample</Name></Properties>
  </Catalog>
</MetaDataObject>""", encoding="utf-8")
    domain = {"kind": "reference", "name": "CatalogList.Sample"}
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "List and tree", "size": [320, 160], "module": "module.bsl",
        "attributes": [
            {"name": "ListRows", "type": domain if family == "CatalogList" else family},
            {"name": "TreeRows", "type": domain},
        ],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "List", "attribute": "ListRows", "rect": [4, 4, 150, 125],
             "treeLink": link},
            {"kind": "panel", "name": "Container", "rect": [155, 4, 300, 125],
             "pages": [{"name": "Page", "title": "", "controls": [
                 {"kind": "table", "name": "Tree", "attribute": "TreeRows", "rect": [4, 4, 140, 110]},
             ]}]},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize("route", [{"selector": 34}, {"selector": 35}, {"path": [[1], [-60001], [-5], [-2]]}])
def test_catalog_tree_link_resolves_forward_table_inside_panel(tmp_path, route):
    source = _source(tmp_path, {"control": "tree", **route})
    artifact = generate(source, tmp_path / "out", tmp_path)
    form = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    rows = json.loads(form.read_bytes())["data"]
    table = rows["Main/Container/Page/Tree"]
    link = rows["Main/List"]["raw"][2][3][1][9]
    assert link[:2] == ["1", "1"]
    if "selector" in route:
        assert link[2] == ["1", "1fd7d9d4-0172-40e8-a7c6-b17e872d8c75",
                           ["1", table["id"], str(route["selector"])]]
    else:
        assert link[2] == ["0", "c866d8e7-76ff-4334-9d02-144f1efe5e1d",
                           ["2", str(len(route["path"])), ["1"], ["-60001"], ["-5"], ["-2"]]]
    assert table["raw"][2][3][1][9] == ["1", "0"]


def test_catalog_tree_path_records_segment_count_without_a_control_id(tmp_path):
    source = _source(tmp_path, {"path": [[4]]})
    artifact = generate(source, tmp_path / "out", tmp_path)
    form = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    table = json.loads(form.read_bytes())["data"]["Main/List"]
    assert table["raw"][2][3][1][9][2][2] == ["2", "1", ["4"]]


def test_compound_catalog_tree_links_keep_order_and_use_new_control_ids(tmp_path):
    source = _source(tmp_path, [
        {"path": [[4]]},
        {"control": "tree", "selector": 35},
    ])
    artifact = generate(source, tmp_path / "out", tmp_path)
    form = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    rows = json.loads(form.read_bytes())["data"]
    listing, tree = rows["Main/List"], rows["Main/Container/Page/Tree"]
    assert listing["raw"][2][3][1][9] == [
        "1", "2",
        ["0", "c866d8e7-76ff-4334-9d02-144f1efe5e1d", ["2", "1", ["4"]]],
        ["1", "1fd7d9d4-0172-40e8-a7c6-b17e872d8c75", ["1", tree["id"], "35"]],
    ]
    assert tree["raw"][2][3][1][9] == ["1", "0"]


def test_linked_catalog_list_preserves_initial_column_issue850(tmp_path):
    source = _source(tmp_path, {"control": "Tree", "selector": 35})
    doc = json.loads(source.read_text(encoding="utf-8"))
    listing = doc["pages"][0]["controls"][0]
    listing["staticColumns"] = [
        {"name": "Code", "title": "Code", "width": 10, "data": -8},
        {"name": "Name", "title": "Name", "width": 25, "data": -9},
    ]
    source.write_text(json.dumps(doc), encoding="utf-8")
    before = generate(source, tmp_path / "before", tmp_path)
    listing["initialColumn"] = "name"
    source.write_text(json.dumps(doc), encoding="utf-8")
    after = generate(source, tmp_path / "after", tmp_path)

    relative = "repeat/Form/MainForm/Form.elem.json"
    before_data = json.loads((before.parent / relative).read_bytes())["data"]
    after_data = json.loads((after.parent / relative).read_bytes())["data"]
    before_column = before_data["Main/List"]["raw"][2][2][1][23][2][1][1][1]
    after_column = after_data["Main/List"]["raw"][2][2][1][23][2][1][1][1]
    assert int(after_column[9]) ^ int(before_column[9]) == 0x2000
    after_column[9] = before_column[9]
    assert after_data == before_data


@pytest.mark.parametrize(("link", "family", "error"), [
    ({"control": "Missing", "selector": 35}, "CatalogList", "expected a named table"),
    ([{"control": "Tree", "selector": 34}, {"control": "Missing", "selector": 35}],
     "CatalogList", "expected a named table"),
    ({"control": "List", "selector": 35}, "CatalogList", "selector requires another named table"),
    ({"control": "Tree", "selector": 35}, "valueList", "requires a CatalogList provider"),
    ({"control": "Tree", "selector": 0}, "CatalogList", "expected 34 or 35"),
])
def test_invalid_catalog_tree_link_fails_before_writing(tmp_path, link, family, error):
    source = _source(tmp_path, link, family)
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()
