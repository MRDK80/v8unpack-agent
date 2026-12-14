"""A bound label may omit its static caption without losing binding or tooltip."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


@pytest.mark.parametrize("on_sheet", [False, True])
@pytest.mark.parametrize(("caption", "expected"), [
    ({}, ["1", "0"]),
    ({"title": ""}, ["1", "0"]),
    ({"title": " "}, ["1", "2", ['"en"', '" "'], ['"ru"', '" "']]),
    ({"title": "Literal Head"}, ["1", "2", ['"en"', '"Literal Head"'], ['"ru"', '"Literal Head"']]),
])
def test_bound_label_caption_and_tooltip_round_trip(tmp_path, on_sheet, caption, expected):
    label = {
        "kind": "label", "name": "Display", "attribute": "TextValue",
        "tooltip": "Exact hint", **caption,
    }
    if on_sheet:
        label["placement"] = {"start": [0, 0, 2, 2], "end": [1, 0, 8, 24]}
        controls = [{"kind": "tableField", "name": "Sheet", "rect": [0, 0, 300, 150], "controls": [label]}]
    else:
        label["rect"] = [5, 5, 270, 130]
        controls = [label]
    source = tmp_path / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Bound label", "size": [320, 180],
        "module": "module.bsl", "attributes": [{"name": "TextValue", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    epf = generate(source, tmp_path / "out")
    form = epf.parent / "repeat/Form/MainForm"
    elements = json.loads((form / "Form.elem.json").read_bytes())
    raw = (elements["data"]["Main/Sheet"]["raw"][-1][1] if on_sheet
           else elements["data"]["Main/Display"]["raw"])
    prop = next(item for item in elements["props"] if item["name"] == "TextValue")
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    assert raw[2][1][2] == expected
    assert raw[2][1][0][12] == ["1", "2", ['"en"', '"Exact hint"'], ['"ru"', '"Exact hint"']]
    assert layout[2][3] == ["1", [raw[1], ["1", [prop["id"]]]]]
    if not on_sheet:
        assert elements["data"]["Main/Display"]["prop"] == "TextValue"


def test_unbound_label_still_requires_title_key(tmp_path):
    source = tmp_path / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Unbound", "size": [120, 80], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "label", "name": "Display", "rect": [4, 4, 110, 24]},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="missing keys: title"):
        generate(source, tmp_path / "out")
