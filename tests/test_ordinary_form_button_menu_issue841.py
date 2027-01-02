"""Verify that an ordinary button can carry its own command collection."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_COMMANDS = [
    {"name": "Refresh", "title": "Refresh", "handler": "Run"},
    {"kind": "separator", "name": "Divider"},
    {"name": "Inspect", "title": "Inspect", "handler": "Read"},
]


def _source(tmp_path, **options):
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Menus", "size": [250, 130], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "button", "name": "Menu", "rect": [4, 4, 100, 30], **options},
            {"kind": "button", "name": "Direct", "rect": [110, 4, 200, 30], "events": {"onClick": "Run"}},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text(
        "Процедура Run(Кнопка)\nКонецПроцедуры\nПроцедура Read(Кнопка)\nКонецПроцедуры\n",
        encoding="utf-8",
    )
    return source


def test_button_round_trip_retains_menu_collection_and_handler_links(tmp_path):
    artifact = generate(_source(tmp_path, commands=_COMMANDS), tmp_path / "out")
    repeated = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(repeated.read_bytes())["data"]
    menu = data["Main/Menu"]["raw"]
    direct = data["Main/Direct"]["raw"]
    assert menu[0] == direct[0] == "6ff79819-710e-4145-97cd-1618da79e3e2"
    assert menu[2][1][1] == "10"
    assert menu[2][1][11] == "1"
    assert menu[2][2] == ["0"]
    assert direct[2][1][1] == "14"
    assert direct[2][2][1][2][:2] == ["3", '"Run"']
    section = menu[2][1][12]
    assert section[4] == "3" and section[8] == "1"
    collection = section[9]
    assert collection[:5] == ["5", "31946946-0a9b-40a2-95cf-82f200778341", "0", "0", "3"]
    definitions = {action[1]: action for action in section[5:8]}
    entries = list(zip(collection[5:-1:2], collection[6:-1:2], strict=True))
    assert [(entry[1], entry[9]) for _, entry in entries] == [
        ('"Refresh"', "0"), ('"Divider"', "2"), ('"Inspect"', "0"),
    ]
    assert definitions[entries[0][0]][4][:2] == ["3", '"Run"']
    assert definitions[entries[2][0]][4][:2] == ["3", '"Read"']


@pytest.mark.parametrize(("options", "error"), [
    ({"commands": []}, "nonempty menu"),
    ({"commands": _COMMANDS, "events": {"onClick": "Run"}}, "conflicts"),
    ({"commands": [{"kind": "submenu", "name": "Nested", "title": "Nested", "commands": _COMMANDS}]},
     "BSL actions and separators"),
    ({"commands": [{"name": "Invalid", "title": "Invalid", "handler": "Missing"}]}, "missing from BSL module"),
])
def test_button_rejects_unverified_menu_declarations(tmp_path, options, error):
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, **options), tmp_path / "out")
    assert not (tmp_path / "out").exists()
