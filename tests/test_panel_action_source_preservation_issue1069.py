"""Preserve unusable native source references during a structural transfer."""

import json

import pytest
from test_explicit_menu_issue593 import _write_description

from examples.ordinary_form_generator.generate import generate


@pytest.mark.parametrize(
    ("source", "auto_fill"), [({"missingId": 3}, True), ({"self": True}, False)],
)
def test_preserved_native_panel_source_roundtrip(tmp_path, source, auto_fill):
    panel = {
        "kind": "commandPanel", "name": "Bar", "rect": [4, 4, 175, 30],
        "commands": [{"name": "Run", "title": "Run", "handler": "DoWork"}],
        "actionSource": source, "autoFill": auto_fill,
    }
    path = _write_description(tmp_path, panel)
    document = json.loads(path.read_bytes())
    document["pages"][0]["controls"].append({
        "kind": "label", "name": "Adjacent", "title": "Adjacent", "rect": [4, 35, 175, 50],
    })
    path.write_text(json.dumps(document), encoding="utf-8")
    artifact = generate(path, tmp_path / "build")
    output = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    controls = json.loads(output.read_bytes())["data"]
    raw = controls["Main/Bar"]["raw"]
    assert raw[2][1][3] == str(int(auto_fill))
    assert raw[2][1][7][4] == "1"
    if auto_fill:
        assert raw[-2][2] == "3"
        assert all(control.get("id") != "3" for control in controls.values() if isinstance(control, dict))
    else:
        assert raw[-2][2] == controls["Main/Bar"]["id"]


def test_preserved_missing_source_rejects_assigned_id(tmp_path):
    panel = {"kind": "commandPanel", "name": "Bar", "rect": [4, 4, 175, 30], "commands": [],
             "actionSource": {"missingId": 3}, "autoFill": True}
    path = _write_description(tmp_path, panel)
    document = json.loads(path.read_bytes())
    document["nativeControlIds"] = [{"key": "Bar", "id": 3}]
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(ValueError, match=r"missing source ID 3 is assigned"):
        generate(path, tmp_path / "build")
