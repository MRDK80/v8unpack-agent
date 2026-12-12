"""Verify ordinary command menu structure and native links after extraction."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_MENU_ID = "b78f2e80-ec68-11d4-9dcf-0050bae2bc79"
_SUBMENU = "c93a51ed-b2d1-47f1-948d-38373f8710af"
_SEPARATOR = "abde0c9a-18a6-4e0c-bbaa-af26b911b3e6"


def _source(tmp_path, commands):
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Menus", "size": [250, 130], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "commandPanel", "name": "Bar", "rect": [4, 4, 240, 32], "commands": commands},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("Процедура Follow(Кнопка)\nКонецПроцедуры\n", encoding="utf-8")
    return source


def test_menu_order_and_child_links_survive_extraction(tmp_path):
    leaf = {"name": "Run", "title": "Run", "handler": "Follow"}
    root = [leaf, {"kind": "separator", "name": "Divider"},
            {"kind": "submenu", "name": "More", "title": "More", "commands": [
                leaf,
                {"kind": "submenu", "name": "Deep", "title": "Deep", "commands": [leaf]},
            ]}]
    artifact = generate(_source(tmp_path, root), tmp_path / "out")
    form = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    section = json.loads(form.read_bytes())["data"]["Main/Bar"]["raw"][2][1][7]
    definitions = {d[1]: d for d in section[5:11]}
    menus = section[12:]
    assert section[4] == "6" and section[11] == "3" and len(menus) == 3
    expected = [[('"Run"', "0"), ('"Divider"', "2"), ('"More"', "1")],
                [('"Run"', "0"), ('"Deep"', "1")],
                [('"Run"', "0")]]
    for level, (menu, items) in enumerate(zip(menus, expected, strict=True)):
        assert [(item[1], item[9]) for item in menu[6:-1:2]] == items
        assert menu[1:3] == [_MENU_ID, str(level + 4)]
        for key, item in zip(menu[5:-1:2], menu[6:-1:2], strict=True):
            definition = definitions[key]
            if item[9] == "0":
                assert definition[4][:2] == ["3", '"Follow"']
            elif item[9] == "1":
                assert item[5] == "1"
                assert definition[3] == _SUBMENU
                assert definition[4][:4] == ["4", _MENU_ID, str(level + 5), ["1", "99", _MENU_ID, str(level + 4), "1"]]
            else:
                assert definition[3] == _SEPARATOR


@pytest.mark.parametrize(("item", "error"), [
    ({"kind": "separator", "name": "Cut", "handler": "Follow"}, "unsupported keys: handler"),
    ({"kind": "submenu", "name": "More", "title": "More"}, "missing keys: commands"),
    ({"kind": "submenu", "name": "More", "title": "More", "commands": [
        {"name": "Run", "title": "Run", "handler": "Missing"},
    ]}, r"commands\[0\]\.commands\[0\]\.handler"),
])
def test_invalid_structural_menu_entries_fail_before_packing(tmp_path, item, error):
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, [item]), tmp_path / "out")
    assert not (tmp_path / "out").exists()
