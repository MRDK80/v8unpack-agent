"""Short static menu records from format 26, with synthetic names and UUIDs."""

import json
from copy import deepcopy

import pytest
from test_explicit_menu_issue593 import (
    _ACTION,
    _PANEL,
    _ROOT,
    _SEPARATOR,
    _SUBMENU,
    _control,
    _model,
    _write_description,
    _zero_trailer_model,
)

from examples.ordinary_form_generator.explicit_menu import parse_explicit_menu
from examples.ordinary_form_generator.generate import generate

_STANDARD = "fbe38877-b914-4fd5-8540-07dde06ba2e1"
_ZERO = "00000000-0000-0000-0000-000000000000"
_EXCHANGE_MODE = "6dfaadbf-0a98-4cf4-ae45-b00d0323ef66"
_DEFAULT_MODE = "9d0a2e40-b978-11d4-84b6-008048da06df"
_PLATFORM_SUBMENU = "875faa24-ba4b-4731-9f11-7a7cea99ef16"
_FORM_CONTEXT = ["1", "0", "357c6a54-357d-425d-a2bd-22f4f6e86c87", "2147483647", "0"]


def _short_menu(form_target):
    model = _model()
    if form_target:
        target, code, reference = "7", "140", _FORM_CONTEXT
        mode = _EXCHANGE_MODE, "1"
        model["formTargetActions"] = [_ACTION]
    else:
        target, code, reference = "4294967295", "93", ["1", "99", _ROOT, "4", "1"]
        mode = _DEFAULT_MODE, "0"
    model["staticPanelMode"] = dict(zip(("modeUuid", "modeToken"), mode))
    model["actions"][0].update(
        recordTag="6", trailerPresent=False, trailerToken=None, classUuid=_STANDARD,
        className="standard", flagsToken="0", captionRecords=[], bslActionExtension=None,
        payload={"payloadTag": "6", "platformNumberToken": target, "platformUuid": _ZERO,
                 "standardActionToken": code,
                 "parentReference": dict(zip(
                     ("tagToken", "kindToken", "namespace", "numberToken", "markerToken"), reference,
                 )),
                 "unverifiedSlot5": "0", "unverifiedSlot6": "1"},
    )
    entry = model["collections"][0]["entries"][0]
    entry.update(itemTag="7", recordShape="short-7", actionClass=_STANDARD,
                 overrideFlag="1" if form_target else "0", display="1" if form_target else "0")
    for slot in ("slot13", "slot14", "slot15"):
        del entry["unverifiedSlots"][slot]
    return model, ["6", _ACTION, "1", _STANDARD, ["6", target, _ZERO, code, reference, "0", "1"], "0"]


@pytest.mark.parametrize("code", ["140", "141", "142"])
def test_short_static_zero_flags_are_not_a_zero_trailer(code):
    model, _ = _short_menu(True)
    action = model["actions"][0]
    action["payload"]["standardActionToken"] = code
    menu = parse_explicit_menu(model, "Bar.explicitMenu")
    assert menu.section[5][5:] == ["0"]
    assert menu.section[5][4][1] == "7"

    model = _zero_trailer_model(code)
    model["actions"][0]["payload"]["platformNumberToken"] = "7"
    model["formTargetActions"] = [_ACTION]
    with pytest.raises(ValueError, match="unverified form-level standard action"):
        parse_explicit_menu(model, "Bar.explicitMenu")


@pytest.mark.parametrize("form_target", [True, False])
def test_static_short_definition_and_item_roundtrip(tmp_path, form_target):
    model, definition = _short_menu(form_target)
    path = _write_description(tmp_path, _control(model))
    if form_target:
        description = json.loads(path.read_bytes())
        description["pages"][0]["controls"].extend(
            {"kind": "label", "name": f"Label{index}", "title": f"Label {index}",
             "rect": [4 + index, 34, 30 + index, 49]} for index in range(6)
        )
        path.write_text(json.dumps(description), encoding="utf-8")
    artifact = generate(path, tmp_path / "build")
    assert artifact.is_file()
    repeated = tmp_path / "build/repeat/Form/MainForm/Form.elem.json"
    data = json.loads(repeated.read_bytes())["data"]
    panel = data["Main/Bar"]["raw"]
    override = "1" if form_target else "0"
    item = ["7", '"Run"', "0", "1", ["1", "1", ['"ru"', '"Run"']], override,
            _PANEL, "1", "1e2", "0", override, "1", "0"]
    mode = model["staticPanelMode"]
    assert panel[2][1][3] == "0"
    assert panel[2][1][7:12] == [
        ["5", _PANEL, "2", "1", "1", definition, "1",
         ["5", _ROOT, "4", "0", "1", _ACTION, item, ["-1", "0", ["0"]]]],
        _ROOT, "4", mode["modeUuid"], mode["modeToken"],
    ]
    if form_target:
        assert {entry["id"] for entry in data.values() if isinstance(entry, dict) and "id" in entry} == {
            "2", "3", "4", "5", "6", "8", "9",
        }


def test_short_static_menu_keeps_both_platform_submenu_placements(tmp_path):
    model, definition = _short_menu(form_target=False)
    root = model["collections"][0]
    nested = deepcopy(root)
    nested.update(order=1, key={"namespace": _ROOT, "number": "55"}, entries=[])
    model["collections"].append(nested)

    def add_entry(collection, class_uuid, class_name, payload, role):
        order = len(model["actions"])
        uid = f"bbbbbbbb-bbbb-4bbb-8bbb-{order:012}"
        action = dict(model["actions"][0], order=order, uuid=uid, classUuid=class_uuid,
                      className=class_name, payload=payload)
        item = deepcopy(root["entries"][0])
        item.update(actionUuid=uid, actionClass=class_uuid, role=role,
                    identity={"namespace": _PANEL, "number": str(order + 1)})
        model["actions"].append(action)
        collection["entries"].append(item)
        return item

    def parent(key):
        return {"tagToken": "1", "kindToken": "99", "namespace": _ROOT,
                "numberToken": key, "markerToken": "1"}

    for collection, namespace, number in ((root, _ROOT, "55"), (root, _PLATFORM_SUBMENU, "16"),
                                          (nested, _PLATFORM_SUBMENU, "16")):
        add_entry(collection, _SUBMENU, "submenu",
                  {"payloadTag": "4", "childNamespace": namespace, "childNumberToken": number,
                   "parentReference": parent(collection["key"]["number"]),
                   "unverifiedSlot4": "0", "unverifiedSlot5": "0"}, "1")
    add_entry(nested, _STANDARD, "standard",
              dict(model["actions"][0]["payload"], parentReference=parent("55")), "0")
    separator = add_entry(root, _SEPARATOR, "separator",
                          {"payloadTag": "1", "styleUuid": _DEFAULT_MODE, "markerToken": "0"}, "2")
    separator["unverifiedSlots"]["slot3"] = "2"
    model["sectionHeader"]["nextActionNumberToken"] = "7"
    path = _write_description(tmp_path, _control(model))
    generate(path, tmp_path / "build")
    data = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    section = data["Main/Bar"]["raw"][2][1][7]
    assert section[4] == "6"
    assert section[5] == definition
    for index, key in ((7, "4"), (8, "55")):
        assert section[index][4] == ["4", _PLATFORM_SUBMENU, "16", ["1", "99", _ROOT, key, "1"], "0", "0"]
    assert section[9][4][4] == ["1", "99", _ROOT, "55", "1"]
    assert [section[12][2], section[13][2]] == ["4", "55"]
    assert section[12][-2][2:4] == ["0", "2"]


@pytest.mark.parametrize("change, message", [
    ("parent", "parent reference differs"),
    ("itemTail", "expected keys"),
    ("itemSlot", "unverified short static"),
    ("definitionTrailer", "unverified trailer omission"),
    ("longItem", "short static definitions and items must be paired"),
    ("mode", "unverified static panel mode pair"),
    ("target", "missing form-level standard action"),
])
def test_static_short_menu_rejects_unverified_records(change, message):
    model, _ = _short_menu(change == "target")
    action = model["actions"][0]
    entry = model["collections"][0]["entries"][0]
    if change == "parent":
        action["payload"]["parentReference"]["numberToken"] = "55"
    elif change == "itemTail":
        entry["unverifiedSlots"]["slot13"] = "0"
    elif change == "itemSlot":
        entry["unverifiedSlots"]["slot3"] = "2"
    elif change == "definitionTrailer":
        action["trailerToken"] = "1"
    elif change == "longItem":
        entry.update(itemTag="8", recordShape="long-8")
        entry["unverifiedSlots"].update(slot13="0", slot14="0", slot15="0")
    elif change == "mode":
        model["staticPanelMode"]["modeUuid"] = _EXCHANGE_MODE
    else:
        del model["formTargetActions"]
    with pytest.raises(ValueError, match=message):
        parse_explicit_menu(model, "menu")
