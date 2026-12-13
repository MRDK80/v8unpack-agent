"""Choosing from a list leaves input field type and independent flags intact."""

import json

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate


def _source(folder, controls):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Field modes", "size": [400, 200], "module": "module.bsl",
        "attributes": [{"name": "Any", "type": []}, {"name": "Number", "type": "number"}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source


def _configs(folder, variant, fields, in_sheet):
    controls = fields
    if in_sheet:
        controls = [{"kind": "tableField", "name": "Sheet", "rect": [0, 0, 390, 195], "controls": fields}]
    artifact = generate(_source(folder, controls), folder / variant)
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    if in_sheet:
        return [raw[2] for raw in data["Main/Sheet"]["raw"][-1][1:]]
    return [data[f'Main/{field["name"]}']["raw"][2] for field in fields]


@pytest.mark.parametrize("in_sheet", [False, True])
def test_choice_mode_is_independent_of_editor_and_button(tmp_path, in_sheet):
    fields = []
    for index, attribute in enumerate(("Any", "Number")):
        field = {
            "kind": "field", "name": f"Input{index}", "attribute": attribute,
            "choiceButton": index == 0, "openButton": index != 0,
        }
        if in_sheet:
            field["placement"] = {"start": [0, index, 5, 5], "end": [1, index, 5, 25]}
        else:
            field["rect"] = [5, 5 + 32 * index, 200, 30 + 32 * index]
        fields.append(field)
    before = _configs(tmp_path, "legacy", fields, in_sheet)
    assert [c[1] for c in before] == [['"Pattern"'], ['"Pattern"', ['"N"']]]
    assert [c[2][0][7] for c in before] == ["1", "0"]
    assert [c[9] for c in before] == ["0", "0"]
    off = _configs(tmp_path, "off", [dict(field, choiceFromList=False) for field in fields], in_sheet)
    on = _configs(tmp_path, "on", [dict(field, choiceFromList=True) for field in fields], in_sheet)
    assert before == off
    assert [c[9] for c in on] == ["1", "1"]
    for config in on:
        config[9] = "0"
    assert on == before


@pytest.mark.parametrize("value", [0, 1, "false", None])
def test_choice_mode_requires_boolean(tmp_path, value):
    path = _source(tmp_path, [{"kind": "field", "name": "Input", "attribute": "Any",
                               "rect": [0, 0, 90, 20], "choiceFromList": value}])
    with pytest.raises(ValueError, match=r"\.choiceFromList: expected true or false"):
        load_description(path)
