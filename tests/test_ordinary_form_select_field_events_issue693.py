"""Verify ordinary selection fields preserve all five supported actions."""

import json

from examples.ordinary_form_generator.generate import generate


def test_select_field_actions_survive_round_trip_with_or_without_binding(tmp_path):
    events = {
        "onChange": ("Changed", "2147483647"),
        "onBeginChoiceFromList": ("ListStart", "1"),
        "onClear": ("Cleared", "3"),
        "onOpen": ("Opened", "5"),
        "onChoice": ("Chosen", "7"),
    }
    actions = {key: name for key, (name, _) in events.items()}
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Select events", "size": [180, 90], "module": "module.bsl",
        "attributes": [{"name": "Value", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "selectField", "name": "Bound", "attribute": "Value", "rect": [4, 4, 150, 28],
             "events": actions, "openButton": True},
            {"kind": "selectField", "name": "Unbound", "rect": [4, 35, 150, 58], "events": actions,
             "openButton": True},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text(
        "\n\n".join(f"Процедура {name}()\nКонецПроцедуры" for name, _ in events.values()),
        encoding="utf-8",
    )
    artifact = generate(source, tmp_path / "out")
    form = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    rows = json.loads(form.read_bytes())["data"]
    expected = [(code, f'"{name}"') for name, code in events.values()]
    for name in ("Bound", "Unbound"):
        config = rows[f"Main/{name}"]["raw"][2]
        assert config[1][10] == "1"
        assert config[2][0] == "5"
        assert [(action[0], action[2][1]) for action in config[2][1:]] == expected
