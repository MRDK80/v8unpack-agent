"""Verify title inheritance leaves command definitions and presentation intact."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_CLOSE = [6, 4294967295, "00000000-0000-0000-0000-000000000000", 142,
          [1, 99, "b78f2e80-ec68-11d4-9dcf-0050bae2bc79", 4, 1], 0, 1]


def _source(tmp_path, commands):
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Titles", "size": [250, 130], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "commandPanel", "name": "Bar", "rect": [4, 4, 240, 32], "commands": commands},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("Процедура Follow(Кнопка)\nКонецПроцедуры\n", encoding="utf-8")
    return source


def test_title_override_changes_only_the_menu_item_flag(tmp_path):
    title = {"ru": "Пользовательская подпись"}
    platform = {"title": title, "standardAction": _CLOSE, "display": "text"}
    script = {"title": {"#": "Caption"}, "handler": "Follow"}
    source = _source(tmp_path, [
        {"name": "Inherited", "overrideTitle": False, **platform},
        {"name": "Overridden", "overrideTitle": True, **platform},
        {"name": "Default", **platform},
        {"name": "ScriptInherited", "overrideTitle": False, **script},
        {"name": "ScriptDefault", **script},
    ])
    artifact = generate(source, tmp_path / "out")
    form = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    section = json.loads(form.read_bytes())["data"]["Main/Bar"]["raw"][2][1][7]
    definitions = section[5:10]
    items = section[-1][6:-1:2]
    assert [item[5] for item in items] == ["0", "1", "1", "0", "1"]
    assert items[0][4] == items[1][4] == items[2][4]
    assert items[0][10:12] == items[1][10:12] == items[2][10:12]
    assert [definition[3:] for definition in definitions[:3]] == [definitions[0][3:]] * 3
    assert items[3][4] == items[4][4]
    assert definitions[3][3:] == definitions[4][3:]
    assert definitions[0][4][3] == "142"
    assert definitions[3][4][:2] == ["3", '"Follow"']


def test_invalid_title_override_fails_before_writing(tmp_path):
    source = _source(tmp_path, [{"name": "Run", "title": "", "handler": "Follow", "overrideTitle": 0}])
    with pytest.raises(ValueError, match=r"overrideTitle: expected true or false"):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()
