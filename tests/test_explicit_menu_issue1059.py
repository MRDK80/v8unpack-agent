"""Exact round trips for tails with fewer flat links than nested anchors."""

import json
from copy import deepcopy

import pytest
from test_explicit_auto_menu_issue823 import _auto_menu
from test_explicit_menu_issue593 import (
    _PANEL,
    _ROOT,
    _control,
    _submenu_model,
    _write_description,
)
from test_explicit_menu_issue593 import _model as _bsl_model

from examples.ordinary_form_generator import explicit_menu
from examples.ordinary_form_generator.generate import generate


def _model(links, leading, *, auto):
    if auto:
        model = _auto_menu()
        model["actions"].pop()
        model["collections"][0]["entries"].pop()
        model["standardTargetLinks"] = []
        model["autoPanel"]["rootPlacement"].update(offsetToken=leading, tailKind="linked-placement")
    else:
        model = _submenu_model()
    root = model["collections"][0]
    anchors = []
    for index in range(links + 1):
        number = str(index + 1)
        if index:
            action = deepcopy(model["actions"][0])
            action.update(order=index, uuid=f"66666666-6666-4666-8666-{index:012}")
            model["actions"].append(action)
            item = deepcopy(root["entries"][0])
            item.update(actionUuid=action["uuid"], identity={"namespace": _PANEL, "number": number})
            root["entries"].append(item)
        anchors.append({"namespace": _PANEL, "itemNumber": number, "marker": str(index % 2)})
    root["tail"] = {
        "kind": "linked-placement", "leadingToken": leading, "linkCountToken": str(links),
        "links": [{"namespace": link["namespace"], "itemNumber": link["itemNumber"]}
                  for link in anchors[:links]],
        "anchorCountToken": str(len(anchors)), "anchors": anchors,
    }
    return model


@pytest.mark.parametrize(("links", "leading", "auto"), [(1, "0", False), (2, "2", True), (2, "0", True)])
def test_linked_tail_survives_epf_roundtrip(tmp_path, links, leading, auto):
    model = _model(links, leading, auto=auto)
    expected = [leading, str(links)]
    for index in range(links):
        expected.extend((_PANEL, str(index + 1)))
    anchors = [str(links + 1)]
    for index in range(links + 1):
        anchors.extend((_PANEL, str(index + 1), str(index % 2)))
    expected.append(anchors)

    control = _control(model)
    if auto:
        control.update(autoFill=True, actionSource="form")
    artifact = generate(_write_description(tmp_path, control), tmp_path / "build")
    repeated = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    panel = json.loads(repeated.read_bytes())["data"]["Main/Bar"]["raw"][2][1]
    section = panel[7]
    assert section[6 + int(section[4])][-1] == expected
    assert section == explicit_menu.parse_explicit_menu(model, "menu", auto_fill=auto).section
    assert explicit_menu.linked_tail_to_model(expected) == model["collections"][0]["tail"]


def test_static_actions_submenu_preserves_flat_item_slot(tmp_path):
    model = _model(1, "0", auto=False)
    root, actions = model["collections"]
    actions.update(key={"namespace": _ROOT, "number": "55"}, entries=root["entries"], tail=root["tail"])
    child = ("875faa24-ba4b-4731-9f11-7a7cea99ef16", "16")
    model["collections"].append({
        "order": 2, "key": {"namespace": child[0], "number": child[1]}, "collectionTag": "5",
        "headerMarker": "0", "entries": [],
        "tail": {"leadingToken": "-1", "modeToken": "0", "anchorCountToken": "0", "anchors": []},
    })
    root_action = deepcopy(model["actions"][0])
    root_action.update(order=2, uuid="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbc")
    root_action["payload"].update(childNamespace=_ROOT, childNumberToken="55")
    model["actions"].append(root_action)
    root_item = deepcopy(actions["entries"][0])
    root_item.update(actionUuid=root_action["uuid"], identity={"namespace": _PANEL, "number": "3"})
    root["entries"] = [root_item]
    root["tail"] = {"leadingToken": "0", "modeToken": "0", "anchorCountToken": "1",
                    "anchors": [{"namespace": _PANEL, "itemNumber": "3", "marker": "0"}]}
    for action in model["actions"][:2]:
        action["payload"].update(childNamespace=child[0], childNumberToken=child[1])
        action["payload"]["parentReference"]["numberToken"] = "55"
    first_entry = actions["entries"][0]
    first_entry["overrideFlag"] = "0"
    first_entry["unverifiedSlots"].update(slot3="0", slot8="99", slot13="0")

    artifact = generate(_write_description(tmp_path, _control(model)), tmp_path / "build")
    repeated = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    section = json.loads(repeated.read_bytes())["data"]["Main/Bar"]["raw"][2][1][7]
    assert section == explicit_menu.parse_explicit_menu(model, "menu").section
    assert section[9][-1] == ["0", "0", ["1", _PANEL, "3", "0"]]
    assert section[10][6][8] == "99"
    assert section[10][-1] == ["0", "1", _PANEL, "1", ["2", _PANEL, "1", "0", _PANEL, "2", "1"]]

    actions["tail"]["links"][0]["itemNumber"] = "2"
    actions["tail"]["anchors"].reverse()
    with pytest.raises(ValueError, match="slot8"):
        explicit_menu.parse_explicit_menu(model, "menu")


@pytest.mark.parametrize("auto", [False, True])
@pytest.mark.parametrize(("change", "error"), [
    ("flatCount", "link count differs"),
    ("anchorCount", "anchor count differs"),
    ("missing", "tail anchor does not refer to a role-1 item in its collection"),
    ("order", "flat links must match the prefix"),
    ("role", "tail anchor does not refer to a role-1 item in its collection"),
])
def test_linked_tail_rejects_invalid_declarations(auto, change, error):
    model = _model(2, "0", auto=auto)
    tail = model["collections"][0]["tail"]
    if change == "flatCount":
        tail["linkCountToken"] = "1"
    elif change == "anchorCount":
        tail["anchorCountToken"] = "2"
    elif change == "missing":
        tail["anchors"][-1]["itemNumber"] = "99"
    elif change == "order":
        tail["links"].reverse()
    else:
        entry = model["collections"][0]["entries"][-1]
        action = _bsl_model()["actions"][0]
        action.update(uuid=entry["actionUuid"], order=2, flagsToken="0",
                      captionRecords=[], bslActionExtension=None)
        if auto:
            action["trailerPresent"] = True
        model["actions"][-1] = action
        entry.update(role="0", actionClass=action["classUuid"])
    with pytest.raises(ValueError, match=error):
        explicit_menu.parse_explicit_menu(model, "menu", auto_fill=auto)


@pytest.mark.parametrize("index", [1, -1])
def test_native_linked_tail_rejects_invalid_wire_counts(index):
    wire = ["0", "1", _PANEL, "1", ["2", _PANEL, "1", "0", _PANEL, "2", "0"]]
    if index == 1:
        wire[1] = "2"
    else:
        wire[-1][0] = "3"
    with pytest.raises(ValueError, match="count differs"):
        explicit_menu.linked_tail_to_model(wire)
