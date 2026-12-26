"""The choice button overrides the editor default without changing other settings."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate

EDITOR_TYPES = {"When": "date", "Count": "number", "Text": "string"}


def _source(folder, controls):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Field buttons", "size": [400, 200],
        "attributes": [{"name": name, "type": domain} for name, domain in EDITOR_TYPES.items()],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
        "module": "form.bsl",
    }), encoding="utf-8")
    (folder / "form.bsl").write_text("", encoding="utf-8")
    return source


def _read_fields(folder, variant, fields, in_sheet):
    controls = fields
    if in_sheet:
        controls = [{"kind": "tableField", "name": "Sheet", "rect": [0, 0, 390, 195], "controls": fields}]
    artifact = generate(_source(folder, controls), folder / variant)
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    if in_sheet:
        return data["Main/Sheet"]["raw"][-1][1:]
    return [data[f'Main/{field["name"]}']["raw"] for field in fields]


@pytest.mark.parametrize("in_sheet", [False, True])
def test_choice_button_changes_only_one_field_property(tmp_path, in_sheet):
    fields = []
    for index, attribute in enumerate(EDITOR_TYPES):
        field = {"kind": "field", "name": f"Input{index}", "attribute": attribute, "openButton": index == 0,
                     "readOnly": index != 1, "enabled": index != 2}
        if in_sheet:
            field["placement"] = {"start": [0, index, 5, 5], "end": [1, index, 5, 25]}
        else:
            field["rect"] = [5, 5 + 32 * index, 200, 30 + 32 * index]
        fields.append(field)
    baseline = _read_fields(tmp_path, "legacy", fields, in_sheet)
    assert [record[2][2][0][7] for record in baseline] == ["1", "1", "0"]
    for enabled in (False, True):
        new = _read_fields(tmp_path, f"button-{enabled}", [dict(field, choiceButton=enabled) for field in fields],
                           in_sheet)
        expected = deepcopy(baseline)
        for record in expected:
            record[2][2][0][7] = str(int(enabled))
        assert new == expected


@pytest.mark.parametrize("value", [0, 1, "false", None])
def test_choice_button_requires_boolean(tmp_path, value):
    path = _source(tmp_path, [{"kind": "field", "name": "Input", "attribute": "When", "rect": [0, 0, 90, 20],
                                  "choiceButton": value}])
    with pytest.raises(ValueError, match=r"choiceButton: expected a boolean"):
        load_description(path)
