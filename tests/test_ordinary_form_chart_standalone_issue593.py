"""The explicit hierarchical characteristic-list provider stays independent of trees."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, *, hierarchical="true", folders="true", presentation="AsDescription",
            domain="ChartOfCharacteristicTypesList.Sample"):
    metadata = tmp_path / "ChartsOfCharacteristicTypes"
    metadata.mkdir()
    (metadata / "Sample.xml").write_text(f"""
<MetaDataObject>
  <ChartOfCharacteristicTypes>
    <InternalInfo><GeneratedType name="ChartOfCharacteristicTypesList.Sample">
      <TypeId>604cc356-884a-4879-9b99-23b23a01bc91</TypeId>
    </GeneratedType></InternalInfo>
    <Properties><Name>Sample</Name><Hierarchical>{hierarchical}</Hierarchical>
      <FoldersOnTop>{folders}</FoldersOnTop><DefaultPresentation>{presentation}</DefaultPresentation>
    </Properties>
  </ChartOfCharacteristicTypes>
</MetaDataObject>""", encoding="utf-8")
    source = tmp_path / "description.json"
    description = {
        "version": 1, "title": "Standalone characteristic list", "size": [320, 160],
        "module": "module.bsl", "mainAttribute": "Rows",
        "attributes": [{"name": "Rows", "type":
                        {"kind": "reference", "name": domain} if domain.startswith("ChartOfCharacteristicTypesList.") else domain}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "List", "attribute": "Rows", "rect": [4, 4, 300, 125]},
        ]}],
    }
    source.write_text(json.dumps(description), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source, description


def _generate_rows(source, out, metadata):
    artifact = generate(source, out, metadata)
    repeat = artifact.parent / "repeat/Form/MainForm"
    return json.loads((repeat / "Form.elem.json").read_bytes())["data"], (repeat / "Form.obj.bsl").read_bytes()


def test_standalone_provider_round_trips_without_adding_tree_or_changing_module(tmp_path):
    source, document = _source(tmp_path)
    old_rows, old_module = _generate_rows(source, tmp_path / "old", tmp_path)
    document["pages"][0]["controls"][0]["chartListProvider"] = "standalone"
    source.write_text(json.dumps(document), encoding="utf-8")
    rows, module = _generate_rows(source, tmp_path / "new", tmp_path)

    assert old_rows["Main/List"]["raw"][2][3][1] == [
        "1", "1", "0", "1", "1", "1", "1", "0", ["0"], ["1", "0"],
    ]
    assert rows["Main/List"]["raw"][2][3][1] == [
        "3", "0", "0", "1", "1", "2", "1", "0", ["0"], ["1", "0"], ["3", "1"], "1",
    ]
    assert set(rows) == set(old_rows)
    assert rows["Main/List"]["raw"][2][3][1][9] == ["1", "0"]
    assert module == old_module


@pytest.mark.parametrize(("change", "message"), [
    ({"chartListProvider": "unknown"}, "expected standalone"),
    ({"chartListProvider": True}, "expected standalone"),
    ({"chartListProvider": [3, 0, 0]}, "expected standalone"),
    ({"chartListProvider": "standalone", "tree": True}, "cannot be combined"),
    ({"chartListProvider": "standalone", "treeLink": []}, "cannot be combined"),
    ({"chartListProvider": "standalone", "providerType": "valueList"}, "directly bound"),
])
def test_invalid_standalone_mode_is_rejected_before_output(tmp_path, change, message):
    source, document = _source(tmp_path)
    document["pages"][0]["controls"][0].update(change)
    source.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(("hierarchical", "folders", "presentation"), [
    ("false", "true", "AsDescription"),
    ("true", "false", "AsDescription"),
    ("true", "true", "AsCode"),
])
def test_standalone_mode_requires_verified_hierarchical_owner(tmp_path, hierarchical, folders, presentation):
    source, document = _source(tmp_path, hierarchical=hierarchical, folders=folders, presentation=presentation)
    document["pages"][0]["controls"][0]["chartListProvider"] = "standalone"
    source.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError, match="verified hierarchical plan"):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()


def test_standalone_mode_requires_main_attribute(tmp_path):
    source, document = _source(tmp_path)
    document["pages"][0]["controls"][0]["chartListProvider"] = "standalone"
    document["attributes"].append({"name": "Other", "type": "string"})
    document["mainAttribute"] = "Other"
    source.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError, match="requires the main attribute"):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()


def test_standalone_mode_rejects_other_provider_family(tmp_path):
    source, document = _source(tmp_path, domain="valueList")
    document["pages"][0]["controls"][0]["chartListProvider"] = "standalone"
    source.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError, match="requires a characteristic-plan list"):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()
