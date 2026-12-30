"""Round trips of native submenu references and shared separator actions."""

import json
from copy import deepcopy

import pytest
from test_explicit_auto_menu_issue823 import _auto_menu
from test_explicit_menu_issue593 import (
    _ACTION,
    _BSL,
    _PANEL,
    _ROOT,
    _SEPARATOR,
    _control,
    _model,
    _submenu_model,
    _write_description,
)

from examples.ordinary_form_generator.explicit_menu import parse_explicit_menu
from examples.ordinary_form_generator.generate import generate

_PLATFORM = "875faa24-ba4b-4731-9f11-7a7cea99ef16"
_OTHER_PLATFORM = "cbcbb11d-a355-470e-990c-87f7bbfb2146"
_FOREIGN = "dddddddd-dddd-4ddd-8ddd-dddddddddddd"
_SECOND_ACTION = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbc"


def _key(namespace, number):
    return {"namespace": namespace, "number": number}


def _collection(model, key):
    tail = {"leadingToken": "0", "modeToken": "0", "anchorCountToken": "0", "anchors": []}
    if model["schemaVersion"] == 1:
        tail["kind"] = "standard"
    collection = {"order": len(model["collections"]), "key": _key(*key),
                  "collectionTag": "5", "headerMarker": "0", "entries": [], "tail": tail}
    model["collections"].append(collection)
    return collection


def _platform_menu(container, parent, child, child_present, parent_present):
    model = _submenu_model()
    root, child_collection = model["collections"]
    child_collection["key"] = _key(*child)
    if not child_present:
        model["collections"].pop()
    target = root if container == (_ROOT, "4") else _collection(model, container)
    if target is not root:
        target["entries"], root["entries"] = root["entries"], []
        target["tail"] = root["tail"]
        root["tail"] = {"leadingToken": "0", "modeToken": "0", "anchorCountToken": "0", "anchors": []}
    if parent == (_ROOT, "55") and parent_present:
        _collection(model, parent)
    payload = model["actions"][0]["payload"]
    payload.update(childNamespace=child[0], childNumberToken=child[1])
    payload["parentReference"].update(namespace=parent[0], numberToken=parent[1])
    return model, target


def _repeated_section(tmp_path, model, *, auto=False):
    control = _control(model)
    if auto:
        control.update(autoFill=True, actionSource=None)
    artifact = generate(_write_description(tmp_path, control), tmp_path / "build")
    repeated = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    return json.loads(repeated.read_bytes())["data"]["Main/Bar"]["raw"][2][1][7]


@pytest.mark.parametrize(("container", "parent", "child", "child_present", "parent_present"), [
    ((_ROOT, "4"), (_ROOT, "4"), (_PLATFORM, "16"), False, True),
    ((_ROOT, "4"), (_ROOT, "55"), (_OTHER_PLATFORM, "3"), False, True),
    ((_ROOT, "4"), (_ROOT, "55"), (_PLATFORM, "15"), True, False),
    ((_ROOT, "55"), (_ROOT, "4"), (_PLATFORM, "15"), True, True),
    ((_PANEL, "22"), (_ROOT, "4"), (_PLATFORM, "16"), True, True),
])
def test_platform_submenu_links_roundtrip(tmp_path, container, parent, child, child_present, parent_present):
    model, target = _platform_menu(container, parent, child, child_present, parent_present)
    section = _repeated_section(tmp_path, model)
    assert section[5][4] == ["4", *child, ["1", "99", *parent, "1"], "0", "0"]
    assert [row[1:3] for row in section[7:]] == [list(row["key"].values()) for row in model["collections"]]
    wire = section[7 + target["order"]]
    assert wire[5:6] == [_ACTION]
    assert wire[6][6:10] == [_PANEL, "1", "1e2", "1"]
    assert wire[-1][2] == ["1", _PANEL, "1", "0"]


@pytest.mark.parametrize(("container", "parent", "child", "child_present", "parent_present"), [
    ((_ROOT, "4"), (_ROOT, "4"), (_PLATFORM, "900"), False, True),
    ((_ROOT, "4"), (_ROOT, "4"), (_FOREIGN, "16"), False, True),
    ((_ROOT, "4"), (_ROOT, "55"), (_PLATFORM, "16"), False, False),
    ((_ROOT, "4"), (_ROOT, "56"), (_PLATFORM, "16"), True, False),
    ((_FOREIGN, "22"), (_ROOT, "4"), (_PLATFORM, "16"), True, True),
])
def test_platform_menu_rejects_unresolved_submenu_links(container, parent, child, child_present, parent_present):
    model, _ = _platform_menu(container, parent, child, child_present, parent_present)
    with pytest.raises(ValueError, match="submenu link differs from panel keys"):
        parse_explicit_menu(model, "menu")


@pytest.mark.parametrize("field", ["role", "marker"])
def test_platform_menu_requires_observed_link_role_and_marker(field):
    model, target = _platform_menu((_ROOT, "4"), (_ROOT, "4"), (_PLATFORM, "16"), False, True)
    if field == "role":
        target["entries"][0]["role"] = "0"
    else:
        model["actions"][0]["payload"]["parentReference"]["markerToken"] = "0"
    with pytest.raises(ValueError, match="submenu link differs from panel keys"):
        parse_explicit_menu(model, "menu")


@pytest.mark.parametrize("exact_payload", [True, False])
@pytest.mark.parametrize("actions_menu", [False, True])
def test_auto_nested_item_repeats_root_submenu_link(tmp_path, exact_payload, actions_menu):
    model = _auto_menu()
    root, nested = model["collections"]
    model["actions"].pop()
    root["entries"].pop()
    model["standardTargetLinks"] = []
    if actions_menu:
        nested["key"] = _key(_ROOT, "55")
        model["actions"][0]["payload"].update(childNamespace=_ROOT, childNumberToken="55")
    child = _collection(model, (_PLATFORM, "6"))
    second = deepcopy(model["actions"][0])
    second.update(uuid=_SECOND_ACTION, order=1)
    second["payload"].update(childNamespace=_PLATFORM, childNumberToken="6")
    model["actions"].append(second)
    item = deepcopy(root["entries"][0])
    item.update(actionUuid=_SECOND_ACTION, identity=_key(_PANEL, "2"))
    root["entries"].append(item)
    shared = deepcopy(second)
    shared.update(uuid="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbd", order=2)
    if not exact_payload:
        shared["payload"]["parentReference"]["markerToken"] = "0"
    model["actions"].append(shared)
    item = deepcopy(item)
    item.update(actionUuid=shared["uuid"], identity=_key(_PANEL, "3"))
    nested["entries"].append(item)
    if not exact_payload:
        with pytest.raises(ValueError, match="submenu link differs from panel keys"):
            parse_explicit_menu(model, "menu", auto_fill=True)
        return
    section = _repeated_section(tmp_path, model, auto=True)
    assert section[6][4] == section[7][4] == ["4", _PLATFORM, "6", ["1", "99", _ROOT, "4", "1"], "0", "0"]
    assert section[10][5] == shared["uuid"]
    assert section[11][1:3] == list(child["key"].values())


def _shared_separator():
    model = _submenu_model()
    root, nested = model["collections"]
    nested["key"] = _key(_ROOT, "55")
    model["actions"][0]["payload"].update(childNamespace=_ROOT, childNumberToken="55")
    action = _model()["actions"][0]
    action.update(order=1, uuid=_SECOND_ACTION, classUuid=_SEPARATOR, className="separator",
                  payload={"payloadTag": "1", "styleUuid": "9d0a2e40-b978-11d4-84b6-008048da06df",
                           "markerToken": "0"}, flagsToken="0", captionRecords=[], bslActionExtension=None)
    model["actions"].append(action)
    for number, collection in enumerate((root, nested), 2):
        item = deepcopy(root["entries"][0])
        item.update(actionUuid=_SECOND_ACTION, actionClass=_SEPARATOR, role="2", identity=_key(_PANEL, str(number)))
        collection["entries"].append(item)
    return model


def test_root_and_nested_separators_share_one_action(tmp_path):
    section = _repeated_section(tmp_path, _shared_separator())
    assert section[4] == "2"
    assert section[6][1] == section[8][7] == section[9][5] == _SECOND_ACTION
    assert section[8][8][6:10] == [_PANEL, "2", "1e2", "2"]
    assert section[9][6][6:10] == [_PANEL, "3", "1e2", "2"]


@pytest.mark.parametrize("change", ["role", "same_collection", "third_item", "bsl", "unused", "unknown"])
def test_invalid_action_multiplicity_is_rejected(change):
    model = _shared_separator()
    root, nested = model["collections"]
    if change == "role":
        nested["entries"][0]["role"] = "0"
    elif change == "same_collection":
        root["entries"].extend(nested["entries"])
        nested["entries"].clear()
    elif change == "third_item":
        repeated = deepcopy(nested["entries"][0])
        repeated["identity"]["number"] = "4"
        nested["entries"].append(repeated)
    elif change == "bsl":
        model["actions"][1] = _model()["actions"][0]
        model["actions"][1].update(order=1, uuid=_SECOND_ACTION)
        root["entries"][1]["actionClass"] = _BSL
        nested["entries"][0]["actionClass"] = _BSL
    elif change == "unused":
        root["entries"].pop()
        nested["entries"].clear()
    else:
        nested["entries"][0]["actionUuid"] = _FOREIGN
    error = "unknown action" if change == "unknown" else "one-to-one UUID links"
    with pytest.raises(ValueError, match=error):
        parse_explicit_menu(model, "menu")
