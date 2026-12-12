"""Multiline input is serialized in the text-format profile of an ordinary field."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate


def _source(folder, controls):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Multiline input", "size": [400, 200],
        "attributes": [{"name": "Text", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
        "module": "form.bsl",
    }), encoding="utf-8")
    (folder / "form.bsl").write_text("", encoding="utf-8")
    return source


def _raw(folder, name, field, in_sheet):
    controls = [field]
    if in_sheet:
        controls = [{"kind": "tableField", "name": "Sheet", "rect": [0, 0, 390, 195], "controls": controls}]
    output = generate(_source(folder, controls), folder / name)
    records = json.loads((output.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    if in_sheet:
        return records["Main/Sheet"]["raw"][-1][1]
    return records["Main/Input"]["raw"]


@pytest.mark.parametrize("in_sheet", [False, True])
def test_multiline_changes_only_the_text_format_flag(tmp_path, in_sheet):
    field = {"kind": "field", "name": "Input", "attribute": "Text", "mask": "999999",
             "enabled": False, "choiceButton": True, "readOnly": True}
    if in_sheet:
        field["placement"] = {"start": [0, 0, 5, 5], "end": [1, 0, 5, 75]}
    else:
        field["rect"] = [5, 5, 200, 80]
    baseline = _raw(tmp_path, "legacy", field, in_sheet)
    assert baseline[2][3][1][1][3] == "0"
    assert _raw(tmp_path, "single", dict(field, multiline=False), in_sheet) == baseline
    expected = deepcopy(baseline)
    expected[2][3][1][1][3] = "1"
    assert _raw(tmp_path, "multi", dict(field, multiline=True), in_sheet) == expected


@pytest.mark.parametrize("value", [None, 0, 1, "true"])
def test_multiline_requires_boolean(tmp_path, value):
    path = _source(tmp_path, [{
        "kind": "field", "name": "Input", "attribute": "Text", "rect": [0, 0, 90, 60], "multiline": value,
    }])
    with pytest.raises(ValueError, match=r"multiline: expected a boolean"):
        load_description(path)
