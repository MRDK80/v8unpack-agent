"""A declared clear button survives EPF packing on page and sheet fields."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate


def _fields(tmp_path, name, options, in_sheet):
    fields = [
        {"kind": "field", "name": "Period", "attribute": "Period", "choiceButton": True,
         "openButton": False, **options},
        {"kind": "field", "name": "Detail", "attribute": "Detail", "choiceButton": True},
    ]
    for index, field in enumerate(fields):
        if in_sheet:
            field["placement"] = {"start": [0, index, 5, 5], "end": [1, index, 5, 25]}
        else:
            field["rect"] = [5, 5 + 32 * index, 200, 30 + 32 * index]
    controls = ([{"kind": "tableField", "name": "Sheet", "rect": [0, 0, 390, 195],
                  "controls": fields}] if in_sheet else fields)
    source = tmp_path / f"{name}.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Clear buttons", "size": [400, 200],
        "attributes": [{"name": field, "type": "string"} for field in ("Period", "Detail")],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
        "module": "form.bsl",
    }), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("", encoding="utf-8")
    artifact = generate(source, tmp_path / name)
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    if in_sheet:
        return data["Main/Sheet"]["raw"][-1][1:]
    return [data[f'Main/{field["name"]}']["raw"] for field in fields]


@pytest.mark.parametrize("in_sheet", [False, True])
def test_clear_button_changes_only_its_wire_property(tmp_path, in_sheet):
    baseline = _fields(tmp_path, "baseline", {}, in_sheet)
    assert [record[2][2][0][8] for record in baseline] == ["0", "0"]
    for enabled in (False, True):
        actual = _fields(tmp_path, f"clear-{enabled}", {"clearButton": enabled}, in_sheet)
        expected = deepcopy(baseline)
        expected[0][2][2][0][8] = str(int(enabled))
        assert actual == expected


@pytest.mark.parametrize("value", [0, 1, "true", None])
def test_clear_button_requires_boolean(tmp_path, value):
    source = tmp_path / "invalid.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Invalid", "size": [200, 100],
        "attributes": [{"name": "Value", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "field", "name": "Input", "attribute": "Value", "rect": [0, 0, 90, 20],
             "clearButton": value},
        ]}],
        "module": "form.bsl",
    }), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match=r"clearButton: expected a boolean"):
        load_description(source)
