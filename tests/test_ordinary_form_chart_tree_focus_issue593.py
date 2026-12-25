"""Keep the verified chart-list tree expansion and initial column independent."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, selector=34):
    metadata = tmp_path / "ChartsOfCharacteristicTypes"
    metadata.mkdir()
    (metadata / "Sample.xml").write_text("""
<MetaDataObject><ChartOfCharacteristicType><InternalInfo>
  <GeneratedType name="ChartOfCharacteristicTypesList.Sample">
    <TypeId>604cc356-884a-4879-9b99-23b23a01bc91</TypeId>
  </GeneratedType>
</InternalInfo><Properties><Name>Sample</Name></Properties></ChartOfCharacteristicType></MetaDataObject>
""", encoding="utf-8")
    domain = {"kind": "reference", "name": "ChartOfCharacteristicTypesList.Sample"}
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Characteristic list", "size": [320, 160], "module": "module.bsl",
        "attributes": [{"name": "Rows", "type": domain}, {"name": "TreeRows", "type": domain}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "List", "attribute": "Rows", "rect": [4, 4, 150, 125],
             "treeLink": {"control": "Tree", "selector": selector},
             "staticColumns": [
                 {"name": "Code", "title": "Code", "width": 12, "data": -8},
                 {"name": "Name", "title": "Name", "width": 30, "data": -9},
             ]},
            {"kind": "table", "name": "Tree", "attribute": "TreeRows", "rect": [155, 4, 300, 125],
             "tree": True, "staticColumns": [
                 {"name": "Name", "title": "Name", "width": 30, "data": -9, "showHierarchy": True},
             ]},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def _rows(source, out, metadata):
    artifact = generate(source, out, metadata)
    return json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]


@pytest.mark.parametrize("selector", [34, 35])
def test_chart_tree_state_and_initial_column_change_only_their_fields(tmp_path, selector):
    source = _source(tmp_path, selector)
    baseline = _rows(source, tmp_path / "base", tmp_path)
    doc = json.loads(source.read_text())
    listing, tree = doc["pages"][0]["controls"]
    listing["initialColumn"] = "name"  # Match the declared screen column without changing its spelling.
    tree["initialTreeRootExpanded"] = True
    source.write_text(json.dumps(doc), encoding="utf-8")
    changed = _rows(source, tmp_path / "changed", tmp_path)
    base_list, base_tree = baseline["Main/List"]["raw"], baseline["Main/Tree"]["raw"]
    new_list, new_tree = changed["Main/List"]["raw"], changed["Main/Tree"]["raw"]
    assert base_tree[2][2][1][21] == "0"
    assert new_tree[2][2][1][21] == "1"
    assert base_list[2][2][1][23][2][1][1][1][9] == "12590592"  # 0xC01E00
    assert new_list[2][2][1][23][2][1][1][1][9] == "12598784"  # +0x2000
    restored_list, restored_tree = deepcopy(new_list), deepcopy(new_tree)
    restored_list[2][2][1][23][2][1][1][1][9] = base_list[2][2][1][23][2][1][1][1][9]
    restored_tree[2][2][1][21] = base_tree[2][2][1][21]
    assert restored_list == base_list
    assert restored_tree == base_tree


def test_explicit_false_keeps_default_tree_record(tmp_path):
    source = _source(tmp_path)
    baseline = _rows(source, tmp_path / "base", tmp_path)
    doc = json.loads(source.read_text())
    doc["pages"][0]["controls"][1]["initialTreeRootExpanded"] = False
    source.write_text(json.dumps(doc), encoding="utf-8")
    changed = _rows(source, tmp_path / "false", tmp_path)
    assert changed["Main/Tree"]["raw"] == baseline["Main/Tree"]["raw"]


@pytest.mark.parametrize(("control", "setting", "value", "message"), [
    (1, "initialTreeRootExpanded", 1, "initialTreeRootExpanded: expected true or false"),
    (1, "initialTreeRootExpanded", None, "initialTreeRootExpanded: expected true or false"),
    (0, "initialTreeRootExpanded", True, "initialTreeRootExpanded: requires a characteristic-plan tree"),
    (0, "initialColumn", "Missing", "initialColumn: expected one visible"),
    (0, "initialColumn", None, "initialColumn: expected an identifier"),
    (1, "initialColumn", "Name", "initialColumn: requires a linked catalog or characteristic-plan list"),
])
def test_unverified_combinations_fail_before_build(tmp_path, control, setting, value, message):
    source = _source(tmp_path)
    doc = json.loads(source.read_text())
    doc["pages"][0]["controls"][control][setting] = value
    source.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()


def test_tree_setting_needs_the_verified_link_and_hierarchy_column(tmp_path):
    source = _source(tmp_path)
    doc = json.loads(source.read_text())
    listing, tree = doc["pages"][0]["controls"]
    tree["initialTreeRootExpanded"] = True
    del listing["treeLink"]
    source.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="initialTreeRootExpanded: requires a linked characteristic-plan list"):
        generate(source, tmp_path / "unlinked", tmp_path)
    assert not (tmp_path / "unlinked").exists()
    listing["treeLink"] = {"control": "Tree", "selector": 34}
    tree["staticColumns"][0]["showHierarchy"] = False
    source.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="initialTreeRootExpanded: requires a characteristic-plan tree"):
        generate(source, tmp_path / "no-hierarchy", tmp_path)
    assert not (tmp_path / "no-hierarchy").exists()


@pytest.mark.parametrize("column_flag", ["visible", "enabled", "systemColumn"])
def test_initial_column_rejects_hidden_disabled_or_system_column(tmp_path, column_flag):
    source = _source(tmp_path)
    doc = json.loads(source.read_text())
    listing = doc["pages"][0]["controls"][0]
    listing["initialColumn"] = "Name"
    listing["staticColumns"][1][column_flag] = column_flag == "systemColumn"
    source.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="initialColumn: expected one visible, enabled, non-system"):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()


def test_initial_column_requires_the_verified_list_link(tmp_path):
    source = _source(tmp_path)
    doc = json.loads(source.read_text())
    listing = doc["pages"][0]["controls"][0]
    listing["initialColumn"] = "Name"
    del listing["treeLink"]
    source.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError, match="initialColumn: requires a linked catalog or characteristic-plan list"):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()
