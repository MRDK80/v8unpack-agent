"""Initial control availability survives construction and round-trip unpacking."""

import json
from copy import deepcopy
from uuid import UUID

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_hello import contract_containers

# These offsets are measured in the packed record, independently of the schema.
FLAG_PATHS = {
    "button": (2, 1, 0, 1),
    "calendarBox": (2, 1, 0, 1),
    "checkBox": (2, 1, 0, 0, 1),
    "commandPanel": (2, 1, 0, 1),
    "field": (2, 2, 0, 0, 1),
    "graphicalSchemaField": (2, 0, 1),
    "group": (2, 1, 0, 1),
    "image": (2, 1, 0, 1),
    "indicator": (2, 1, 0, 1),
    "label": (2, 1, 0, 1),
    "listField": (2, 1, 0, 1),
    "panel": (2, 1, 0, 1),
    "radioBtn": (2, 2, 0, 0, 1),
    "selectField": (2, 1, 0, 1),
    "separator": (2, 1, 0, 1),
    "table": (2, 2, 0, 1),
    "tableField": (2, 8),
    "textDocumentField": (2, 0, 1),
    "trackBar": (2, 1, 0, 1),
}


def _source(folder, controls):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Availability", "size": [400, 600],
        "attributes": [{"name": "Checked", "type": "boolean"}, {"name": "Text", "type": "string"},
                       {"name": "Rows", "type": "valueTable"}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
        "module": "form.bsl",
    }), encoding="utf-8")
    (folder / "form.bsl").write_text("", encoding="utf-8")
    return source


def _control(kind, row):
    control = {"kind": kind, "name": f"W{row}", "rect": [10, 10 + 31 * row, 160, 38 + 31 * row]}
    if kind in {"label", "group", "checkBox"}:
        control["title"] = "Example"
    if kind in {"field", "selectField", "checkBox"}:
        control["attribute"] = "Checked" if kind == "checkBox" else "Text"
    if kind == "table":
        control["attribute"] = "Rows"
    if kind == "panel":
        control["pages"] = [{"name": "Inner", "title": "", "controls": []}]
    if kind == "commandPanel":
        control["commands"] = []
    return control


def _records(folder, controls, variant, in_sheet):
    layout = controls
    if in_sheet:
        layout = [{"kind": "tableField", "name": "Sheet", "rect": [5, 5, 390, 590], "controls": controls}]
    output = generate(_source(folder, layout), folder / variant)
    data = json.loads((output.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    if in_sheet:
        return data["Main/Sheet"]["raw"][-1][1:]
    return [data[f'Main/{control["name"]}']["raw"] for control in controls]


@pytest.mark.parametrize("in_sheet", [False, True])
def test_enabled_changes_only_initial_availability(tmp_path, monkeypatch, in_sheet):
    # This specimen has only one empty command panel. Use a constant identity
    # so the control records can be compared byte for byte.
    monkeypatch.setattr(contract_containers, "uuid4", lambda: UUID("73ca93fa-732a-4e16-ad82-75adb1fedfc5"))
    kinds = ("checkBox", "field", "label", "panel", "table", "tableField") if in_sheet else tuple(FLAG_PATHS)
    controls = [_control(kind, row) for row, kind in enumerate(kinds)]
    if in_sheet:
        for index, control in enumerate(controls):
            del control["rect"]
            if control["kind"] in {"panel", "tableField"}:
                control["pageSize"] = [150, 25]
            control["placement"] = {"start": [0, index, 5, 5], "end": [1, index, 5, 25]}
    omitted = _records(tmp_path, controls, "omitted", in_sheet)
    enabled = _records(tmp_path, [dict(control, enabled=True) for control in controls], "enabled", in_sheet)
    disabled = _records(tmp_path, [dict(control, enabled=False) for control in controls], "disabled", in_sheet)
    assert enabled == omitted
    for kind, original, changed in zip(kinds, omitted, disabled, strict=True):
        expected = deepcopy(original)
        path = FLAG_PATHS[kind]
        flags = expected
        for offset in path[:-1]:
            flags = flags[offset]
        assert flags[path[-1]] == "1"
        flags[path[-1]] = "0"
        assert changed == expected, kind


@pytest.mark.parametrize("value", [0, 1, "false", None])
def test_enabled_requires_a_boolean(tmp_path, value):
    path = _source(tmp_path, [dict(_control("checkBox", 0), enabled=value)])
    with pytest.raises(ValueError, match=r"controls\[0\]\.enabled: expected true or false"):
        load_description(path)


@pytest.mark.parametrize("kind", ["chart", "fieldHtml", "pivotChart"])
def test_classes_without_client_availability_reject_enabled(tmp_path, kind):
    path = _source(tmp_path, [dict(_control(kind, 0), enabled=False)])
    with pytest.raises(ValueError, match="unsupported keys: enabled"):
        load_description(path)
