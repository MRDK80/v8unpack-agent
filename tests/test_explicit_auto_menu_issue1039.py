"""Observed Fill links and separator fields in ordinary auto-filled panels."""

import json

import pytest
from test_explicit_auto_menu_issue823 import (
    MODE,
    PANEL,
    SEPARATOR,
    SUB_ACTION,
    _action,
    _auto_menu,
    _caption,
    _item,
    _panel,
    _write,
)

from examples.ordinary_form_generator.explicit_menu import parse_explicit_menu
from examples.ordinary_form_generator.generate import generate

_CHILD = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
_SEPARATOR_ID = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee"


def _menu(flags, slot3, display, *, zero_slot11=False):
    menu = _auto_menu()
    root, child = menu["collections"]
    child.update(order=0, key={"namespace": _CHILD, "number": "5"}, headerMarker="0")
    child["tail"]["leadingToken"] = "-1"
    root.update(order=1, tail={"kind": "standard", "leadingToken": "0", "modeToken": "0",
                              "anchorCountToken": "1", "anchors": root["tail"]["placements"]})
    menu["collections"] = [child, root]
    menu["autoPanel"]["rootPlacement"].update(collectionOrder=1, offsetToken="0", tailKind="standard")
    fill = _action(SUB_ACTION, SEPARATOR, "separator",
                   {"payloadTag": "1", "styleUuid": _CHILD, "markerToken": "5"})
    caption = {"versionToken": "1", "languageCountToken": "1",
               "languages": [{"languageToken": '"ru"', "textToken": '"Заполнить"'}]}
    captions = {"0": [], "2": [caption], "6": [_caption(), _caption()]}
    fill.update(flagsToken=flags, captionRecords=captions[flags], trailerToken="2")
    menu["actions"][0] = fill
    item = root["entries"][0]
    item.update(actionClass=SEPARATOR, overrideFlag="1", display=display)
    item["unverifiedSlots"]["slot3"] = slot3
    if zero_slot11:
        separator = _action(_SEPARATOR_ID, SEPARATOR, "separator",
                            {"payloadTag": "1", "styleUuid": MODE, "markerToken": "0"})
        separator.update(order=2, flagsToken="6", captionRecords=[_caption(), _caption()], trailerToken="2")
        menu["actions"].append(separator)
        item = _item(_SEPARATOR_ID, SEPARATOR, 3, 2)
        item["unverifiedSlots"].update(slot3="2", slot11="0")
        root["entries"].insert(1, item)
    return menu


@pytest.mark.parametrize(("flags", "slot3", "display", "zero_slot11"), [
    ("2", "4", "2", False),
    ("6", "166", "2", False),
    ("6", "847", "2", False),
    ("6", "887", "0", False),
    ("0", "796", "0", False),
    ("6", "604", "0", False),
    ("6", "605", "0", False),
    ("6", "2", "0", True),
])
def test_observed_auto_menu_roundtrip(tmp_path, flags, slot3, display, zero_slot11):
    menu = _menu(flags, slot3, display, zero_slot11=zero_slot11)
    expected_section = parse_explicit_menu(menu, "Bar.explicitMenu", auto_fill=True).section
    generated = tmp_path / "build"
    assert generate(_write(tmp_path, _panel(menu)), generated).is_file()
    dump = generated / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(dump.read_text(encoding="utf-8"))["data"]
    panel = data["Main/Bar"]["raw"]
    table_id = str(data["Main/Rows"]["id"])
    expected_section[6][4][1] = table_id
    assert panel[2][1][7:12] == [expected_section, *menu["rootKey"], MODE, "0"]
    assert panel[-2][2] == table_id
    root = expected_section[-1]
    assert root[6][3] == slot3
    assert root[-1] == ["0", "0", ["1", PANEL, "1", "0"]]
    assert (root[8][11] == "0") == zero_slot11


@pytest.mark.parametrize(("flags", "slot3", "display", "field", "bad_value"), [
    ("2", "4", "2", "markerToken", "6"),
    ("2", "4", "2", "trailerToken", "1"),
    ("2", "4", "2", "slot3", "166"),
    ("2", "4", "2", "overrideFlag", "0"),
    ("6", "166", "2", "markerToken", "6"),
    ("6", "166", "2", "slot3", "167"),
    ("6", "847", "2", "display", "0"),
    ("6", "887", "0", "display", "2"),
    ("6", "887", "0", "role", "2"),
    ("6", "887", "0", "anchorCountToken", "0"),
    ("0", "796", "0", "slot3", "604"),
    ("6", "604", "0", "slot3", "796"),
    ("0", "796", "0", "markerToken", "6"),
    ("6", "604", "0", "anchorCountToken", "0"),
    ("0", "796", "0", "display", "2"),
    ("6", "604", "0", "trailerToken", "1"),
    ("6", "605", "0", "slot3", "606"),
    ("0", "796", "0", "slot3", "605"),
])
def test_native_fill_link_rejects_unverified_combinations(flags, slot3, display, field, bad_value):
    menu = _menu(flags, slot3, display)
    action = menu["actions"][0]
    root = menu["collections"][1]
    item = root["entries"][0]
    if field == "anchorCountToken":
        root["tail"]["anchors"] = []
    for record in (action, action["payload"], item, item["unverifiedSlots"], root["tail"]):
        if field in record:
            record[field] = bad_value
            break
    else:
        pytest.fail(f"Unknown test field {field}")
    with pytest.raises(ValueError, match="unverified auto-menu (fill entry|item token)"):
        parse_explicit_menu(menu, "Bar.explicitMenu", auto_fill=True)


@pytest.mark.parametrize(("field", "bad_value"), [
    ("flagsToken", "0"), ("markerToken", "1"), ("trailerToken", "1"),
    ("role", "1"), ("slot3", "1"), ("slot13", "1"),
])
def test_zero_slot11_requires_the_observed_separator(field, bad_value):
    menu = _menu("6", "2", "0", zero_slot11=True)
    action = menu["actions"][-1]
    item = menu["collections"][1]["entries"][1]
    if field == "flagsToken":
        action["captionRecords"] = []
    for record in (action, action["payload"], item, item["unverifiedSlots"]):
        if field in record:
            record[field] = bad_value
            break
    else:
        pytest.fail(f"Unknown test field {field}")
    with pytest.raises(ValueError, match=r"slot11: expected '1'"):
        parse_explicit_menu(menu, "Bar.explicitMenu", auto_fill=True)
