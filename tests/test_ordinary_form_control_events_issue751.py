"""Re-extract the native event slots of seven ordinary control classes."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

CASES = {
    "radioBtn": (5, {"onChange": 2147483647}),
    "panel": (2, {"onPageChange": 0}),
    "image": (2, {"onClick": 0}),
    "fieldHtml": (2, {"onDocumentFormed": 0, "onclick": 2, "ondragstart": 17}),
    "calendarBox": (2, {"onChange": 2147483647, "onChoice": 1,
                        "onPeriodOutput": 2, "onDragCheck": 4, "onDrag": 6}),
    "listField": (2, {"onRowActivate": 37, "onCheckChange": 17, "onChoice": 34}),
    "graphicalSchemaField": (3, {"onActivate": 1}),
}


def _description():
    controls = []
    for index, (kind, (_, codes)) in enumerate(CASES.items()):
        control = {"name": kind, "kind": kind, "rect": [10, index * 35, 180, index * 35 + 30],
                   "events": {name: f"Handler{index}_{event}" for event, name in enumerate(codes)}}
        if kind == "radioBtn":
            control.update(attribute="Choice", value=True, title="Choice")
        elif kind == "calendarBox":
            control["attribute"] = "Day"
        elif kind == "listField":
            control["attribute"] = "Items"
        elif kind == "panel":
            control["pages"] = [{"name": "First", "title": "First", "controls": []},
                                {"name": "Second", "title": "Second", "controls": []}]
        controls.append(control)
    return {"version": 1, "title": "Events", "size": [300, 300], "module": "events.bsl",
            "attributes": [{"name": "Choice", "type": "boolean"}, {"name": "Day", "type": "date"},
                           {"name": "Items", "type": "valueList"}],
            "pages": [{"name": "Main", "title": "", "controls": controls}]}


def _build(tmp_path, description, label):
    source = tmp_path / f"{label}.json"
    source.write_text(json.dumps(description), encoding="utf-8")
    procedures = (handler for control in description["pages"][0]["controls"]
                  for handler in control.get("events", {}).values())
    (tmp_path / "events.bsl").write_text(
        "".join(f"Процедура {handler}(Элемент)\nКонецПроцедуры\n" for handler in procedures),
        encoding="utf-8",
    )
    output = generate(source, tmp_path / label)
    return json.loads((output.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]


def test_all_discovered_control_events_survive_pack_and_extract(tmp_path):
    description = _description()
    data = _build(tmp_path, description, "with-events")
    for control in description["pages"][0]["controls"]:
        kind = control["kind"]
        slot, codes = CASES[kind]
        actions = data[f"Main/{kind}"]["raw"][2][slot]
        assert [(int(action[0]), action[2][1].strip('"')) for action in actions[1:]] == [
            (code, handler) for (event, handler), code in zip(control["events"].items(), codes.values())
        ]
        assert int(actions[0]) == len(codes)

    for control in description["pages"][0]["controls"]:
        control.pop("events")
    empty = _build(tmp_path, description, "without-events")
    for kind, (slot, _) in CASES.items():
        assert empty[f"Main/{kind}"]["raw"][2][slot] == ["0"]


def test_radio_event_requires_a_declared_procedure(tmp_path):
    description = _description()
    source = tmp_path / "missing.json"
    source.write_text(json.dumps(description), encoding="utf-8")
    (tmp_path / "events.bsl").write_text("// No procedures\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"events\.onChange: procedure .* missing"):
        generate(source, tmp_path / "missing")
