"""Preserve repeated ordinary menu names that refer to different actions."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, key):
    controls = [{
        "kind": "commandPanel", "name": "Bar", "rect": [4, 4, 175, 30],
        "buttonAlignment": "center", "buttonFrameFlags": 4,
        "commands": [
            {"name": "Run", "title": {"ru": "First"}, "handler": "FirstAction", "key": "FirstItem",
             "tooltip": {"ru": "First tooltip"}, "actionTitle": {"ru": "First action"}, "overrideTitle": False},
            {"name": "Other", "title": {"ru": "Other"}, "handler": "FirstAction"},
            {"name": "Run", "title": {"ru": "Last"}, "handler": "LastAction", "key": key},
        ],
    }]
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Sample", "size": [180, 90], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text(
        "Процедура FirstAction()\nКонецПроцедуры\nПроцедура LastAction()\nКонецПроцедуры\n", encoding="utf-8",
    )
    return source


def test_repeated_menu_names_keep_their_own_caption_and_action(tmp_path):
    artifact = generate(_source(tmp_path, "LastItem"), tmp_path / "out")
    extracted = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    panel = extracted["Main/Bar"]["raw"][2][1]
    assert panel[0][11][3] == "4"
    assert panel[4] == "1"
    section = panel[7]
    definitions = {action[1]: action for action in section[5:8]}
    menu = section[9]
    items = list(zip(menu[5:-1:2], menu[6:-1:2], strict=True))
    assert len({key for key, _ in items}) == 3
    first_key, first_item = items[0]
    assert first_item[5] == "0"
    assert definitions[first_key][4][2][2] == ["1", "1", ['"ru"', '"First action"']]
    assert definitions[first_key][6] == ["1", "1", ['"ru"', '"First tooltip"']]
    assert [(item[1], item[4][2][1], definitions[key][4][1]) for key, item in items] == [
        ('"Run"', '"First"', '"FirstAction"'),
        ('"Other"', '"Other"', '"FirstAction"'),
        ('"Run"', '"Last"', '"LastAction"'),
    ]


@pytest.mark.parametrize(("key", "message"), [
    ("firstitem", "duplicate name 'firstitem'"),
    ("Other", "duplicate name 'Other'"),
    (42, "expected"),
])
def test_action_keys_must_be_distinct_valid_identifiers(tmp_path, key, message):
    with pytest.raises(ValueError, match=message):
        generate(_source(tmp_path, key), tmp_path / "out")
    assert not (tmp_path / "out").exists()
