"""Synthetic contract for the observed auto-filled explicit ordinary-panel menu."""

import json

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.explicit_menu import (
    FORM_CLOSE_NUMBER,
    parse_explicit_menu,
)
from examples.ordinary_form_generator.generate import generate

ROOT = "b78f2e80-ec68-11d4-9dcf-0050bae2bc79"
PANEL = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
SUBMENU = "c93a51ed-b2d1-47f1-948d-38373f8710af"
BSL = "e1692cc2-605b-4535-84dd-28440238746c"
STANDARD = "fbe38877-b914-4fd5-8540-07dde06ba2e1"
SEPARATOR = "abde0c9a-18a6-4e0c-bbaa-af26b911b3e6"
SUB_ACTION = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
STD_ACTION = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
BSL_ACTION = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
MODE = "9d0a2e40-b978-11d4-84b6-008048da06df"


def _caption():
    return {"versionToken": "1", "languageCountToken": "0", "languages": []}


def _action(uuid, class_uuid, class_name, payload):
    return {"order": 0, "recordTag": "7", "uuid": uuid, "availabilityToken": "1",
            "classUuid": class_uuid, "className": class_name, "payload": payload,
            "flagsToken": "0", "captionRecords": [], "pictureOverride": None,
            "bslActionExtension": None, "auxiliaryOtherClass": None,
            "trailerPresent": True, "trailerToken": "1"}


def _item(action_uuid, action_class, number, role):
    return {"recordShape": "long-8", "actionUuid": action_uuid, "actionClass": action_class,
            "itemTag": "8", "nameToken": f'"Item{number}"', "displayName": f"Item{number}",
            "caption": _caption(), "overrideFlag": "0",
            "identity": {"namespace": PANEL, "number": str(number)}, "role": str(role), "display": "0",
            "unverifiedSlots": {"slot2": "0", "slot3": "1", "slot8": "1e2", "slot11": "1",
                                "slot12": "0", "slot13": "0", "slot14": "0", "slot15": "0"}}


def _auto_menu():
    submenu = _action(SUB_ACTION, SUBMENU, "submenu",
                      {"payloadTag": "4", "childNamespace": PANEL, "childNumberToken": "5",
                       "parentReference": {"tagToken": "1", "kindToken": "99", "namespace": ROOT,
                                           "numberToken": "4", "markerToken": "1"},
                       "unverifiedSlot4": "0", "unverifiedSlot5": "0"})
    standard = _action(STD_ACTION, STANDARD, "standard",
                       {"payloadTag": "6", "platformNumberToken": "17",
                        "platformUuid": "00000000-0000-0000-0000-000000000000",
                        "standardActionToken": "95",
                        "parentReference": {"tagToken": "1", "kindToken": "0",
                                            "namespace": "357c6a54-357d-425d-a2bd-22f4f6e86c87",
                                            "numberToken": "2147483647", "markerToken": "0"},
                        "unverifiedSlot5": "0", "unverifiedSlot6": "1"})
    standard["order"] = 1
    return {"schemaVersion": 1, "rootKey": [ROOT, "4"],
            "sectionHeader": {"tagToken": "5", "actionNamespace": PANEL,
                              "nextActionNumberToken": "3", "modeToken": "1"},
            "actions": [submenu, standard],
            "collections": [
                {"order": 0, "key": {"namespace": ROOT, "number": "4"},
                 "collectionTag": "5", "headerMarker": "0",
                 "entries": [_item(SUB_ACTION, SUBMENU, 1, 1), _item(STD_ACTION, STANDARD, 2, 0)],
                 "tail": {"kind": "auto-placement", "leadingToken": "2", "linkCountToken": "1",
                          "placements": [{"namespace": PANEL, "itemNumber": "1", "marker": "0"}]}},
                {"order": 1, "key": {"namespace": PANEL, "number": "5"},
                 "collectionTag": "5", "headerMarker": "1", "entries": [],
                 "tail": {"kind": "standard", "leadingToken": "0", "modeToken": "0",
                          "anchorCountToken": "0", "anchors": []}}],
            "autoPanel": {"modeUuid": MODE, "modeToken": "0",
                          "rootPlacement": {"collectionOrder": 0, "offsetToken": "2",
                                            "tailKind": "auto-placement"}},
            "standardTargetLinks": [{"actionUuid": STD_ACTION, "nativeControlId": "17", "control": "Rows"}]}


def _close_panel():
    menu = _auto_menu()
    menu["schemaVersion"] = 0
    del menu["autoPanel"], menu["standardTargetLinks"]
    close = menu["actions"][1]
    close["order"] = 0
    close["payload"].update(platformNumberToken=FORM_CLOSE_NUMBER, standardActionToken="142")
    del close["trailerPresent"]
    menu["actions"] = [close]
    root = menu["collections"][0]
    root["entries"] = [root["entries"][1]]
    del root["entries"][0]["recordShape"]
    root["tail"] = {"leadingToken": "-1", "modeToken": "0", "anchorCountToken": "0", "anchors": []}
    menu["collections"] = [root]
    return {"kind": "commandPanel", "name": "StaticBar", "rect": [2, 45, 290, 70], "explicitMenu": menu}


def _write(tmp_path, panel, *, before_table=()):
    description = {"version": 1, "title": "", "size": [300, 100], "module": "module.bsl",
                   "attributes": [{"name": "Data", "type": "valueTable"}],
                   "pages": [{"name": "Main", "title": "", "controls": [
                       *before_table, {"kind": "table", "name": "Rows", "attribute": "Data", "rect": [2, 2, 100, 30]},
                       panel]}]}
    path = tmp_path / "description.json"
    path.write_text(json.dumps(description, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return path


def _panel(menu):
    return {"kind": "commandPanel", "name": "Bar", "rect": [105, 2, 290, 30],
            "autoFill": True, "actionSource": {"control": "Rows"}, "explicitMenu": menu}


def test_mixed_form_preserves_auto_menu_targets_and_static_close(tmp_path):
    auto = _auto_menu()
    static = _close_panel()
    labels = [{"kind": "label", "name": f"Label{i}", "title": "", "rect": [2, 75, 30, 95]}
              for i in range(7)]
    description = _write(tmp_path, _panel(auto), before_table=[*labels, static])
    artifact = generate(description, tmp_path / "build")
    assert artifact.is_file()
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    data = repeated["data"]
    table_id = str(data["Main/Rows"]["id"])
    assert table_id == "11"
    assert all(str(record.get("id")) != FORM_CLOSE_NUMBER for record in data.values() if isinstance(record, dict))
    static_props = data["Main/StaticBar"]["raw"][2][1]
    static_menu = parse_explicit_menu(static["explicitMenu"], "StaticBar.explicitMenu")
    assert static_props[3] == "0"
    assert static_props[7:10] == [static_menu.section, ROOT, "4"]
    assert static_props[7][5][4][1] == FORM_CLOSE_NUMBER
    raw = data["Main/Bar"]["raw"]
    assert raw[2][1][3] == "1"
    assert raw[2][1][8:12] == [ROOT, "4", MODE, "0"]
    section = raw[2][1][7]
    expected = parse_explicit_menu(auto, "Bar.explicitMenu", auto_fill=True).section
    assert expected[6][4][1] == "17"
    expected[6][4][1] = table_id
    assert section == expected
    assert section[8][-1] == ["2", "1", PANEL, "1", ["1", PANEL, "1", "0"]]
    assert raw[-2][2] == table_id


def test_empty_explicit_auto_menu_roundtrips_with_native_html_source(tmp_path):
    menu = _auto_menu()
    menu["actions"].clear()
    menu["standardTargetLinks"].clear()
    root = menu["collections"][0]
    root["entries"].clear()
    root["tail"] = {"kind": "standard", "leadingToken": "0", "modeToken": "0",
                    "anchorCountToken": "0", "anchors": []}
    menu["collections"] = [root]
    menu["autoPanel"]["rootPlacement"].update(offsetToken="0", tailKind="standard")
    menu["sectionHeader"]["nextActionNumberToken"] = "19"
    panel = _panel(menu)
    panel["actionSource"] = {"sourceId": 83}
    html = {"kind": "fieldHtml", "name": "Browser", "rect": [2, 35, 100, 65]}
    source = _write(tmp_path, panel, before_table=[html])

    artifact = generate(source, tmp_path / "build", native_controls={83: "Browser"})
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    browser = data["Main/Browser"]
    bar = data["Main/Bar"]["raw"]
    assert browser["raw"][0] == "d92a805c-98ae-4750-9158-d9ce7cec2f20"
    assert browser["id"] != "83"
    assert bar[-2][2] == browser["id"]
    assert bar[2][1][3] == "1"
    assert bar[2][1][7:12] == [
        ["5", PANEL, "19", "1", "0", "1", ["5", ROOT, "4", "0", "0", ["0", "0", ["0"]]]],
        ROOT, "4", MODE, "0",
    ]


def test_nonempty_explicit_auto_menu_rejects_html_source(tmp_path):
    panel = _panel(_auto_menu())
    panel["actionSource"] = {"control": "Browser"}
    html = {"kind": "fieldHtml", "name": "Browser", "rect": [2, 35, 100, 65]}
    with pytest.raises(ValueError, match="HTML source requires an empty explicit auto menu"):
        load_description(_write(tmp_path, panel, before_table=[html]))


def test_standard_action_target_still_requires_a_table(tmp_path):
    menu = _auto_menu()
    menu["standardTargetLinks"][0]["control"] = "Browser"
    html = {"kind": "fieldHtml", "name": "Browser", "rect": [2, 35, 100, 65]}
    with pytest.raises(ValueError, match="standard-action target must name a table"):
        load_description(_write(tmp_path, _panel(menu), before_table=[html]))


def test_unnamed_panels_preserve_names_and_bindings_after_extraction(tmp_path):
    menu = _auto_menu()
    _, choose = menu["actions"]
    choose["order"] = 0
    separator = _action(SUB_ACTION, SEPARATOR, "separator",
                        {"payloadTag": "1", "styleUuid": MODE, "markerToken": "0"})
    separator["order"] = 1
    menu["actions"] = [choose, separator]
    root = menu["collections"][0]
    choose_item = root["entries"][1]
    choose_item["caption"] = {
        "versionToken": "1", "languageCountToken": "1",
        "languages": [{"languageToken": '"ru"', "textToken": '"Выбрать"'}],
    }
    root["entries"] = [choose_item, _item(SUB_ACTION, SEPARATOR, 1, 2)]
    root["tail"] = {"kind": "standard", "leadingToken": "2", "modeToken": "0",
                    "anchorCountToken": "0", "anchors": []}
    menu["collections"] = [root]
    menu["autoPanel"]["rootPlacement"]["tailKind"] = "standard"

    panel = _panel(menu)
    panel["name"] = ""
    second = {"kind": "commandPanel", "name": "", "rect": [5, 70, 140, 90], "commands": []}
    keyed = {**second, "key": "BottomBar", "rect": [150, 70, 295, 90]}
    named = {**second, "name": "NamedBar"}
    second["anchors"] = {"top": {"edge": "bottom", "offset": 1, "control": "NamedBar"}}
    follower = {"kind": "label", "name": "Follow", "title": "", "rect": [5, 43, 95, 55],
                "anchors": {"bottom": {"edge": "top", "offset": -15, "control": "bottombar"}}}
    source = _write(tmp_path, panel, before_table=[second, named, follower, keyed])
    artifact = generate(source, tmp_path / "build")
    repeated = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    data = repeated["data"]
    unnamed = [node for node in repeated["tree"]
               if node["type"] == "CommandPanel" and node["name"].startswith("@")]
    assert len(unnamed) == 3
    records = [data[f"Main/{node['name']}"] for node in unnamed]
    assert len({record["id"] for record in records}) == 3
    assert [record["raw"][-2][1] for record in records] == ['""'] * 3
    assert data["Main/NamedBar"]["raw"][-2][1] == '"NamedBar"'
    assert records[0]["raw"][-3][7][1] == ["2", records[0]["id"], "0", "20"]
    assert data["Main/Follow"]["raw"][-3][7][1] == ["2", records[1]["id"], "0", "-15"]

    props = records[-1]["raw"][2][1]
    assert props[3] == "1"
    section = props[7]
    assert section[5][4][1:4] == [data["Main/Rows"]["id"], "00000000-0000-0000-0000-000000000000", "95"]
    assert section[6][3] == SEPARATOR
    assert section[8][6][4] == ["1", "1", ['"ru"', '"Выбрать"']]
    assert section[8][8][9] == "2"


@pytest.mark.parametrize(("panel_name", "panel_key", "action_source", "error"), [
    ("", "bAr", None, r"\.key: duplicate name 'bAr'"),
    ("bAr", "Distinct", None, r"\.name: duplicate name 'bAr'"),
    ("", None, {"control": ""}, r"\.control: expected an identifier"),
])
def test_unnamed_panels_keep_reference_validation(tmp_path, panel_name, panel_key, action_source, error):
    panel = _panel(_auto_menu())
    duplicate = {"kind": "commandPanel", "name": panel_name, "rect": [5, 40, 100, 60], "commands": []}
    if panel_key is not None:
        duplicate["key"] = panel_key
    if action_source is not None:
        panel["actionSource"] = action_source
    source = _write(tmp_path, duplicate, before_table=[panel])
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "build")
    assert not (tmp_path / "build").exists()


@pytest.mark.parametrize("mutation", [
    lambda m: m["autoPanel"].update(modeToken="2"),
    lambda m: m["autoPanel"].update(modeUuid="6cd8b989-3231-4cb6-89ac-e6747fcc70aa", modeToken="82"),
    lambda m: m.update(staticPanelMode={"modeUuid": "6cd8b989-3231-4cb6-89ac-e6747fcc70aa", "modeToken": "82"}),
    lambda m: m["autoPanel"]["rootPlacement"].update(collectionOrder=1),
    lambda m: m["collections"][0]["tail"].update(placements=[]),
    lambda m: m["collections"][0]["entries"][0].update(recordShape="unknown"),
    lambda m: m["collections"][0]["entries"][1]["unverifiedSlots"].update(slot8="unexpected"),
    lambda m: m["actions"][1].update(flagsToken="4"),
    lambda m: m["actions"][1]["payload"]["parentReference"].update(kindToken="7"),
    lambda m: m["standardTargetLinks"].clear(),
    lambda m: m["standardTargetLinks"][0].update(nativeControlId="18"),
    lambda m: m["standardTargetLinks"][0].update(control="Missing"),
])
def test_auto_menu_rejects_unverified_fields_and_links(tmp_path, mutation):
    menu = _auto_menu()
    mutation(menu)
    with pytest.raises((ValueError, TypeError)):
        load_description(_write(tmp_path, _panel(menu)))


@pytest.mark.parametrize("form_target", [False, True])
def test_auto_menu_choice_number_one_roundtrips_with_its_declared_target(tmp_path, form_target):
    menu = _auto_menu()
    menu["actions"][1]["payload"]["platformNumberToken"] = "1"
    if form_target:
        menu["formTargetActions"] = [STD_ACTION]
        menu["standardTargetLinks"].clear()
    else:
        menu["standardTargetLinks"][0]["nativeControlId"] = "1"

    generate(_write(tmp_path, _panel(menu)), tmp_path / "build")
    output = tmp_path / "build/repeat/Form/MainForm/Form.elem.json"
    data = json.loads(output.read_text(encoding="utf-8"))["data"]
    payload = data["Main/Bar"]["raw"][2][1][7][6][4]
    expected = "1" if form_target else data["Main/Rows"]["id"]
    assert payload[1] == expected
    assert payload[3] == "95"


def test_auto_menu_cannot_declare_choice_as_both_form_and_table_action(tmp_path):
    menu = _auto_menu()
    menu["actions"][1]["payload"]["platformNumberToken"] = "1"
    menu["standardTargetLinks"][0]["nativeControlId"] = "1"
    menu["formTargetActions"] = [STD_ACTION]
    with pytest.raises(ValueError, match=r"standardTargetLinks\[0\]: unverified"):
        load_description(_write(tmp_path, _panel(menu)))


def test_auto_menu_requires_auto_fill_and_keeps_legacy_commands(tmp_path):
    menu = _auto_menu()
    panel = _panel(menu)
    panel["autoFill"] = False
    with pytest.raises(ValueError, match="requires autoFill"):
        load_description(_write(tmp_path, panel))
    panel = _panel(menu)
    panel["commands"] = []
    with pytest.raises(ValueError, match="conflicts with commands"):
        load_description(_write(tmp_path, panel))
    legacy = {"kind": "commandPanel", "name": "Bar", "rect": [105, 2, 290, 30],
              "autoFill": True, "commands": []}
    assert generate(_write(tmp_path, legacy), tmp_path / "legacy").is_file()


@pytest.mark.parametrize("slot3", ["812", "848", "849"])
def test_auto_menu_native_fill_entry_preserves_slot3(slot3):
    menu = _auto_menu()
    fill = _action(SUB_ACTION, SEPARATOR, "separator",
                   {"payloadTag": "1", "styleUuid": PANEL, "markerToken": "5"})
    fill.update(flagsToken="6", captionRecords=[_caption(), _caption()], trailerToken="2")
    menu["actions"][0] = fill
    entry = menu["collections"][0]["entries"][0]
    entry.update(actionClass=SEPARATOR, overrideFlag="1", display="2")
    entry["unverifiedSlots"]["slot3"] = slot3
    section = parse_explicit_menu(menu, "menu", auto_fill=True).section
    assert section[8][6][3] == slot3

    entry["unverifiedSlots"]["slot3"] = "850"
    with pytest.raises(ValueError, match="unverified auto-menu item token"):
        parse_explicit_menu(menu, "menu", auto_fill=True)
    entry["unverifiedSlots"]["slot3"] = slot3
    fill["payload"]["markerToken"] = "9"
    with pytest.raises(ValueError, match="auto-menu fill entry"):
        parse_explicit_menu(menu, "menu", auto_fill=True)


@pytest.mark.parametrize(("code", "target", "platform", "parent", "number"), [
    ("44", "0", "6b7291bf-bcd2-41af-bac7-414d47cc6e6a", "875faa24-ba4b-4731-9f11-7a7cea99ef16", "6"),
    ("85", "4294967295", "00000000-0000-0000-0000-000000000000", ROOT, "55"),
])
def test_auto_menu_native_standard_submenu_parent(code, target, platform, parent, number):
    menu = _auto_menu()
    child = menu["collections"][1]
    child["key"].update(namespace=parent, number=number)
    menu["actions"][0]["payload"].update(childNamespace=parent, childNumberToken=number)
    child["entries"].append(menu["collections"][0]["entries"].pop())
    menu["standardTargetLinks"].clear()
    payload = menu["actions"][1]["payload"]
    reference = {"tagToken": "1", "kindToken": "99", "namespace": parent,
                 "numberToken": number, "markerToken": "1"}
    payload.update(platformNumberToken=target, platformUuid=platform,
                   standardActionToken=code, parentReference=reference)
    section = parse_explicit_menu(menu, "menu", auto_fill=True).section
    assert section[6][4] == ["6", target, platform, code, ["1", "99", parent, number, "1"], "0", "1"]

    menu["collections"][0]["entries"].append(child["entries"].pop())
    with pytest.raises(ValueError, match="standard-action parent reference"):
        parse_explicit_menu(menu, "menu", auto_fill=True)
    menu["collections"][0]["entries"].pop()
    child["entries"].append(_item(STD_ACTION, STANDARD, 2, 0))
    payload["standardActionToken"] = "45"
    with pytest.raises(ValueError, match="standard-action parent reference"):
        parse_explicit_menu(menu, "menu", auto_fill=True)


def test_auto_menu_preserves_two_ordered_standard_anchors():
    menu = _auto_menu()
    root = menu["collections"][0]
    second_fill = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
    other = _action(second_fill, SEPARATOR, "separator",
                    {"payloadTag": "1", "styleUuid": PANEL, "markerToken": "5"})
    other["order"] = 2
    menu["actions"].append(other)
    root["entries"].append(_item(second_fill, SEPARATOR, 3, 1))
    anchors = [{"namespace": PANEL, "itemNumber": number, "marker": "0"} for number in ("3", "1")]
    root["tail"] = {"kind": "standard", "leadingToken": "0", "modeToken": "0",
                    "anchorCountToken": "2", "anchors": anchors}
    menu["autoPanel"]["rootPlacement"].update(offsetToken="0", tailKind="standard")
    section = parse_explicit_menu(menu, "menu", auto_fill=True).section
    assert section[9][-1] == ["0", "0", ["2", PANEL, "3", "0", PANEL, "1", "0"]]

    anchors[1]["itemNumber"] = "3"
    with pytest.raises(ValueError, match="duplicate tail anchor"):
        parse_explicit_menu(menu, "menu", auto_fill=True)
    anchors[1]["itemNumber"] = "2"
    with pytest.raises(ValueError, match="tail anchor does not refer to a role-1 item"):
        parse_explicit_menu(menu, "menu", auto_fill=True)


def _captioned_bsl_menu():
    def caption(text):
        return {"versionToken": "1", "languageCountToken": "1",
                "languages": [{"languageToken": '"ru"', "textToken": f'"{text}"'}]}

    menu = _auto_menu()
    bsl_action = _action(BSL_ACTION, BSL, "bsl", {
        "payloadTag": "3", "handlerToken": '"RunAction"',
        "presentation": {
            "tagToken": "1", "handlerToken": '"RunAction"',
            "captionRecords": [caption("Заполнить"), caption("Команда"), caption("Запуск")],
            "picture": {"kind": "reference", "tagToken": "4", "modeToken": "0",
                        "references": {"firstToken": "0", "additionalTokens": []},
                        "pathToken": '""', "widthToken": "-1", "heightToken": "-1",
                        "stateToken": "1", "unverifiedSlot7": "0", "unverifiedSlot8": '""'},
            "unverifiedTail": {"slot0": "0", "slot1": "0", "slot2": "0"},
        },
    })
    bsl_action.update(order=1, flagsToken="4", captionRecords=[caption("Заполнить по условию")], trailerToken="2")
    menu["actions"][1] = bsl_action
    menu["standardTargetLinks"] = []
    menu["collections"][0]["entries"].pop()
    item = _item(BSL_ACTION, BSL, 2654, 0)
    item.update(caption=caption("Заполнить список"), overrideFlag="1")
    item["unverifiedSlots"]["slot3"] = "2"
    menu["collections"][1]["entries"].append(item)
    return menu


def test_captioned_bsl_auto_action_roundtrips(tmp_path):
    module = "Процедура RunAction(Кнопка)\nКонецПроцедуры\n"
    description = _write(tmp_path, _panel(_captioned_bsl_menu()))
    (tmp_path / "module.bsl").write_text(module, encoding="utf-8")
    generate(description, tmp_path / "build")
    repeat = tmp_path / "build/repeat/Form/MainForm"
    elements = json.loads((repeat / "Form.elem.json").read_text(encoding="utf-8"))["data"]
    raw_panel = elements["Main/Bar"]["raw"]
    assert raw_panel[-2][2] == elements["Main/Rows"]["id"]
    section = raw_panel[2][1][7]
    assert section[6] == [
        "7", BSL_ACTION, "1", BSL,
        ["3", '"RunAction"', [
            "1", '"RunAction"',
            ["1", "1", ['"ru"', '"Заполнить"']],
            ["1", "1", ['"ru"', '"Команда"']],
            ["1", "1", ['"ru"', '"Запуск"']],
            ["4", "0", ["0"], '""', "-1", "-1", "1", "0", '""'],
            ["0", "0", "0"],
        ]],
        "4", ["1", "1", ['"ru"', '"Заполнить по условию"']], "2",
    ]
    assert section[9][5:7] == [BSL_ACTION, [
        "8", '"Item2654"', "0", "2", ["1", "1", ['"ru"', '"Заполнить список"']],
        "1", PANEL, "2654", "1e2", "0", "0", "1", "0", "0", "0", "0",
    ]]
    assert (repeat / "Form.obj.bsl").read_text(encoding="utf-8-sig") == module


@pytest.mark.parametrize(("mutation", "error"), [
    (lambda action: action["captionRecords"].clear(), r"captionRecords: count differs"),
    (lambda action: action["captionRecords"][0].update(languageCountToken="0", languages=[]),
     r"captionRecords: expected one nonempty Russian text"),
    (lambda action: action["captionRecords"][0]["languages"][0].update(textToken='""'),
     r"captionRecords: expected one nonempty Russian text"),
    (lambda action: action["captionRecords"][0]["languages"][0].update(languageToken='"en"'),
     r"captionRecords: expected one nonempty Russian text"),
    (lambda action: action.update(trailerToken="1"), r"trailerToken: unsupported trailer"),
    (lambda action: action.update(trailerToken="9"), r"trailerToken: unsupported trailer"),
    (lambda action: action.update(recordTag="6", trailerPresent=False, trailerToken=None),
     r"trailerPresent: unverified trailer omission"),
])
def test_captioned_bsl_auto_action_rejects_unverified_fields(tmp_path, mutation, error):
    menu = _captioned_bsl_menu()
    mutation(menu["actions"][1])
    with pytest.raises(ValueError, match=error):
        load_description(_write(tmp_path, _panel(menu)))
