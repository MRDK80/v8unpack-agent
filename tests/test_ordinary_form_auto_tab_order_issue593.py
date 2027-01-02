"""Keep panel traversal mode separate from explicit control tab orders."""

import json

import pytest
from v8unpack.MetaDataObject.Form.FormElements27.Panel import Panel

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, root_settings, nested_settings):
    controls = [
        {"kind": "field", "name": "Input", "rect": [12, 12, 180, 34], "attribute": "Text", "tabOrder": 8,
         "anchors": {"left": {"edge": "left", "offset": 12}, "right": {"edge": "right", "offset": -10}}},
        {"kind": "table", "name": "Table", "rect": [12, 44, 226, 126], "attribute": "Rows", "tabOrder": 17},
    ]
    panel = {
        "kind": "panel", "name": "Tabs", "rect": [8, 8, 250, 146],
        "pages": [{"name": "Primary", "title": "", "controls": controls},
                  {"name": "Extra", "title": "", "controls": []}],
        "anchors": {"left": {"edge": "left", "offset": 8}},
        **nested_settings,
    }
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Auto tab order", "size": [260, 160], "module": "module.bsl",
        "attributes": [{"name": "Text", "type": "string"}, {"name": "Rows", "type": "valueTable"}],
        "pages": [{"name": "Main", "title": "", "controls": [panel]}],
        **root_settings,
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize(("root", "nested", "expected"), [
    ({}, {}, ("1", "1")),
    ({"autoTabOrder": False}, {"autoTabOrder": True}, ("0", "1")),
    ({"autoTabOrder": True}, {"autoTabOrder": False}, ("1", "0")),
])
def test_root_and_nested_modes_round_trip(tmp_path, root, nested, expected):
    artifact = generate(_source(tmp_path, root, nested), tmp_path / "out")
    for stage in ("source", "repeat"):
        folder = artifact.parent / stage / "Form/MainForm"
        layout = json.loads((folder / "Form.json").read_bytes())["form"][0][0]
        elements = json.loads((folder / "Form.elem.json").read_bytes())["data"]
        styles = (layout[1][2][1][1], elements["Main/Tabs"]["raw"][2][1])
        offsets = [Panel.pages_offset(style) for style in styles]
        assert offsets[0] != offsets[1]
        assert tuple(style[offset + 2] for style, offset in zip(styles, offsets, strict=True)) == expected
        assert elements["Main/Tabs/-pages-"] == ["Primary", "Extra"]
        assert elements["Main/Tabs/Primary/Input"]["raw"][-3][-3] == "8"
        assert elements["Main/Tabs/Primary/Table"]["raw"][-3][-3] == "17"


@pytest.mark.parametrize("value", [None, 0, "false"])
@pytest.mark.parametrize("nested", [False, True])
def test_non_boolean_mode_is_rejected_before_build(tmp_path, value, nested):
    settings = {"autoTabOrder": value}
    root, panel = ({}, settings) if nested else (settings, {})
    source = _source(tmp_path, root, panel)
    output = tmp_path / "out"
    with pytest.raises(ValueError, match=r"\.autoTabOrder: expected true or false"):
        generate(source, output)
    assert not output.exists()
