"""Declared fonts round trip in field, label and group appearances."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate

KINDS = ("group", "label", "field")
ALL_OVERRIDES = {
    "name": "DejaVu Sans", "size": 6.5, "bold": False, "italic": True, "underline": False, "strikeout": True,
}


def _source(folder, controls):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Control fonts", "size": [400, 200],
        "attributes": [{"name": "Text", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
        "module": "form.bsl",
    }), encoding="utf-8")
    (folder / "form.bsl").write_text("", encoding="utf-8")
    return source


def _records(folder, variant, fields, in_sheet):
    controls = fields
    if in_sheet:
        controls = [{"kind": "tableField", "name": "Sheet", "rect": [0, 0, 390, 195], "controls": fields}]
    artifact = generate(_source(folder, controls), folder / variant)
    parts = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    if in_sheet:
        return parts["Main/Sheet"]["raw"][-1][1:]
    return [parts[f'Main/{control["name"]}']["raw"] for control in fields]


@pytest.mark.parametrize("in_sheet", [False, True])
def test_font_replaces_only_the_appearance_font(tmp_path, in_sheet):
    controls = []
    for index, kind in enumerate(KINDS):
        control = {"kind": kind, "name": f"W{index}"}
        if kind == "field":
            control["attribute"] = "Text"
        else:
            control["title"] = "Example"
        if in_sheet:
            control["placement"] = {"start": [0, index, 5, 5], "end": [1, index, 5, 25]}
        else:
            control["rect"] = [5, 5 + 32 * index, 200, 30 + 32 * index]
        controls.append(control)
    baseline = _records(tmp_path, "legacy", controls, in_sheet)
    assert _records(tmp_path, "empty-font", [dict(control, font={}) for control in controls], in_sheet) == baseline
    changed = _records(tmp_path, "override", [dict(control, font=ALL_OVERRIDES) for control in controls], in_sheet)
    expected = deepcopy(baseline)
    for control, record in zip(controls, expected, strict=True):
        appearance = record[2][2][0][0] if control["kind"] == "field" else record[2][1][0]
        appearance[4] = ["7", "3", "63", "65", "400", "1", "0", "1", '"DejaVu Sans"', "1", "100"]
    assert changed == expected


@pytest.mark.parametrize(("style_item", "reference"), [
    (-20, ["-20"]),
    ("57587c98-0585-44bc-8cb7-c8f89c25350a", ["0", "57587c98-0585-44bc-8cb7-c8f89c25350a"]),
])
def test_font_preserves_style_item_under_an_override(tmp_path, style_item, reference):
    label = {
        "kind": "label", "name": "Caption", "title": "Example", "rect": [5, 5, 160, 30],
        "font": {"styleItem": style_item, "size": 7},
    }
    artifact = generate(_source(tmp_path, [label]), tmp_path / "out")
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    font = data["Main/Caption"]["raw"][2][1][0][4]
    assert font == ["7", "2", "2", reference, "70", "1", "100"]


@pytest.mark.parametrize(("font", "key"), [
    ({"size": 7.25}, "size"),
    ({"size": 0}, "size"),
    ({"size": True}, "size"),
    ({"bold": 1}, "bold"),
    ({"italic": None}, "italic"),
    ({"name": ""}, "name"),
    ({"styleItem": 0}, "styleItem"),
    ({"styleItem": "invalid"}, "styleItem"),
])
def test_font_validation_is_typed(tmp_path, font, key):
    path = _source(tmp_path, [{
        "kind": "group", "name": "Frame", "title": "Example", "rect": [0, 0, 90, 60], "font": font,
    }])
    with pytest.raises(ValueError, match=rf"font\.{key}:"):
        load_description(path)
