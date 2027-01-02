"""Declared input masks survive the ordinary form EPF round trip."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate


def _source(folder, controls):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Masked input", "size": [400, 200],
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
    artifact = generate(_source(folder, controls), folder / name)
    records = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    if in_sheet:
        return records["Main/Sheet"]["raw"][-1][1]
    return records["Main/Input"]["raw"]


@pytest.mark.parametrize("in_sheet", [False, True])
def test_mask_is_serialized_independently(tmp_path, in_sheet):
    field = {"kind": "field", "name": "Input", "attribute": "Text", "choiceButton": True, "readOnly": True}
    if in_sheet:
        field["placement"] = {"start": [0, 0, 5, 5], "end": [1, 0, 5, 25]}
    else:
        field["rect"] = [5, 5, 200, 30]
    baseline = _raw(tmp_path, "legacy", field, in_sheet)
    assert baseline[2][2][0][21] == '""'
    assert baseline[2][3][1][1][4] == '""'
    for index, (text, packed) in enumerate((
        ("", '""'), ("9", '"9"'), ("999999", '"999999"'), ('9"99 ', '"9""99 "'),
    )):
        actual = _raw(tmp_path, f"mask-{index}", dict(field, mask=text), in_sheet)
        expected = deepcopy(baseline)
        expected[2][2][0][21] = packed
        expected[2][3][1][1][4] = packed
        assert actual == expected


@pytest.mark.parametrize("value", [None, 42, False, "99\0"])
def test_mask_requires_a_representable_string(tmp_path, value):
    path = _source(tmp_path, [{
        "kind": "field", "name": "Input", "attribute": "Text", "rect": [0, 0, 90, 20], "mask": value,
    }])
    with pytest.raises(ValueError, match=r"mask: expected a string without NUL"):
        load_description(path)
