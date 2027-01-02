"""Explicit submenu numbers and inherited titles survive a complete EPF build."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, commands, *, auto_fill=False):
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Menus", "size": [350, 100], "module": "module.bsl", "attributes": [],
        "pages": [{"name": "Main", "title": "", "controls": [{
            "kind": "commandPanel", "name": "Bar", "rect": [4, 4, 340, 40],
            "autoFill": auto_fill, "commands": commands,
        }]}],
    }, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("Процедура Follow(Кнопка)\nКонецПроцедуры\n", encoding="utf-8")
    return source


def test_inherited_submenu_number_and_nested_links_survive_build(tmp_path):
    commands = [
        {"kind": "submenu", "name": "Auto", "title": "Auto", "commands": [
            {"kind": "submenu", "name": "Nested", "title": "Nested", "menuId": 7,
             "commands": [{"name": "Run", "title": "Run", "handler": "Follow"}]},
        ]},
        {"kind": "submenu", "name": "Inherited", "title": {"ru": "Подменю"},
         "menuId": 55, "overrideTitle": False,
         "commands": [{"name": "Neutral", "title": "Проверка", "handler": "Follow"}]},
        {"kind": "submenu", "name": "Reserved", "title": "Own", "menuId": 5,
         "commands": []},
        {"name": "Legacy", "title": "Legacy", "handler": "Follow"},
    ]
    artifact = generate(_source(tmp_path, commands), tmp_path / "out")
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    section = data["Main/Bar"]["raw"][2][1][7]
    definitions = section[5:12]
    root, auto, nested, inherited, reserved = section[13:]
    assert [menu[2] for menu in (root, auto, nested, inherited, reserved)] == ["4", "6", "7", "55", "5"]
    assert [definitions[index][4][2] for index in (0, 1, 3, 5)] == ["6", "7", "55", "5"]
    assert [definitions[index][4][3][3] for index in (0, 1, 3, 5)] == ["4", "6", "4", "4"]
    assert [root[index][5] for index in (6, 8, 10, 12)] == ["1", "0", "1", "1"]
    assert root[8][4] == ["1", "1", ['"ru"', '"Подменю"']]
    assert inherited[6][1] == '"Neutral"'
    assert definitions[4][4][2][2][2][1] == '"Проверка"'


@pytest.mark.parametrize(("menu_id", "auto_fill"), [
    (True, False), (0, False), (4, False), (55, True), (2**31, False),
])
def test_invalid_or_reserved_submenu_number_fails_before_build(tmp_path, menu_id, auto_fill):
    source = _source(tmp_path, [
        {"kind": "submenu", "name": "Menu", "title": "Menu", "menuId": menu_id, "commands": []},
    ], auto_fill=auto_fill)
    with pytest.raises(ValueError, match=r"\.menuId:"):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_duplicate_nested_submenu_number_fails_before_build(tmp_path):
    source = _source(tmp_path, [
        {"kind": "submenu", "name": "Outer", "title": "Outer", "menuId": 8, "commands": [
            {"kind": "submenu", "name": "Inner", "title": "Inner", "menuId": 8, "commands": []},
        ]},
    ])
    with pytest.raises(ValueError, match="expected a free number"):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_submenu_title_override_requires_boolean(tmp_path):
    source = _source(tmp_path, [
        {"kind": "submenu", "name": "Menu", "title": "Menu", "menuId": 55,
         "overrideTitle": "false", "commands": []},
    ])
    with pytest.raises(ValueError, match=r"\.overrideTitle: expected true or false"):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_static_submenu_can_preserve_platform_fill_without_enabling_panel(tmp_path):
    platform = "875faa24-ba4b-4731-9f11-7a7cea99ef16"
    go_to = {"kind": "submenu", "name": "GoTo", "title": "", "menuNamespace": platform,
             "menuId": 6, "platformFill": {"after": 0}, "commands": []}
    commands = [
        {"kind": "submenu", "name": "Actions", "title": "", "menuId": 55,
         "platformFill": {"after": 1, "placeGoTo": True},
         "commands": [{"name": "Run", "title": "Run", "handler": "Follow"}, go_to]},
        {**go_to, "name": "GoToAgain"},
        {"kind": "submenu", "name": "Plain", "title": "", "menuId": 7, "commands": []},
    ]
    artifact = generate(_source(tmp_path, commands), tmp_path / "out")
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    panel = data["Main/Bar"]["raw"][2][1]
    section = panel[7]
    menus = {tuple(menu[1:3]): menu for menu in section[6 + int(section[4]):]}
    default = "b78f2e80-ec68-11d4-9dcf-0050bae2bc79"
    assert panel[3] == "0"
    assert menus[default, "4"][3:5] == ["0", "3"]
    assert menus[default, "55"][3:5] == ["1", "2"]
    assert menus[platform, "6"][3:5] == ["1", "0"]
    assert menus[default, "7"][3:5] == ["0", "0"]
    assert menus[platform, "6"][-1] == ["0", "0", ["0"]]
    actions = menus[default, "55"]
    anchor = actions[8]
    assert anchor[1] == '"GoTo"'
    assert (anchor[3], anchor[8], anchor[13]) == ("0", "99", "0")
    namespace, number = anchor[6:8]
    assert actions[-1] == ["1", "1", namespace, number, ["1", namespace, number, "1"]]


@pytest.mark.parametrize(("fill", "auto_fill"), [
    ({"after": 1}, False), ({"after": -1}, False), ({"after": True}, False),
    ({"after": 0}, True), ({"after": 0, "placeGoTo": True}, False),
])
def test_platform_fill_rejects_unverified_placement(tmp_path, fill, auto_fill):
    source = _source(tmp_path, [
        {"kind": "submenu", "name": "Menu", "title": "", "menuId": 55,
         "commands": [], "platformFill": fill},
    ], auto_fill=auto_fill)
    with pytest.raises(ValueError, match=r"\.platformFill"):
        generate(source, tmp_path / "out")
