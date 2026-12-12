"""A visible command and its BSL action may have different localized captions."""

import json
from itertools import count
from uuid import UUID

import pytest

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_hello import contract_containers


def _source(tmp_path, commands):
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Sample", "size": [180, 90], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "commandPanel", "name": "Bar", "rect": [4, 4, 175, 30], "commands": commands},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("Процедура Follow(Кнопка)\nКонецПроцедуры\n", encoding="utf-8")
    return source


def test_action_caption_is_independent_of_menu_text_and_override_flag(tmp_path):
    commands = [
        {"name": "Inherited", "title": {"ru": "Menu"}, "actionTitle": {"ru": "Action"},
         "handler": "Follow", "overrideTitle": False},
        {"name": "Override", "title": {"ru": "Menu"}, "actionTitle": "",
         "handler": "Follow", "overrideTitle": True},
        {"name": "Legacy", "title": "Legacy", "handler": "Follow"},
    ]
    artifact = generate(_source(tmp_path, commands), tmp_path / "out")
    extracted = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    section = extracted["Main/Bar"]["raw"][2][1][7]
    menu = section[9]
    menu_caption = ["1", "1", ['"ru"', '"Menu"']]
    action_caption = ["1", "1", ['"ru"', '"Action"']]
    legacy_caption = ["1", "2", ['"en"', '"Legacy"'], ['"ru"', '"Legacy"']]
    assert [item[4:6] for item in menu[6:-1:2]] == [
        [menu_caption, "0"], [menu_caption, "1"], [legacy_caption, "1"],
    ]
    assert [item[4][2][2:5] for item in section[5:8]] == [
        [action_caption, menu_caption, menu_caption],
        [["1", "0"], menu_caption, menu_caption],
        [legacy_caption, legacy_caption, legacy_caption],
    ]


def test_four_field_command_records_still_encode_identically(monkeypatch):
    style = [0] * 14
    style[9] = style[11] = []
    placement = [8, 0, 0, 10, 10, 1]

    def encode(commands):
        identities = count(1)
        monkeypatch.setattr(contract_containers, "uuid4", lambda: UUID(int=next(identities)))
        return contract_containers.command_bar_record(style, placement, "Bar", "2", commands)

    legacy = [("Run", "Run", "Follow", 0)]
    explicit_defaults = [("Run", "Run", "Follow", 0, True, None)]
    assert encode(legacy) == encode(explicit_defaults)


@pytest.mark.parametrize(("extra", "error"), [
    ({"actionTitle": "Separate", "standardAction": [6, 4294967295,
      "00000000-0000-0000-0000-000000000000", 142,
      [1, 99, "b78f2e80-ec68-11d4-9dcf-0050bae2bc79", 55, 1], 0, 1]},
     "actionTitle: requires a BSL handler"),
    ({"overrideTitle": 0}, "overrideTitle: expected true or false"),
    ({"actionTitle": {"ru": None}}, "actionTitle.ru: expected a string"),
])
def test_invalid_action_caption_declarations_fail_before_build(tmp_path, extra, error):
    command = {"name": "Run", "title": "Run", "handler": "Follow"}
    command.update(extra)
    if "standardAction" in extra:
        del command["handler"]
    source = _source(tmp_path, [command])
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_nested_menu_preserves_separate_action_caption(tmp_path):
    commands = [{"kind": "submenu", "name": "More", "title": "More", "commands": [
        {"name": "Run", "title": "Menu", "actionTitle": "Action",
         "handler": "Follow", "overrideTitle": False},
    ]}]
    artifact = generate(_source(tmp_path, commands), tmp_path / "out")
    extracted = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    section = extracted["Main/Bar"]["raw"][2][1][7]
    actions = section[5:5 + int(section[4])]
    action = next(item for item in actions if item[0] == "7")
    assert action[4][2][2] == ["1", "2", ['"en"', '"Action"'], ['"ru"', '"Action"']]
    menus = section[6 + int(section[4]):]
    child = next(menu for menu in menus if menu[2] != "4")
    assert child[6][5] == "0"
    assert child[5] == action[1]
