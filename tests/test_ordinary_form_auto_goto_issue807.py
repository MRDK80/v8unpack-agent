"""The automatic Go To group retains native parent types from #807 and #816."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

GO_TO_NAMESPACE = "875faa24-ba4b-4731-9f11-7a7cea99ef16"


def _panel(tmp_path, menu, **options):
    description = {
        "version": 1, "title": "Go To", "size": [300, 180], "module": "module.bsl", "attributes": [],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "commandPanel", "name": "Bar", "rect": [0, 0, 280, 25], "autoFill": True,
             "actionSource": "form", "commands": [menu,
                 {"name": "Print", "title": "Print", "handler": "Run"}], **options},
        ]}],
    }
    source = tmp_path / "description.json"
    source.write_text(json.dumps(description), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("Процедура Run(Кнопка)\nКонецПроцедуры\n", encoding="utf-8")
    return source


def _go_to():
    return {"kind": "submenu", "name": "GoTo", "title": "GoTo", "autoMenu": "goTo",
            "overrideTitle": False, "display": "auto", "commands": [
                {"name": "First", "title": "First", "handler": "Run"},
                {"kind": "separator", "name": "Divider"},
                {"name": "Second", "title": "Second", "handler": "Run"},
            ]}


@pytest.mark.parametrize("item_type", [None, 7, 8])
def test_auto_goto_reuses_native_menu_six_and_keeps_adjacent_action(tmp_path, item_type):
    menu = _go_to()
    if item_type is not None:
        menu["goToItemType"] = item_type
    artifact = generate(_panel(tmp_path, menu), tmp_path / "out")
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    record = data["Main/Bar"]["raw"][2][1][7]
    root, group = record[-2:]
    parent = root[6]
    assert [root[6][1], root[8][1]] == ['"GoTo"', '"Print"']
    assert parent[:4] == [str(item_type or 7), '"GoTo"', "0", "0"]
    assert parent[8:] == ["99", "1", "0", "1", "0", *(["0", "0", "0"] if item_type == 8 else [])]
    assert root[-1] == ["0", "1", record[1], parent[7], ["1", record[1], parent[7], "1"]]
    assert record[5][4][1:3] == [GO_TO_NAMESPACE, "6"]
    assert group[:5] == ["5", GO_TO_NAMESPACE, "6", "1", "3"]
    assert [group[index][1] for index in (6, 8, 10)] == ['"First"', '"Divider"', '"Second"']
    assert group[-1] == ["3", "0", ["0"]]


def test_type_eight_auto_goto_keeps_adjacent_extended_bsl_action(tmp_path):
    menu = _go_to()
    menu["goToItemType"] = 8
    source = _panel(tmp_path, menu)
    description = json.loads(source.read_text(encoding="utf-8"))
    adjacent = description["pages"][0]["controls"][0]["commands"][1]
    adjacent["bslActionExtension"] = {"auxiliary": [0, 122, 0], "trailer": 1}
    source.write_text(json.dumps(description), encoding="utf-8")

    artifact = generate(source, tmp_path / "out")
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    section = data["Main/Bar"]["raw"][2][1][7]
    root, group = section[-2:]
    assert root[6][:4] == ["8", '"GoTo"', "0", "0"]
    assert group[:5] == ["5", GO_TO_NAMESPACE, "6", "1", "3"]
    definitions = section[5:5 + int(section[4])]
    action = next(item for item in definitions if item[1] == root[7])
    assert action[5:] == ["8", ["0", "122", "0"], "1"]


def test_explicit_menu_six_retains_previous_record_type(tmp_path):
    menu = _go_to()
    del menu["autoMenu"]
    menu.update(menuId=6, menuNamespace=GO_TO_NAMESPACE)
    artifact = generate(_panel(tmp_path, menu), tmp_path / "out")
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    record = data["Main/Bar"]["raw"][2][1][7]
    assert record[-2][6][0] == "8"
    assert record[-1][:4] == ["5", GO_TO_NAMESPACE, "6", "0"]


@pytest.mark.parametrize(("change", "error"), [
    ({"overrideTitle": True}, "goTo requires overrideTitle=false"),
    ({"display": "text"}, "goTo requires overrideTitle=false"),
    ({"menuId": 6}, "cannot specify a separate menu ID"),
    ({"menuNamespace": GO_TO_NAMESPACE}, "cannot specify a separate menu ID"),
    ({"goToItemType": 9}, "goToItemType: expected 7 or 8"),
    ({"goToItemType": "8"}, "goToItemType: expected 7 or 8"),
    ({"autoMenu": "actions", "goToItemType": 8}, "goToItemType: requires autoMenu=goTo"),
])
def test_auto_goto_rejects_unconfirmed_menu_combinations(tmp_path, change, error):
    menu = _go_to()
    menu.update(change)
    with pytest.raises(ValueError, match=error):
        generate(_panel(tmp_path, menu), tmp_path / "out")


@pytest.mark.parametrize(("panel_change", "error"), [
    ({"autoFill": False}, "requires an automatically filled command panel"),
    ({"actionSource": None}, "requires actionSource=form"),
    ({"leadingCommands": 1}, "requires actionSource=form and leadingCommands=0"),
])
def test_auto_goto_requires_confirmed_panel_context(tmp_path, panel_change, error):
    with pytest.raises(ValueError, match=error):
        generate(_panel(tmp_path, _go_to(), **panel_change), tmp_path / "out")
