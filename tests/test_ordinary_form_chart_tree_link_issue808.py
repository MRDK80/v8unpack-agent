"""Keep the verified characteristic-plan list/tree provider pair."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, *, link=None, tree=True, tree_type=None):
    metadata = tmp_path / "ChartsOfCharacteristicTypes"
    metadata.mkdir()
    (metadata / "Sample.xml").write_text("""
<MetaDataObject>
  <ChartOfCharacteristicType>
    <InternalInfo><GeneratedType name="ChartOfCharacteristicTypesList.Sample">
      <TypeId>604cc356-884a-4879-9b99-23b23a01bc91</TypeId>
    </GeneratedType></InternalInfo>
    <Properties><Name>Sample</Name></Properties>
  </ChartOfCharacteristicType>
</MetaDataObject>""", encoding="utf-8")
    domain = {"kind": "reference", "name": "ChartOfCharacteristicTypesList.Sample"}
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Characteristic list", "size": [320, 160], "module": "module.bsl",
        "attributes": [
            {"name": "Rows", "type": domain},
            {"name": "TreeRows", "type": tree_type or domain},
        ],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "List", "attribute": "Rows", "rect": [4, 4, 150, 125],
             **({"treeLink": link} if link is not None else {})},
            {"kind": "table", "name": "Tree", "attribute": "TreeRows", "rect": [155, 4, 300, 125],
             **({"tree": tree} if tree is not None else {})},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize(("selector", "edit_mode", "list_flag"), [(34, "0", "1"), (35, "1", "0")])
def test_chart_list_tree_pair_round_trips_with_generated_target_id(tmp_path, selector, edit_mode, list_flag):
    source = _source(tmp_path, link={"control": "Tree", "selector": selector})
    artifact = generate(source, tmp_path / "out", tmp_path)
    rows = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    listing, tree = rows["Main/List"], rows["Main/Tree"]
    assert listing["raw"][2][3][1] == [
        "3", "0", edit_mode, "1", "1", "2", "1", "0", ["0"],
        ["1", "1", ["0", "1fd7d9d4-0172-40e8-a7c6-b17e872d8c75", ["1", tree["id"], str(selector)]]],
        ["3", "1"], list_flag,
    ]
    assert tree["raw"][2][3][1] == [
        "3", "1", "0", "1", "1", "1", "1", "0", ["0"], ["1", "0"], ["3", "1"], "0",
    ]


def test_unconfigured_chart_list_keeps_previous_provider(tmp_path):
    source = _source(tmp_path, tree=None)
    artifact = generate(source, tmp_path / "out", tmp_path)
    rows = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    assert rows["Main/List"]["raw"][2][3][1] == [
        "1", "1", "0", "1", "1", "1", "1", "0", ["0"], ["1", "0"],
    ]


@pytest.mark.parametrize(("link", "tree", "tree_type", "message"), [
    ({"control": "Missing", "selector": 34}, True, None, "expected a named table"),
    ({"control": "Tree", "path": [[4]]}, True, None, "one control with selector 34 or 35"),
    ({"control": "Tree", "selector": 34}, None, None, "expected a tree bound"),
    ({"control": "Tree", "selector": 35}, None, None, "expected a tree bound"),
    ({"control": "Tree", "selector": 34}, True, "valueList", "requires a CatalogList provider"),
])
def test_invalid_chart_pair_rejected_before_writing(tmp_path, link, tree, tree_type, message):
    source = _source(tmp_path, link=link, tree=tree, tree_type=tree_type)
    with pytest.raises(ValueError, match=message):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()
