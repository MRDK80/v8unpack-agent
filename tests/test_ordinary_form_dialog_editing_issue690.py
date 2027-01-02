"""Preserve independent ordinary list provider settings for dialog editing."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_METADATA = {
    "InformationRegister": "4fa31cf8-1c96-4f4e-9ff9-3a4b9cd8acbf",
    "Catalog": "6e169065-04e6-4bfc-bfc6-9f8c52fe3147",
}


def _source(tmp_path, settings):
    for kind, uid in _METADATA.items():
        root = tmp_path / (kind + "s")
        root.mkdir(exist_ok=True)
        (root / "Sample.xml").write_text(f"""
<MetaDataObject>
  <{kind}>
    <InternalInfo><GeneratedType name="{kind}List.Sample"><TypeId>{uid}</TypeId></GeneratedType></InternalInfo>
    <Properties><Name>Sample</Name></Properties>
  </{kind}>
</MetaDataObject>""", encoding="utf-8")
    attributes = []
    controls = []
    for index, (kind, flags) in enumerate(settings):
        domain = {"kind": "reference", "name": f"{kind}List.Sample"} if kind in _METADATA else kind
        attributes.append({"name": f"Rows{index}", "type": domain})
        controls.append({"kind": "table", "name": f"Grid{index}", "attribute": f"Rows{index}",
                         "rect": [4, 4, 125, 80], **flags})
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "List editing", "size": [180, 90], "module": "module.bsl",
        "attributes": attributes, "mainAttribute": None,
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def test_list_editing_flags_are_independent(tmp_path):
    register = "InformationRegister"
    source = _source(tmp_path, [
        (register, {"editMode": "list", "dialogEditCommand": False}),
        (register, {"editMode": "dialog", "dialogEditCommand": False}),
        (register, {"editMode": "list", "dialogEditCommand": True}),
        (register, {"editMode": "dialog", "dialogEditCommand": True}),
        (register, {}),
        ("Catalog", {"dialogEditCommand": True}),
        ("Catalog", {"dialogEditCommand": False}),
    ])
    artifact = generate(source, tmp_path / "out", tmp_path)
    repeat = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    rows = json.loads(repeat.read_bytes())["data"]
    configs = [rows[f"Main/Grid{index}"]["raw"][2][3][1] for index in range(7)]
    assert [(cfg[1], cfg[3]) for cfg in configs[:5]] == [
        ("0", "0"), ("1", "0"), ("0", "1"), ("1", "1"), ("0", "0"),
    ]
    for cfg in configs[:4]:
        cfg[1] = cfg[3] = "0"
        assert cfg == configs[4]
    assert configs[5][7] == "1" and configs[6][7] == "0"
    configs[5][7] = "0"
    assert configs[5] == configs[6]


def test_catalog_edit_mode_and_dialog_command_remain_independent(tmp_path):
    matrix = [(mode, allowed) for mode in ("list", "dialog") for allowed in (False, True)]
    source = _source(tmp_path, [
        *(("Catalog", {"editMode": mode, "dialogEditCommand": allowed}) for mode, allowed in matrix),
        ("Catalog", {}),
    ])
    artifact = generate(source, tmp_path / "out", tmp_path)
    repeat = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    rows = json.loads(repeat.read_bytes())["data"]
    configs = [rows[f"Main/Grid{index}"]["raw"][2][3][1] for index in range(5)]
    assert [(cfg[2], cfg[7]) for cfg in configs] == [("0", "0"), ("0", "1"), ("1", "0"), ("1", "1"), ("0", "0")]
    for config in configs[:4]:
        config[2] = config[7] = "0"
        assert config == configs[4]


def test_catalog_list_provider_formats_preserve_independent_flags(tmp_path):
    source = _source(tmp_path, [
        ("Catalog", {"editMode": "dialog"}),
        ("Catalog", {"editMode": "dialog", "catalogListProviderFormat": 12}),
        ("Catalog", {"catalogListProviderFormat": 12, "tree": True, "hierarchicalView": False,
                     "dialogEditCommand": True, "treeLink": {"control": "Grid1", "selector": 35}}),
        ("Catalog", {"editMode": "dialog", "catalogListProviderFormat": 10}),
    ])
    artifact = generate(source, tmp_path / "out", tmp_path)
    repeat = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    rows = json.loads(repeat.read_bytes())["data"]
    providers = [rows[f"Main/Grid{index}"]["raw"][2][3] for index in range(4)]
    assert {provider[0] for provider in providers} == {"99f52caa-7b96-4bd4-a649-aedbd230a555"}
    legacy = ["10", "0", "1", "1", "1", "2", "1", "0", ["0"], ["1", "0"]]
    assert providers[0][1] == providers[3][1] == legacy
    assert providers[1][1] == ["12", *legacy[1:], ["3", "1"], "0"]
    link = ["1", "1fd7d9d4-0172-40e8-a7c6-b17e872d8c75", ["1", rows["Main/Grid1"]["id"], "35"]]
    assert providers[2][1] == [
        "12", "1", "0", "0", "1", "2", "1", "1", ["0"], ["1", "1", link], ["3", "1"], "0",
    ]


@pytest.mark.parametrize(("kind", "flags", "error"), [
    ("valueList", {"editMode": "dialog"}, "requires an InformationRegisterList or CatalogList provider"),
    ("InformationRegister", {"editMode": "auto"}, "expected list or dialog"),
    ("valueList", {"dialogEditCommand": True}, "requires an InformationRegisterList or CatalogList provider"),
    ("valueList", {"catalogListProviderFormat": 12}, "catalogListProviderFormat: requires a CatalogList provider"),
    ("Catalog", {"catalogListProviderFormat": "12"}, "catalogListProviderFormat: expected 10 or 12"),
    ("Catalog", {"catalogListProviderFormat": 11}, "catalogListProviderFormat: expected 10 or 12"),
])
def test_wrong_provider_or_edit_mode_fails_before_writing(tmp_path, kind, flags, error):
    source = _source(tmp_path, [(kind, flags)])
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()
