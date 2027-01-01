"""Synthetic contract for the optional explicit ordinary-panel menu format."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.explicit_menu import parse_explicit_menu
from examples.ordinary_form_generator.generate import generate

_ROOT = "b78f2e80-ec68-11d4-9dcf-0050bae2bc79"
_PANEL = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
_ACTION = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
_BSL = "e1692cc2-605b-4535-84dd-28440238746c"
_SUBMENU = "c93a51ed-b2d1-47f1-948d-38373f8710af"
_SEPARATOR = "abde0c9a-18a6-4e0c-bbaa-af26b911b3e6"


def _caption(text: str) -> dict:
    return {"versionToken": "1", "languageCountToken": "1",
            "languages": [{"languageToken": '"ru"', "textToken": f'"{text}"'}]}


def _picture() -> dict:
    return {"kind": "reference", "tagToken": "4", "modeToken": "0",
            "references": {"firstToken": "0", "additionalTokens": []},
            "pathToken": '""', "widthToken": "-1", "heightToken": "-1",
            "stateToken": "1", "unverifiedSlot7": "0", "unverifiedSlot8": '""'}


def _built_in_picture(standard_id: str) -> dict:
    picture = _picture()
    picture["modeToken"] = "1"
    picture["references"]["firstToken"] = standard_id
    return picture


def _as_embedded_with_negative_id(picture: dict) -> None:
    picture.pop("unverifiedSlot7")
    picture.update(kind="embedded", modeToken="3", unverifiedSlot8="0", unverifiedSlot9='""',
                   imageDataToken="#base64:iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==")


def _model() -> dict:
    return {
        "schemaVersion": 0, "rootKey": [_ROOT, "4"],
        "sectionHeader": {"tagToken": "5", "actionNamespace": _PANEL,
                          "nextActionNumberToken": "2", "modeToken": "1"},
        "actions": [{
            "order": 0, "recordTag": "7", "uuid": _ACTION,
            "availabilityToken": "1", "classUuid": _BSL, "className": "bsl",
            "payload": {"payloadTag": "3", "handlerToken": '"DoWork"',
                        "presentation": {"tagToken": "1", "handlerToken": '"DoWork"',
                                         "captionRecords": [_caption("Run")] * 3,
                                         "picture": _picture(),
                                         "unverifiedTail": {"slot0": "0", "slot1": "0", "slot2": "0"}}},
            "flagsToken": "14", "captionRecords": [_caption("First"), _caption("Second")],
            "pictureOverride": None,
            "bslActionExtension": {"auxiliary": {"slot0": "0", "slot1": "122", "slot2": "0"}},
            "auxiliaryOtherClass": None, "trailerToken": "1",
        }],
        "collections": [{
            "order": 0, "key": {"namespace": _ROOT, "number": "4"},
            "collectionTag": "5", "headerMarker": "0",
            "entries": [{"actionUuid": _ACTION, "actionClass": _BSL, "itemTag": "8",
                         "nameToken": '"Run"', "displayName": "Run", "caption": _caption("Run"),
                         "overrideFlag": "1", "identity": {"namespace": _PANEL, "number": "1"},
                         "role": "0", "display": "0",
                         "unverifiedSlots": {"slot2": "0", "slot3": "1", "slot8": "1e2",
                                             "slot11": "1", "slot12": "0", "slot13": "1",
                                             "slot14": "0", "slot15": "0"}}],
            "tail": {"leadingToken": "-1", "modeToken": "0", "anchorCountToken": "0", "anchors": []},
        }],
    }


def _write_description(tmp_path, control: dict):
    description = {"version": 1, "title": "", "size": [180, 90], "module": "module.bsl",
                   "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [control]}]}
    path = tmp_path / "description.json"
    path.write_text(json.dumps(description, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("Процедура DoWork(Кнопка)\nКонецПроцедуры\n", encoding="utf-8")
    return path


def _submenu_model() -> dict:
    model = _model()
    action = model["actions"][0]
    action.update(classUuid=_SUBMENU, className="submenu", flagsToken="0", captionRecords=[],
                  payload={"payloadTag": "4", "childNamespace": _PANEL, "childNumberToken": "5",
                           "parentReference": {"tagToken": "1", "kindToken": "99",
                                               "namespace": _ROOT, "numberToken": "4", "markerToken": "1"},
                           "unverifiedSlot4": "0", "unverifiedSlot5": "0"},
                  bslActionExtension=None)
    root = model["collections"][0]
    root["entries"][0].update(actionClass=_SUBMENU, role="1")
    root["tail"] = {"leadingToken": "1", "modeToken": "0", "anchorCountToken": "1",
                    "anchors": [{"namespace": _PANEL, "itemNumber": "1", "marker": "0"}]}
    model["collections"].append({"order": 1, "key": {"namespace": _PANEL, "number": "5"},
                                 "collectionTag": "5", "headerMarker": "0", "entries": [],
                                 "tail": {"leadingToken": "-1", "modeToken": "0",
                                          "anchorCountToken": "0", "anchors": []}})
    return model


def _control(model: dict) -> dict:
    return {"kind": "commandPanel", "name": "Bar", "rect": [4, 4, 175, 30],
            "explicitMenu": model}


def _observed_mask_model(action_class: str, flags: int) -> dict:
    model = _model()
    action = model["actions"][0]
    action["flagsToken"] = str(flags)
    action["captionRecords"] = [_caption("First")] * (1 if flags in (2, 3, 5, 11) else 2 if flags == 15 else 0)
    action["pictureOverride"] = _picture() if flags & 1 else None
    action["bslActionExtension"] = (
        {"auxiliary": {"slot0": "0", "slot1": "122", "slot2": "0"}}
        if action_class == "bsl" and flags & 8 else None
    )
    if action_class == "separator":
        action.update(classUuid=_SEPARATOR, className="separator",
                      payload={"payloadTag": "1", "styleUuid": _PANEL, "markerToken": "5"},
                      auxiliaryOtherClass={"slot0": "0", "slot1": "117", "slot2": "0"}
                      if flags == 15 else None)
        model["collections"][0]["entries"][0]["actionClass"] = _SEPARATOR
    return model


@pytest.mark.parametrize("action_class,flags,field_count", [
    ("bsl", 2, 8), ("bsl", 3, 9), ("bsl", 11, 10),
    ("separator", 1, 8), ("separator", 5, 9), ("separator", 15, 11),
])
def test_observed_extended_action_masks_roundtrip(tmp_path, action_class, flags, field_count):
    model = _observed_mask_model(action_class, flags)
    artifact = generate(_write_description(tmp_path, _control(model)), tmp_path / "build")
    assert artifact.is_file()
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    action = repeated["data"]["Main/Bar"]["raw"][2][1][7][5]
    assert action[5] == str(flags)
    assert len(action) == field_count
    if action_class == "separator" and flags == 5:
        assert action[6] == ["1", "1", ['"ru"', '"First"']]
        assert action[7][0] == "4"
    if action_class == "separator" and flags == 15:
        assert action[-2] == ["0", "117", "0"]


@pytest.mark.parametrize("standard_id", ["-13", "-10"])
def test_explicit_menu_preserves_built_in_picture_id(tmp_path, standard_id):
    model = _observed_mask_model("separator", 1)
    model["actions"][0]["pictureOverride"] = _built_in_picture(standard_id)
    artifact = generate(_write_description(tmp_path, _control(model)), tmp_path / "build")
    assert artifact.is_file()
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    picture = repeated["data"]["Main/Bar"]["raw"][2][1][7][5][6]
    assert picture == ["4", "1", [standard_id], '""', "-1", "-1", "1", "0", '""']


@pytest.mark.parametrize("kind", ["uuid", "embedded"])
def test_explicit_menu_keeps_previous_picture_variants(tmp_path, kind):
    model = _observed_mask_model("separator", 1)
    picture = _picture()
    picture["references"]["additionalTokens"] = [_PANEL]
    if kind == "uuid":
        picture["modeToken"] = "1"
    else:
        picture.pop("unverifiedSlot7")
        picture.update(kind="embedded", modeToken="3", unverifiedSlot8="0", unverifiedSlot9='""',
                       imageDataToken="#base64:iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==")
    model["actions"][0]["pictureOverride"] = picture
    artifact = generate(_write_description(tmp_path, _control(model)), tmp_path / "build")
    assert artifact.is_file()
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    actual = repeated["data"]["Main/Bar"]["raw"][2][1][7][5][6]
    assert actual[:3] == ["4", "1" if kind == "uuid" else "3", ["0", _PANEL]]
    if kind == "embedded":
        assert actual[7][0][0] == picture["imageDataToken"]


def test_static_bsl_picture_override_of_calendar_roundtrips(tmp_path):
    model = _observed_mask_model("bsl", 15)
    picture = _built_in_picture("-5")
    picture["stateToken"] = "0"
    model["actions"][0]["pictureOverride"] = picture
    artifact = generate(_write_description(tmp_path, _control(model)), tmp_path / "build")
    assert artifact.is_file()
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    section = repeated["data"]["Main/Bar"]["raw"][2][1][7]
    action = section[5]
    assert action[1] == section[7][5] == _ACTION
    assert action[4][1] == '"DoWork"'
    assert action[8] == ["4", "1", ["-5"], '""', "-1", "-1", "0", "0", '""']


@pytest.mark.parametrize("change", [
    lambda p: p["references"].update(firstToken="-6"),
    lambda p: p["references"].update(additionalTokens=[_PANEL]),
    lambda p: p.update(modeToken="0"),
    lambda p: p.update(pathToken='"other"'),
    lambda p: p.update(widthToken="0"),
    lambda p: p.update(heightToken="0"),
    lambda p: p.update(stateToken="2"),
    lambda p: p.update(unverifiedSlot7="1"),
    lambda p: p.update(unverifiedSlot8='"other"'),
    _as_embedded_with_negative_id,
])
def test_static_bsl_calendar_override_rejects_unverified_layout(change):
    model = _observed_mask_model("bsl", 15)
    picture = _built_in_picture("-5")
    picture["stateToken"] = "0"
    change(picture)
    model["actions"][0]["pictureOverride"] = picture
    with pytest.raises(ValueError, match=r"pictureOverride: unsupported built-in picture layout"):
        parse_explicit_menu(model, "Bar")


@pytest.mark.parametrize("context", ["separator", "bsl-flags-1", "presentation", "auto"])
def test_calendar_picture_state_zero_requires_static_bsl_override_with_flags_15(context):
    model = _observed_mask_model("separator" if context == "separator" else "bsl",
                                 1 if context in ("separator", "bsl-flags-1") else 15)
    picture = _built_in_picture("-5")
    picture["stateToken"] = "0"
    action = model["actions"][0]
    if context == "presentation":
        action["payload"]["presentation"]["picture"] = picture
    else:
        action["pictureOverride"] = picture
    auto = context == "auto"
    if auto:
        model.update(schemaVersion=1, autoPanel={}, standardTargetLinks=[])
        action["trailerPresent"] = True
    with pytest.raises(ValueError, match="unsupported built-in picture layout"):
        parse_explicit_menu(model, "Bar", auto_fill=auto)


@pytest.mark.parametrize("change", [
    lambda p: p.update(modeToken="0"),
    lambda p: p.update(modeToken="3"),
    lambda p: p["references"].update(additionalTokens=[_PANEL]),
    lambda p: p.update(pathToken='"other"'),
    lambda p: p.update(widthToken="0"),
    lambda p: p.update(stateToken="0"),
    lambda p: p.update(unverifiedSlot7="1"),
    lambda p: p["references"].update(firstToken="-0"),
    lambda p: p["references"].update(firstToken="-2147483649"),
    lambda p: p["references"].update(firstToken="--13"),
    _as_embedded_with_negative_id,
])
def test_explicit_menu_rejects_other_negative_picture_shapes(tmp_path, change):
    model = _observed_mask_model("separator", 1)
    picture = _built_in_picture("-13")
    change(picture)
    model["actions"][0]["pictureOverride"] = picture
    with pytest.raises((ValueError, TypeError)):
        load_description(_write_description(tmp_path, _control(model)))


@pytest.mark.parametrize("action_class,flags", [
    ("bsl", 10),
    ("separator", 4), ("separator", 8), ("separator", 11),
])
def test_unobserved_action_mask_still_rejected(tmp_path, action_class, flags):
    model = _observed_mask_model(action_class, flags)
    with pytest.raises(ValueError, match="unverified flags"):
        load_description(_write_description(tmp_path, _control(model)))


@pytest.mark.parametrize(("flags", "trailer", "auxiliary"), [
    (2, "1", None),
    (2, "2", None),
    (14, "1", ["0", "112", "12"]),
    (14, "2", ["0", "0", "0"]),
])
def test_static_separator_preserves_verified_text_and_auxiliary(tmp_path, flags, trailer, auxiliary):
    model = _observed_mask_model("separator", flags)
    action = model["actions"][0]
    action["captionRecords"] = [_caption("First")] + ([_caption("Second")] if auxiliary else [])
    action["trailerToken"] = trailer
    if auxiliary:
        action["auxiliaryOtherClass"] = dict(zip(("slot0", "slot1", "slot2"), auxiliary))
    generate(_write_description(tmp_path, _control(model)), tmp_path / "build")
    output = tmp_path / "build/repeat/Form/MainForm/Form.elem.json"
    repeated = json.loads(output.read_text(encoding="utf-8"))
    wire = repeated["data"]["Main/Bar"]["raw"][2][1][7][5]
    expected = [str(flags), ["1", "1", ['"ru"', '"First"']]]
    if auxiliary:
        expected.extend([["1", "1", ['"ru"', '"Second"']], auxiliary])
    assert wire[5:] == [*expected, trailer]


@pytest.mark.parametrize("slot3", ["71", "74"])
def test_static_separator_fourteen_preserves_only_observed_item_slot2(tmp_path, slot3):
    model = _observed_mask_model("separator", 14)
    action = model["actions"][0]
    action["captionRecords"] = [_caption("First"), _caption("Second")]
    action["auxiliaryOtherClass"] = {"slot0": "0", "slot1": "112", "slot2": "12"}
    item = model["collections"][0]["entries"][0]
    item.update(role="1", display="3")
    item["unverifiedSlots"].update(slot2="1", slot3=slot3, slot13="0")
    path = _write_description(tmp_path, _control(model))
    if slot3 == "74":
        with pytest.raises(ValueError, match=r"unverifiedSlots\.slot2"):
            load_description(path)
        return
    generate(path, tmp_path / "build")
    output = tmp_path / "build/repeat/Form/MainForm/Form.elem.json"
    repeated = json.loads(output.read_text(encoding="utf-8"))
    wire = repeated["data"]["Main/Bar"]["raw"][2][1][7][7][6]
    assert wire[2:4] == ["1", "71"]


def test_static_separator_fourteen_rejects_unverified_auxiliary_and_trailer_pair(tmp_path):
    model = _observed_mask_model("separator", 14)
    action = model["actions"][0]
    action["captionRecords"] = [_caption("First"), _caption("Second")]
    action["auxiliaryOtherClass"] = {"slot0": "0", "slot1": "112", "slot2": "12"}
    action["trailerToken"] = "2"
    with pytest.raises(ValueError, match="unverified separator auxiliary and trailer"):
        load_description(_write_description(tmp_path, _control(model)))


@pytest.mark.parametrize("change", [
    lambda m: m["actions"][0].update(captionRecords=[_caption("A"), _caption("B")]),
    lambda m: m["actions"][0].update(pictureOverride=None),
])
def test_separator_five_requires_observed_field_layout(tmp_path, change):
    model = _observed_mask_model("separator", 5)
    change(model)
    with pytest.raises(ValueError):
        load_description(_write_description(tmp_path, _control(model)))


@pytest.mark.parametrize("change", [
    lambda m: m["actions"][0].update(auxiliaryOtherClass=None),
    lambda m: m["actions"][0]["auxiliaryOtherClass"].update(slot0="1"),
    lambda m: m["actions"][0]["auxiliaryOtherClass"].update(slot1="-1"),
    lambda m: m["actions"][0]["auxiliaryOtherClass"].update(extra="0"),
])
def test_separator_fifteen_rejects_other_auxiliary_shapes(tmp_path, change):
    model = _observed_mask_model("separator", 15)
    change(model)
    with pytest.raises(ValueError):
        load_description(_write_description(tmp_path, _control(model)))


def test_explicit_menu_roundtrip(tmp_path):
    path = _write_description(tmp_path, _control(_model()))
    artifact = generate(path, tmp_path / "build")
    assert artifact.is_file()
    source = json.loads((tmp_path / "build/source/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    panel = repeated["data"]["Main/Bar"]["raw"]
    assert panel == source["data"]["Main/Bar"]["raw"]
    assert panel[2][1][8:10] == [_ROOT, "4"]
    section = panel[2][1][7]
    assert section[:5] == ["5", _PANEL, "2", "1", "1"]
    assert section[5][1:4] == [_ACTION, "1", _BSL]
    assert section[5][5] == "14"
    assert section[5][-2:] == [["0", "122", "0"], "1"]
    assert section[7][5] == _ACTION



@pytest.mark.parametrize("mode_uuid,mode_token", [
    ("9d0a2e40-b978-11d4-84b6-008048da06df", "0"),
    ("6cd8b989-3231-4cb6-89ac-e6747fcc70aa", "82"),
])
def test_static_panel_mode_preserves_auto_fill_flag_and_section(tmp_path, mode_uuid, mode_token):
    model = _model()
    model["staticPanelMode"] = {"modeUuid": mode_uuid, "modeToken": mode_token}
    control = dict(_control(model), autoFill=False, actionSource={"sourceId": 4})
    path = _write_description(tmp_path, control)
    generate(path, tmp_path / "build", native_controls={7: "Bar"})
    output = tmp_path / "build/repeat/Form/MainForm/Form.elem.json"
    panel = json.loads(output.read_bytes())["data"]["Main/Bar"]["raw"]
    properties = panel[2][1]
    assert panel[-2][2] == "4294967295"
    assert properties[3] == "0"
    assert properties[7] == parse_explicit_menu(model, "menu").section
    assert properties[8:12] == [_ROOT, "4", mode_uuid, mode_token]


@pytest.mark.parametrize("mode_uuid,mode_token", [
    ("9d0a2e40-b978-11d4-84b6-008048da06df", "1"),
    ("9d0a2e40-b978-11d4-84b6-008048da06df", "82"),
    ("6cd8b989-3231-4cb6-89ac-e6747fcc70aa", "0"),
    ("6cd8b989-3231-4cb6-89ac-e6747fcc70aa", "81"),
    ("6cd8b989-3231-4cb6-89ac-e6747fcc70aa", "83"),
])
def test_static_panel_mode_rejects_unverified_pair(mode_uuid, mode_token):
    model = _model()
    model["staticPanelMode"] = {"modeUuid": mode_uuid, "modeToken": mode_token}
    with pytest.raises(ValueError, match=r"staticPanelMode: unverified"):
        parse_explicit_menu(model, "menu")


def test_legacy_commands_keep_working(tmp_path):
    control = {"kind": "commandPanel", "name": "Bar", "rect": [4, 4, 175, 30],
               "commands": [{"name": "Run", "title": "Run", "handler": "DoWork"}]}
    artifact = generate(_write_description(tmp_path, control), tmp_path / "build")
    assert artifact.is_file()
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    section = repeated["data"]["Main/Bar"]["raw"][2][1][7]
    assert int(section[4]) == 1
    assert int(section[7][4]) == 1


def test_explicit_submenu_and_tail_links(tmp_path):
    artifact = generate(_write_description(tmp_path, _control(_submenu_model())), tmp_path / "build")
    assert artifact.is_file()
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    section = repeated["data"]["Main/Bar"]["raw"][2][1][7]
    assert section[5][4][1:3] == [_PANEL, "5"]
    assert section[7][-1][2] == ["1", _PANEL, "1", "0"]
    assert section[8][1:3] == [_PANEL, "5"]


@pytest.mark.parametrize(("flags", "titles"), [("2", ["Caption"]), ("6", ["Caption", "Status"])])
@pytest.mark.parametrize("trailer", ["1", "2"])
def test_static_submenu_preserves_text_overrides(tmp_path, flags, titles, trailer):
    model = _submenu_model()
    model["actions"][0].update(flagsToken=flags, captionRecords=[_caption(title) for title in titles],
                               trailerToken=trailer)
    artifact = generate(_write_description(tmp_path, _control(model)), tmp_path / "build")
    output = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    panel = json.loads(output.read_text(encoding="utf-8"))["data"]["Main/Bar"]["raw"][2][1]
    expected = [["1", "1", ['"ru"', json.dumps(title)]] for title in titles]
    assert panel[7][5][5:] == [flags, *expected, trailer]
    assert panel[7][5][4][1:3] == panel[7][8][1:3] == [_PANEL, "5"]


@pytest.mark.parametrize("mutation", [
    lambda m: m.update(schemaVersion=1),
    lambda m: m.update(raw=["5", "unbounded"]),
    lambda m: m["actions"][0].update(classUuid="cccccccc-cccc-4ccc-8ccc-cccccccccccc"),
    lambda m: m["actions"][0].update(flagsToken="4"),
    lambda m: m["actions"][0]["payload"].update(handlerToken='"Other"'),
    lambda m: m["collections"][0]["entries"][0].update(actionUuid="cccccccc-cccc-4ccc-8ccc-cccccccccccc"),
    lambda m: m["collections"][0]["entries"][0]["identity"].update(namespace=_ROOT),
    lambda m: m["collections"][0].update(key={"namespace": _PANEL, "number": "99"}),
    lambda m: m["collections"][0]["tail"].update(anchorCountToken="1"),
])
def test_rejects_unverified_shapes_and_links(tmp_path, mutation):
    model = deepcopy(_model())
    mutation(model)
    path = _write_description(tmp_path, _control(model))
    with pytest.raises((ValueError, TypeError)):
        load_description(path)


@pytest.mark.parametrize("change", [
    lambda c: c.update(commands=[]),
    lambda c: c.update(autoFill=True),
])
def test_rejects_conflicting_panel_modes(tmp_path, change):
    control = _control(_model())
    change(control)
    with pytest.raises(ValueError):
        load_description(_write_description(tmp_path, control))


@pytest.mark.parametrize("change", [
    lambda m: m["collections"].pop(),
    lambda m: m["collections"][0]["tail"]["anchors"][0].update(itemNumber="99"),
    lambda m: m["collections"][1].update(key={"namespace": _ROOT, "number": "4"}),
])
def test_rejects_broken_submenu_and_tail_links(tmp_path, change):
    model = _submenu_model()
    change(model)
    with pytest.raises(ValueError):
        load_description(_write_description(tmp_path, _control(model)))


@pytest.mark.parametrize("repeat_payload", [True, False])
def test_nested_item_can_repeat_exact_root_submenu_link(tmp_path, repeat_payload):
    model = _submenu_model()
    root, child = model["collections"]
    container = deepcopy(child)
    container.update(order=2, key={"namespace": _PANEL, "number": "6"})
    model["collections"].append(container)

    root_action = deepcopy(model["actions"][0])
    root_action.update(order=1, uuid="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbc")
    root_action["payload"]["childNumberToken"] = "6"
    model["actions"].append(root_action)
    root_item = deepcopy(root["entries"][0])
    root_item.update(actionUuid=root_action["uuid"], identity={"namespace": _PANEL, "number": "2"})
    root["entries"].append(root_item)

    shared = deepcopy(model["actions"][0])
    shared.update(order=2, uuid="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbd")
    if not repeat_payload:
        shared["payload"]["parentReference"]["markerToken"] = "0"
    model["actions"].append(shared)
    shared_item = deepcopy(root["entries"][0])
    shared_item.update(actionUuid=shared["uuid"], identity={"namespace": _PANEL, "number": "3"})
    container["entries"].append(shared_item)

    path = _write_description(tmp_path, _control(model))
    if not repeat_payload:
        with pytest.raises(ValueError, match="submenu link differs from panel keys"):
            generate(path, tmp_path / "build")
        return

    artifact = generate(path, tmp_path / "build")
    menu = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    section = menu["data"]["Main/Bar"]["raw"][2][1][7]
    assert section[7][4] == section[5][4]
    assert section[11][5] == shared["uuid"]


def _form_close_model() -> dict:
    model = _model()
    standard = "fbe38877-b914-4fd5-8540-07dde06ba2e1"
    model["actions"][0].update(
        classUuid=standard, className="standard", flagsToken="6",
        captionRecords=[_caption("Закрыть")] * 2, bslActionExtension=None,
        payload={"payloadTag": "6", "platformNumberToken": "10",
                 "platformUuid": "00000000-0000-0000-0000-000000000000",
                 "standardActionToken": "142",
                 "parentReference": {"tagToken": "1", "kindToken": "0",
                                     "namespace": "357c6a54-357d-425d-a2bd-22f4f6e86c87",
                                     "numberToken": "2147483647", "markerToken": "0"},
                 "unverifiedSlot5": "0", "unverifiedSlot6": "1"},
    )
    model["collections"][0]["entries"][0].update(
        actionClass=standard, nameToken='"Close"', displayName="Close", caption=_caption("Закрыть"),
    )
    return model


def test_form_close_preserves_number_without_allocating_it_to_a_control(tmp_path):
    model = _form_close_model()
    path = _write_description(tmp_path, _control(model))
    description = json.loads(path.read_text(encoding="utf-8"))
    description["pages"][0]["controls"].extend(
        {"kind": "label", "name": f"Label{index}", "title": f"Label {index}",
         "rect": [4 + index, 34, 30 + index, 49]} for index in range(10)
    )
    path.write_text(json.dumps(description, ensure_ascii=False), encoding="utf-8")
    generate(path, tmp_path / "build")
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))["data"]
    assert {entry["id"] for entry in repeated.values() if isinstance(entry, dict) and "id" in entry} == {
        str(number) for number in range(2, 14) if number != 10
    }
    assert repeated["Main/Bar"]["raw"][2][1][7][5][4] == [
        "6", "10", "00000000-0000-0000-0000-000000000000", "142",
        ["1", "0", "357c6a54-357d-425d-a2bd-22f4f6e86c87", "2147483647", "0"], "0", "1",
    ]


def test_form_close_reference_does_not_apply_to_a_different_standard_action(tmp_path):
    model = _form_close_model()
    model["actions"][0]["payload"]["standardActionToken"] = "139"
    with pytest.raises(ValueError, match=r"parentReference\.kindToken"):
        load_description(_write_description(tmp_path, _control(model)))


def _slot2_model(flags: str) -> dict:
    model = _model()
    model["actions"][0].update(
        flagsToken=flags, captionRecords=[_caption("First"), _caption("Second")] if flags == "6" else [],
        bslActionExtension=None,
    )
    model["collections"][0]["entries"][0]["unverifiedSlots"]["slot2"] = "1"
    return model


@pytest.mark.parametrize("flags", ["0", "6"])
def test_observed_nonzero_slot2_roundtrips(tmp_path, flags):
    model = _slot2_model(flags)
    generate(_write_description(tmp_path, _control(model)), tmp_path / "build")
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    section = repeated["data"]["Main/Bar"]["raw"][2][1][7]
    assert section[5][5] == flags
    assert section[7][6][2] == "1"


@pytest.mark.parametrize("field,value", [("role", "1"), ("display", "2"), ("overrideFlag", "0")])
def test_unverified_nonzero_slot2_item_combinations_are_rejected(tmp_path, field, value):
    model = _slot2_model("0")
    model["collections"][0]["entries"][0][field] = value
    with pytest.raises(ValueError, match=r"unverifiedSlots\.slot2"):
        load_description(_write_description(tmp_path, _control(model)))


def _slot2_mask14_model(position: str) -> dict:
    model = _model()
    model["actions"][0]["bslActionExtension"]["auxiliary"]["slot1"] = "0"
    slots = model["collections"][0]["entries"][0]["unverifiedSlots"]
    slots.update(slot2="1", slot3=position, slot13="0")
    return model


@pytest.mark.parametrize("position", ["4", "5", "6", "7", "10", "11", "13", "14"])
def test_bsl_mask14_nonzero_slot2_roundtrips(tmp_path, position):
    model = _slot2_mask14_model(position)
    generate(_write_description(tmp_path, _control(model)), tmp_path / "build")
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    section = repeated["data"]["Main/Bar"]["raw"][2][1][7]
    assert section[5][5] == "14"
    assert section[5][-2] == ["0", "0", "0"]
    assert section[7][6][2:4] == ["1", position]


@pytest.mark.parametrize("slot,value", [("slot3", "1"), ("slot13", "1")])
def test_bsl_mask14_nonzero_slot2_rejects_unchecked_slots(tmp_path, slot, value):
    model = _slot2_mask14_model("4")
    model["collections"][0]["entries"][0]["unverifiedSlots"][slot] = value
    with pytest.raises(ValueError, match=r"unverifiedSlots\.slot2"):
        load_description(_write_description(tmp_path, _control(model)))


@pytest.mark.parametrize(("position", "override", "display", "icon", "valid"), [
    ("3", "1", "0", "e3127649-f380-4fbf-800b-44d5d232a04e", True),
    ("3", "0", "3", "fc4f29e0-d168-4fe0-8e64-e982fabf2595", True),
    ("1", "1", "3", "20ebc47b-f4d9-439c-acd3-fdc624fbac2a", True),
    ("1", "1", "0", "8ca4ea33-603d-4992-8a41-c7924b5bd40b", True),
    ("1", "0", "0", "e3127649-f380-4fbf-800b-44d5d232a04e", False),
])
def test_bsl_mask7_preserves_observed_slot2_variants(tmp_path, position, override, display, icon, valid):
    model = _model()
    picture = _picture()
    picture.update(modeToken="1", references={"firstToken": "0", "additionalTokens": [icon]})
    model["actions"][0].update(flagsToken="7", pictureOverride=picture, bslActionExtension=None, trailerToken="2")
    item = model["collections"][0]["entries"][0]
    item.update(overrideFlag=override, display=display)
    item["unverifiedSlots"].update(slot2="1", slot3=position, slot13="0")
    path = _write_description(tmp_path, _control(model))
    if not valid:
        with pytest.raises(ValueError, match=r"unverifiedSlots\.slot2"):
            load_description(path)
        return
    generate(path, tmp_path / "build")
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    section = repeated["data"]["Main/Bar"]["raw"][2][1][7]
    assert section[5][5] == "7" and section[5][-2][2] == ["0", icon]
    assert section[7][6][2:4] == ["1", position]
    assert section[7][6][5] == override and section[7][6][10] == display


@pytest.mark.parametrize(("flags", "position"), [("0", "1"), ("3", "3")])
def test_bsl_mask0_and_mask3_preserve_slot2_without_item_override(tmp_path, flags, position):
    model = _model()
    picture = _picture() if flags == "3" else None
    if picture is not None:
        picture.update(modeToken="1", references={
            "firstToken": "0", "additionalTokens": ["c7cdd3c0-3879-436a-b145-5e2615e9b3e1"],
        })
    captions = [_caption("Hint")] if flags == "3" else []
    model["actions"][0].update(flagsToken=flags, captionRecords=captions, pictureOverride=picture,
                               bslActionExtension=None, trailerToken="2")
    item = model["collections"][0]["entries"][0]
    item.update(overrideFlag="0", display="0")
    item["unverifiedSlots"].update(slot2="1", slot3=position, slot13="0")
    generate(_write_description(tmp_path, _control(model)), tmp_path / "build")
    repeated = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    section = repeated["data"]["Main/Bar"]["raw"][2][1][7]
    assert section[5][5] == flags and section[5][-1] == "2"
    assert section[7][6][2:4] == ["1", position] and section[7][6][5] == "0"


def test_unverified_nonzero_slot2_action_mask_is_rejected(tmp_path):
    model = _model()
    model["collections"][0]["entries"][0]["unverifiedSlots"]["slot2"] = "1"
    with pytest.raises(ValueError, match=r"unverifiedSlots\.slot2"):
        load_description(_write_description(tmp_path, _control(model)))


def _bsl_print_mask_model(picture_id: str) -> dict:
    model = _model()
    model["actions"][0].update(flagsToken="5", captionRecords=[_caption("Print")],
                               pictureOverride=_built_in_picture(picture_id), bslActionExtension=None)
    return model


@pytest.mark.parametrize("valid", [True, False])
def test_bsl_mask_four_preserves_status_hint(tmp_path, valid):
    model = _model()
    model["actions"][0].update(flagsToken="4", captionRecords=[_caption("Status hint")],
                               bslActionExtension=None, trailerToken="1" if valid else "2")
    path = _write_description(tmp_path, _control(model))
    if not valid:
        with pytest.raises(ValueError, match=r"trailerToken: unsupported trailer"):
            load_description(path)
        return
    generate(path, tmp_path / "build")
    parsed = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    action = parsed["data"]["Main/Bar"]["raw"][2][1][7][5]
    assert action[5:] == ["4", ["1", "1", ['"ru"', '"Status hint"']], "1"]


def test_observed_bsl_mask_five_roundtrips(tmp_path):
    generate(_write_description(tmp_path, _control(_bsl_print_mask_model("-13"))), tmp_path / "build")
    parsed = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    action = parsed["data"]["Main/Bar"]["raw"][2][1][7][5]
    assert action[5:] == [
        "5", ["1", "1", ['"ru"', '"Print"']], ["4", "1", ["-13"], '""', "-1", "-1", "1", "0", '""'], "1",
    ]


def test_bsl_mask_five_rejects_an_unverified_picture(tmp_path):
    with pytest.raises(ValueError, match="unverified BSL picture"):
        load_description(_write_description(tmp_path, _control(_bsl_print_mask_model("-10"))))


@pytest.mark.parametrize("valid", [True, False])
def test_slot12_requires_the_observed_static_entry(tmp_path, valid):
    model = _model()
    model["actions"][0].update(flagsToken="15", pictureOverride=_built_in_picture("-13"))
    entry = model["collections"][0]["entries"][0]
    entry["display"] = "3" if valid else "0"
    entry["unverifiedSlots"].update(slot12="1", slot13="0")
    path = _write_description(tmp_path, _control(model))
    if not valid:
        with pytest.raises(ValueError, match=r"unverifiedSlots\.slot12"):
            load_description(path)
        return
    generate(path, tmp_path / "build")
    parsed = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    entry_record = parsed["data"]["Main/Bar"]["raw"][2][1][7][7][6]
    assert entry_record[9:14] == ["0", "3", "1", "1", "0"]


@pytest.mark.parametrize(("flags", "trailer", "slot3", "override", "display", "valid"), [
    (0, "1", "1", "1", "0", True),
    (1, "1", "2", "0", "2", True),
    (6, "1", "1", "1", "0", True),
    (7, "1", "9", "1", "2", True),
    (7, "2", "2", "0", "0", True),
    (7, "2", "4", "0", "0", True),
    (7, "2", "4", "1", "0", True),
    (7, "2", "4", "1", "3", True),
    (7, "2", "4", "1", "2", False),
    (7, "2", "4", "0", "1", False),
    (7, "2", "3", "0", "0", False),
    (7, "2", "5", "1", "3", True),
    (7, "2", "6", "1", "3", True),
    (7, "2", "9", "1", "3", False),
])
def test_additional_static_slot12_variants(tmp_path, flags, trailer, slot3, override, display, valid):
    model = _observed_mask_model("bsl", flags)
    action = model["actions"][0]
    action.update(captionRecords=[_caption("First"), _caption("Second")] if flags & 4 else [],
                  trailerToken=trailer)
    entry = model["collections"][0]["entries"][0]
    entry.update(overrideFlag=override, display=display)
    entry["unverifiedSlots"].update(slot3=slot3, slot12="1", slot13="0")
    path = _write_description(tmp_path, _control(model))
    if not valid:
        with pytest.raises(ValueError, match=r"unverifiedSlots\.slot12"):
            load_description(path)
        return
    generate(path, tmp_path / "build")
    output = tmp_path / "build/repeat/Form/MainForm/Form.elem.json"
    repeated = json.loads(output.read_text(encoding="utf-8"))
    section = repeated["data"]["Main/Bar"]["raw"][2][1][7]
    assert section[5][5] == str(flags) and section[5][-1] == trailer
    assert section[7][6][12] == "1"


@pytest.mark.parametrize(("slot", "flags", "trailer", "position", "display", "slot13", "valid"), [
    ("slot2", "7", "1", "1", "3", "0", True),
    ("slot2", "7", "1", "3", "3", "0", False),
    ("slot2", "7", "2", "2", "0", "1", True),
    ("slot2", "7", "2", "2", "0", "0", False),
    ("slot11", "6", "1", "1", "1", "1", True),
    ("slot11", "6", "1", "1", "1", "0", False),
    ("slot11", "6", "2", "2", "0", "0", True),
    ("slot11", "6", "2", "1", "0", "0", True),
    ("slot11", "6", "2", "3", "0", "0", False),
    ("slot11", "6", "2", "2", "0", "1", False),
    ("slot12", "6", "1", "2", "0", "0", True),
    ("slot12", "6", "1", "3", "0", "0", False),
])
def test_bp_static_bsl_item_slots(tmp_path, slot, flags, trailer, position, display, slot13, valid):
    model = _observed_mask_model("bsl", int(flags))
    model["actions"][0].update(captionRecords=[_caption("First"), _caption("Second")], trailerToken=trailer)
    item = model["collections"][0]["entries"][0]
    item["display"] = display
    item["unverifiedSlots"].update(slot3=position, slot13=slot13)
    token = "0" if slot == "slot11" else "1"
    item["unverifiedSlots"][slot] = token
    path = _write_description(tmp_path, _control(model))
    if not valid:
        with pytest.raises(ValueError, match=rf"unverifiedSlots\.{slot}"):
            load_description(path)
        return
    artifact = generate(path, tmp_path / "build")
    repeat = artifact.parent / "repeat/Form/MainForm"
    elements = json.loads((repeat / "Form.elem.json").read_bytes())
    section = elements["data"]["Main/Bar"]["raw"][2][1][7]
    assert section == parse_explicit_menu(model, "Bar.explicitMenu").section
    assert section[5][3] == _BSL and section[5][5] == flags and section[5][-1] == trailer
    assert section[7][5] == _ACTION and section[7][6][int(slot.removeprefix("slot"))] == token
    assert (repeat / "Form.obj.bsl").read_text(encoding="utf-8-sig") == (
        tmp_path / "module.bsl").read_text(encoding="utf-8")


@pytest.mark.parametrize("position", ["73", "74"])
def test_bp_static_submenu_slot8_with_native_root_link(tmp_path, position):
    model = _submenu_model()
    model["actions"][0]["payload"].update(childNamespace=_ROOT, childNumberToken="55")
    model["collections"][1]["key"].update(namespace=_ROOT, number="55")
    item = model["collections"][0]["entries"][0]
    item["overrideFlag"] = "0"
    item["unverifiedSlots"].update(slot3=position, slot8="99", slot13="0")
    path = _write_description(tmp_path, _control(model))
    if position == "74":
        with pytest.raises(ValueError, match=r"unverifiedSlots\.slot8"):
            load_description(path)
        return
    artifact = generate(path, tmp_path / "build")
    elements = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    section = elements["data"]["Main/Bar"]["raw"][2][1][7]
    assert section == parse_explicit_menu(model, "Bar.explicitMenu").section
    assert section[5][4][1:3] == section[8][1:3] == [_ROOT, "55"]
    assert section[7][6][8] == "99"


@pytest.mark.parametrize("code", ["84", "86"])
def test_bp_static_standard_slot2_checks_action_and_override(tmp_path, code):
    model = _form_close_model()
    action = model["actions"][0]
    action.update(flagsToken="0", captionRecords=[])
    action["payload"].update(platformNumberToken="4294967295", standardActionToken=code)
    action["payload"]["parentReference"]["kindToken"] = "99"
    item = model["collections"][0]["entries"][0]
    item["unverifiedSlots"].update(slot2="1", slot13="0")
    path = _write_description(tmp_path, _control(model))
    if code == "86":
        with pytest.raises(ValueError, match=r"unverifiedSlots\.slot2"):
            load_description(path)
        return
    artifact = generate(path, tmp_path / "build")
    elements = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    section = elements["data"]["Main/Bar"]["raw"][2][1][7]
    assert section[5][4][3] == code and section[7][6][2] == "1"


@pytest.mark.parametrize("marker", ["0", "5"])
def test_bp_static_separator_slot12_checks_style(tmp_path, marker):
    model = _observed_mask_model("separator", 0)
    action = model["actions"][0]
    action.update(trailerToken="2")
    action["payload"].update(styleUuid="9d0a2e40-b978-11d4-84b6-008048da06df", markerToken=marker)
    item = model["collections"][0]["entries"][0]
    item.update(overrideFlag="0", role="2")
    item["unverifiedSlots"].update(slot12="1", slot13="0")
    path = _write_description(tmp_path, _control(model))
    if marker == "5":
        with pytest.raises(ValueError, match=r"unverifiedSlots\.slot12"):
            load_description(path)
        return
    artifact = generate(path, tmp_path / "build")
    elements = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    section = elements["data"]["Main/Bar"]["raw"][2][1][7]
    assert section[5][3] == _SEPARATOR and section[7][6][12] == "1"


@pytest.mark.parametrize(("code", "kind", "number", "valid"), [
    ("140", "field", "3", True), ("141", "field", "3", True), ("142", "field", "3", True),
    ("142", "commandPanel", "3", True), ("140", "commandPanel", "3", False),
    ("142", "label", "3", False),
    ("140", "label", "9", True), ("141", "label", "9", True), ("142", "label", "9", True),
    ("140", "commandPanel", "9", False),
])
def test_kind_zero_static_menu_uses_a_compatible_control(tmp_path, code, kind, number, valid):
    model = _form_close_model()
    model["actions"][0]["payload"].update(platformNumberToken=number, standardActionToken=code)
    path = _write_description(tmp_path, _control(model))
    description = json.loads(path.read_text(encoding="utf-8"))
    target = {"kind": kind, "name": "Target", "rect": [4, 36, 175, 55]}
    if kind == "field":
        target["editorType"] = "string"
    elif kind == "commandPanel":
        target["commands"] = []
    elif kind == "label":
        target["title"] = "Comment"
    controls = description["pages"][0]["controls"]
    controls.extend({"kind": "label", "name": f"Label{index}", "title": "", "rect": [4, 60, 175, 75]}
                    for index in range(int(number) - 3))
    controls.append(target)
    path.write_text(json.dumps(description, ensure_ascii=False), encoding="utf-8")
    if not valid:
        with pytest.raises(ValueError, match=f"invalid standard-action target {number}"):
            generate(path, tmp_path / "build")
        return
    generate(path, tmp_path / "build")
    parsed = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    data = parsed["data"]
    payload = data["Main/Bar"]["raw"][2][1][7][5][4]
    assert payload[1] == data["Main/Target"]["id"] == number
    assert payload[3:5] == [code, ["1", "0", "357c6a54-357d-425d-a2bd-22f4f6e86c87", "2147483647", "0"]]


def _zero_trailer_model(kind: str) -> dict:
    if kind == "separator":
        model = _observed_mask_model("separator", 0)
        model["actions"][0]["payload"].update(
            styleUuid="9d0a2e40-b978-11d4-84b6-008048da06df", markerToken="0",
        )
        model["collections"][0]["entries"][0].update(role="2", overrideFlag="0")
    else:
        model = _form_close_model()
        action = model["actions"][0]
        action.update(flagsToken="0", captionRecords=[])
        action["payload"].update(platformNumberToken="3", standardActionToken=kind)
    model["actions"][0]["trailerToken"] = "0"
    return model


@pytest.mark.parametrize(("kind", "target_kind"), [
    ("141", "checkBox"), ("140", "checkBox"), ("separator", "checkBox"), ("142", "checkBox"), ("141", "field"),
])
def test_bp_static_zero_trailer_roundtrip(tmp_path, kind, target_kind):
    model = _zero_trailer_model(kind)
    path = _write_description(tmp_path, _control(model))
    description = json.loads(path.read_text(encoding="utf-8"))
    target = {"kind": target_kind, "name": "Target", "rect": [4, 36, 175, 55]}
    if target_kind == "checkBox":
        target["title"] = "Target"
    else:
        target["editorType"] = "string"
    description["pages"][0]["controls"].append(target)
    path.write_text(json.dumps(description, ensure_ascii=False), encoding="utf-8")
    if target_kind != "checkBox":
        with pytest.raises(ValueError, match="invalid standard-action target 3"):
            generate(path, tmp_path / "build")
        return
    artifact = generate(path, tmp_path / "build")
    elements = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    panel = elements["Main/Bar"]["raw"]
    action = panel[2][1][7][5]
    assert action[5:] == ["0", "0"]
    assert panel[2][1][8:10] == [_ROOT, "4"]
    assert panel[-2][2] == "0"
    if kind == "separator":
        assert action[4] == ["1", "9d0a2e40-b978-11d4-84b6-008048da06df", "0"]
    else:
        assert action[4][1] == elements["Main/Target"]["id"] == "3"
        assert action[4][3] == kind


@pytest.mark.parametrize("variant", ["other-code", "captioned", "other-separator", "auto-standard", "bsl"])
def test_zero_trailer_rejects_unverified_actions(variant):
    model = _zero_trailer_model("separator" if variant == "other-separator" else "141")
    if variant == "bsl":
        model = _model()
    action = model["actions"][0]
    action["trailerToken"] = "0"
    if variant == "other-code":
        action["payload"]["standardActionToken"] = "94"
        action["payload"]["parentReference"]["kindToken"] = "99"
    elif variant == "captioned":
        action.update(flagsToken="6", captionRecords=[_caption("First"), _caption("Second")])
    elif variant == "other-separator":
        action["payload"]["markerToken"] = "1"
    elif variant == "auto-standard":
        model.update(schemaVersion=1, standardTargetLinks=[], autoPanel={})
        action.update(trailerPresent=True)
    with pytest.raises(ValueError, match=r"trailerToken: unsupported trailer"):
        parse_explicit_menu(model, "Bar.explicitMenu", auto_fill=variant == "auto-standard")


def test_zero_trailer_requires_a_control():
    model = _zero_trailer_model("141")
    model["formTargetActions"] = [_ACTION]
    with pytest.raises(ValueError, match=r"formTargetActions\[0\]: unverified form-level standard action"):
        parse_explicit_menu(model, "Bar.explicitMenu")


@pytest.mark.parametrize(("code", "number"), [
    ("140", "4"), ("141", "8"),
    ("140", "15"), ("141", "15"), ("142", "15"),
    ("140", "31"), ("141", "31"), ("142", "31"),
    ("140", "2"), ("140", "5"),
    ("141", "2"),
    ("142", "2"), ("142", "3"), ("142", "4"), ("142", "7"), ("142", "8"), ("142", "9"), ("142", "11"), ("142", "12"), ("142", "13"), ("142", "14"), ("142", "16"),
    ("140", "17"), ("140", "25"), ("140", "27"),
    ("141", "5"), ("141", "17"), ("141", "25"), ("141", "27"),
    ("142", "5"), ("142", "17"), ("142", "18"), ("142", "25"), ("142", "27"),
    ("95", "1"),
    ("140", "0"), ("140", "4294967295"), ("141", "0"), ("141", "4294967295"),
    ("142", "0"), ("142", "4294967295"),
])
def test_explicit_form_target_roundtrips_with_expected_control_ids(tmp_path, code, number):
    model = _form_close_model()
    model["actions"][0]["payload"].update(platformNumberToken=number, standardActionToken=code)
    model["formTargetActions"] = [_ACTION]
    path = _write_description(tmp_path, _control(model))
    description = json.loads(path.read_text(encoding="utf-8"))
    description["pages"][0]["controls"].extend(
        {"kind": "label", "name": f"Label{index}", "title": f"Label {index}",
         "rect": [4 + index, 34, 30 + index, 49]} for index in range(30)
    )
    path.write_text(json.dumps(description, ensure_ascii=False), encoding="utf-8")
    generate(path, tmp_path / "build")
    parsed = json.loads((tmp_path / "build/repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8"))
    data = parsed["data"]
    last_id = 33 if number not in {"0", "1", "4294967295"} else 32
    assert {entry["id"] for entry in data.values() if isinstance(entry, dict) and "id" in entry} == {
        str(index) for index in range(2, last_id + 1) if str(index) != number
    }
    assert data["Main/Bar"]["raw"][2][1][7][5][4] == [
        "6", number, "00000000-0000-0000-0000-000000000000", code,
        ["1", "0", "357c6a54-357d-425d-a2bd-22f4f6e86c87", "2147483647", "0"], "0", "1",
    ]


@pytest.mark.parametrize(("code", "number", "targets"), [
    ("140", "23", [_ACTION]),
    ("141", "18", [_ACTION]),
    ("142", "6", [_ACTION]),
    ("142", "19", [_ACTION]),
    ("141", "8", [_ACTION, _ACTION]),
    ("141", "8", [_PANEL]),
])
def test_explicit_form_write_targets_reject_unverified_or_duplicate_links(tmp_path, code, number, targets):
    model = _form_close_model()
    model["actions"][0]["payload"].update(platformNumberToken=number, standardActionToken=code)
    model["formTargetActions"] = targets
    with pytest.raises(ValueError, match=r"formTargetActions\["):
        load_description(_write_description(tmp_path, _control(model)))


@pytest.mark.parametrize(("code", "number", "declared", "error"), [
    ("141", "0", False, r"formTargetActions: missing form-level standard action"),
    ("140", "4294967295", False, r"formTargetActions: missing form-level standard action"),
    ("95", "0", True, r"parentReference\.kindToken"),
    ("95", "1", False, r"formTargetActions: missing form-level standard action"),
])
def test_static_form_sentinels_require_a_verified_declared_action(tmp_path, code, number, declared, error):
    model = _form_close_model()
    model["actions"][0]["payload"].update(platformNumberToken=number, standardActionToken=code)
    if declared:
        model["formTargetActions"] = [_ACTION]
    with pytest.raises(ValueError, match=error):
        load_description(_write_description(tmp_path, _control(model)))
