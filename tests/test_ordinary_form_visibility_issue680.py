"""Verify ordinary visibility stays independent of enabled and cell placement."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _description(tmp_path, *, button_visible=False):
    child = {"kind": "button", "name": "CellButton", "title": "Cell",
             "placement": {"start": [0, 0, 0, 0], "end": [1, 1, 0, 0], "visible": False}}
    controls = [
        {"kind": "button", "name": "Press", "title": "Press", "rect": [10, 10, 130, 32],
         "visible": button_visible, "enabled": True},
        {"kind": "commandPanel", "name": "Commands", "rect": [10, 40, 130, 68],
         "commands": [], "visible": False},
        {"kind": "image", "name": "Picture", "rect": [10, 70, 130, 100], "enabled": False},
        {"kind": "tableField", "name": "Sheet", "rect": [10, 110, 150, 210], "controls": [child]},
    ]
    path = tmp_path / "description.json"
    path.write_text(json.dumps({
        "version": 1, "title": "Visibility", "size": [180, 240], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return path


def test_visibility_sets_only_native_placement_flag(tmp_path):
    artifact = generate(_description(tmp_path), tmp_path / "out")
    rows = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    press, commands, picture, sheet = (rows[f"Main/{name}"]["raw"]
                                       for name in ("Press", "Commands", "Picture", "Sheet"))
    assert [record[-3][5] for record in (press, commands, picture, sheet)] == ["0", "0", "1", "1"]
    assert press[2][1][0][1] == "1"
    assert picture[2][1][0][1] == "0"
    assert sheet[-1][1][-3][0] == "3"
    assert sheet[-1][1][-3][10] == "0"


def test_invalid_visibility_fails_before_writing(tmp_path):
    source = _description(tmp_path, button_visible=0)
    with pytest.raises(ValueError, match=r"\.visible: expected true or false"):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()
