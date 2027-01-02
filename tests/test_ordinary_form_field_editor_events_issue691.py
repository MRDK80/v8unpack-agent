"""Verify ordinary input field actions preserve original order and event codes."""

import json

from examples.ordinary_form_generator.generate import generate


def test_extended_input_field_actions_survive_round_trip(tmp_path):
    events = {
        "onChange": ("Changed", "2147483647"),
        "onBeginChoiceFromList": ("ListStart", "1"),
        "onBeginChoice": ("ChoiceStart", "2"),
        "onClear": ("Cleared", "3"),
        "onAdjust": ("Adjusted", "4"),
        "onOpen": ("Opened", "5"),
        "onChoice": ("Chosen", "7"),
        "onEndTextInput": ("TextEnded", "10"),
        "onAutoCompleteText": ("TextCompleted", "11"),
    }
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Field events", "size": [180, 90], "module": "module.bsl",
        "attributes": [{"name": "Value", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "field", "name": "Entry", "attribute": "Value", "rect": [4, 4, 150, 28],
             "events": {key: name for key, (name, _) in events.items()}},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text(
        "\n\n".join(f"Процедура {name}()\nКонецПроцедуры" for name, _ in events.values()),
        encoding="utf-8",
    )
    artifact = generate(source, tmp_path / "out")
    form = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    actions = json.loads(form.read_bytes())["data"]["Main/Entry"]["raw"][2][4]
    assert actions[0] == "9"
    assert [(action[0], action[2][1]) for action in actions[1:]] == [
        (code, f'"{name}"') for name, code in events.values()
    ]
