"""Validate the observed, explicit menu format for ordinary command panels.

This input is intentionally narrower than a native Form.bin section. It accepts
named fields for four observed action classes and renders their verified wire
layout. Unknown record shapes fail before the EPF is built.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass
from uuid import UUID

from .native_locales import serialized_text

_CLASSES = {
    "e1692cc2-605b-4535-84dd-28440238746c": ("bsl", {0, 1, 2, 3, 6, 7, 8, 9, 11, 14, 15}),
    "abde0c9a-18a6-4e0c-bbaa-af26b911b3e6": ("separator", {0, 1, 3, 5, 6, 7, 15}),
    "fbe38877-b914-4fd5-8540-07dde06ba2e1": ("standard", {0, 6}),
    "c93a51ed-b2d1-47f1-948d-38373f8710af": ("submenu", {0}),
}
_ROOT = "b78f2e80-ec68-11d4-9dcf-0050bae2bc79"


_FORM_COMMAND_CONTEXT = ("1", "0", "357c6a54-357d-425d-a2bd-22f4f6e86c87", "2147483647", "0")
FORM_CLOSE_NUMBER = "10"
_ZERO_UUID = "00000000-0000-0000-0000-000000000000"


def is_form_close_payload(payload: list) -> bool:
    """Identify the observed form-level Close command, including its context."""
    return (len(payload) == 7
            and payload[:4] == ["6", FORM_CLOSE_NUMBER, _ZERO_UUID, "142"]
            and payload[4] == list(_FORM_COMMAND_CONTEXT)
            and payload[5:] == ["0", "1"])


@dataclass(frozen=True)
class ExplicitMenu:
    section: list
    root_key: tuple[str, str]
    has_form_close: bool = False


def _record(value, keys: set[str], path: str) -> dict:
    if not isinstance(value, dict):
        raise TypeError(f"{path}: expected an object")
    if value.keys() != keys:
        raise ValueError(f"{path}: expected keys {', '.join(sorted(keys))}")
    return value


def _list(value, path: str, *, maximum: int = 10000) -> list:
    if not isinstance(value, list) or len(value) > maximum:
        raise ValueError(f"{path}: expected an array of at most {maximum} entries")
    return value


def _text(value, path: str) -> str:
    if not isinstance(value, str) or len(value) > 16_000_000:
        raise ValueError(f"{path}: expected a bounded string token")
    return value


def _number(value, path: str, *, maximum: int = 4294967295) -> str:
    token = _text(value, path)
    if (len(token) > 10 or not token.isascii() or not token.isdecimal() or int(token) > maximum
            or str(int(token)) != token):
        raise ValueError(f"{path}: expected an unsigned decimal token")
    return token


def _signed(value, path: str) -> str:
    token = _text(value, path)
    digits = token.removeprefix("-")
    if (not digits or len(digits) > 10 or not digits.isascii()
            or not digits.isdecimal() or str(int(token)) != token):
        raise ValueError(f"{path}: expected a signed decimal token")
    if not -(2**31) <= int(token) < 2**31:
        raise ValueError(f"{path}: expected a signed 32-bit token")
    return token


def _uuid(value, path: str) -> str:
    token = _text(value, path)
    try:
        parsed = UUID(token)
    except ValueError as exc:
        raise ValueError(f"{path}: expected a UUID") from exc
    if str(parsed) != token.lower():
        raise ValueError(f"{path}: expected a canonical UUID")
    return token


def _literal(value, expected: str, path: str) -> str:
    if value != expected:
        raise ValueError(f"{path}: expected {expected!r}")
    return expected


def _quoted(value, path: str) -> str:
    token = _text(value, path)
    try:
        serialized_text(token)
    except ValueError as exc:
        raise ValueError(f"{path}: expected a quoted 1C string") from exc
    return token


def _caption(value, path: str) -> list:
    row = _record(value, {"versionToken", "languageCountToken", "languages"}, path)
    version = _literal(row["versionToken"], "1", path + ".versionToken")
    languages = _list(row["languages"], path + ".languages", maximum=32)
    count = _number(row["languageCountToken"], path + ".languageCountToken", maximum=32)
    if int(count) != len(languages):
        raise ValueError(f"{path}: language count differs")
    result: list = [version, count]
    seen: set[str] = set()
    for index, language_value in enumerate(languages):
        pair_path = f"{path}.languages[{index}]"
        pair = _record(language_value, {"languageToken", "textToken"}, pair_path)
        language = _quoted(pair["languageToken"], pair_path + ".languageToken")
        if language.casefold() in seen:
            raise ValueError(f"{pair_path}: duplicate language")
        seen.add(language.casefold())
        result.append([language, _quoted(pair["textToken"], pair_path + ".textToken")])
    return result


def _reference(value, path: str) -> list:
    row = _record(value, {"tagToken", "kindToken", "namespace", "numberToken", "markerToken"}, path)
    return [_literal(row["tagToken"], "1", path + ".tagToken"),
            _literal(row["kindToken"], "99", path + ".kindToken"),
            _uuid(row["namespace"], path + ".namespace"),
            _number(row["numberToken"], path + ".numberToken"),
            _number(row["markerToken"], path + ".markerToken")]


def _picture(value, path: str) -> list:
    common = {"kind", "tagToken", "modeToken", "references", "pathToken",
              "widthToken", "heightToken", "stateToken", "unverifiedSlot8"}
    if not isinstance(value, dict):
        raise TypeError(f"{path}: expected an object")
    kind = value.get("kind")
    keys = common | ({"unverifiedSlot7"} if kind == "reference" else {"imageDataToken", "unverifiedSlot9"})
    row = _record(value, keys, path)
    refs = _record(row["references"], {"firstToken", "additionalTokens"}, path + ".references")
    first_token = _text(refs["firstToken"], path + ".references.firstToken")
    if first_token.startswith("-"):
        # Confirmed native built-in picture layout: mode 1 and one signed ID.
        _signed(first_token, path + ".references.firstToken")
        if (kind != "reference" or row["modeToken"] != "1" or refs["additionalTokens"] != []
                or row["pathToken"] != '""' or row["widthToken"] != "-1"
                or row["heightToken"] != "-1" or row["stateToken"] != "1"
                or row["unverifiedSlot7"] != "0" or row["unverifiedSlot8"] != '""'):
            raise ValueError(f"{path}: unsupported built-in picture layout")
        reference_tokens = [first_token]
    else:
        reference_tokens = [_number(first_token, path + ".references.firstToken")]
        reference_tokens.extend(_uuid(token, path + ".references.additionalTokens")
                                for token in _list(refs["additionalTokens"], path + ".references.additionalTokens", maximum=16))
    result = [_literal(row["tagToken"], "4", path + ".tagToken"),
              _number(row["modeToken"], path + ".modeToken"), reference_tokens,
              _quoted(row["pathToken"], path + ".pathToken"),
              _signed(row["widthToken"], path + ".widthToken"),
              _signed(row["heightToken"], path + ".heightToken"),
              _number(row["stateToken"], path + ".stateToken")]
    if kind == "reference":
        return [*result, _number(row["unverifiedSlot7"], path + ".unverifiedSlot7"),
                _quoted(row["unverifiedSlot8"], path + ".unverifiedSlot8")]
    if kind != "embedded":
        raise ValueError(f"{path}.kind: unsupported picture kind")
    image = _text(row["imageDataToken"], path + ".imageDataToken")
    if not image.startswith("#base64:") or len(image) > 16_000_000:
        raise ValueError(f"{path}.imageDataToken: expected bounded base64 data")
    try:
        base64.b64decode(image.removeprefix("#base64:"), validate=True)
    except ValueError as exc:
        raise ValueError(f"{path}.imageDataToken: invalid base64 data") from exc
    return [*result, [[image]], _number(row["unverifiedSlot8"], path + ".unverifiedSlot8"),
            _quoted(row["unverifiedSlot9"], path + ".unverifiedSlot9")]


def _payload(value, action_class: str, path: str) -> list:
    if action_class == "bsl":
        row = _record(value, {"payloadTag", "handlerToken", "presentation"}, path)
        presentation = _record(row["presentation"],
                               {"tagToken", "handlerToken", "captionRecords", "picture", "unverifiedTail"},
                               path + ".presentation")
        handler = _quoted(row["handlerToken"], path + ".handlerToken")
        if presentation["handlerToken"] != handler:
            raise ValueError(f"{path}: BSL handler tokens differ")
        captions = _list(presentation["captionRecords"], path + ".presentation.captionRecords", maximum=3)
        if len(captions) != 3:
            raise ValueError(f"{path}: expected three presentation captions")
        tail = _record(presentation["unverifiedTail"], {"slot0", "slot1", "slot2"},
                       path + ".presentation.unverifiedTail")
        return [_literal(row["payloadTag"], "3", path + ".payloadTag"), handler,
                [_literal(presentation["tagToken"], "1", path + ".presentation.tagToken"), handler,
                 *[_caption(c, path + ".presentation.captionRecords") for c in captions],
                 _picture(presentation["picture"], path + ".presentation.picture"),
                 [_number(tail[key], path + ".presentation.unverifiedTail." + key)
                  for key in ("slot0", "slot1", "slot2")]]]
    if action_class == "separator":
        row = _record(value, {"payloadTag", "styleUuid", "markerToken"}, path)
        return [_literal(row["payloadTag"], "1", path + ".payloadTag"),
                _uuid(row["styleUuid"], path + ".styleUuid"),
                _number(row["markerToken"], path + ".markerToken")]
    if action_class == "standard":
        row = _record(value, {"payloadTag", "platformNumberToken", "platformUuid",
                              "standardActionToken", "parentReference", "unverifiedSlot5", "unverifiedSlot6"}, path)
        parent_path = path + ".parentReference"
        parent = _record(row["parentReference"],
                         {"tagToken", "kindToken", "namespace", "numberToken", "markerToken"}, parent_path)
        wire = [_literal(row["payloadTag"], "6", path + ".payloadTag"),
                _number(row["platformNumberToken"], path + ".platformNumberToken"),
                _uuid(row["platformUuid"], path + ".platformUuid"),
                _number(row["standardActionToken"], path + ".standardActionToken"),
                [parent[key] for key in ("tagToken", "kindToken", "namespace", "numberToken", "markerToken")],
                _number(row["unverifiedSlot5"], path + ".unverifiedSlot5"),
                _number(row["unverifiedSlot6"], path + ".unverifiedSlot6")]
        if not is_form_close_payload(wire):
            wire[4] = _reference(parent, parent_path)
        return wire
    row = _record(value, {"payloadTag", "childNamespace", "childNumberToken",
                          "parentReference", "unverifiedSlot4", "unverifiedSlot5"}, path)
    return [_literal(row["payloadTag"], "4", path + ".payloadTag"),
            _uuid(row["childNamespace"], path + ".childNamespace"),
            _number(row["childNumberToken"], path + ".childNumberToken"),
            _reference(row["parentReference"], path + ".parentReference"),
            _number(row["unverifiedSlot4"], path + ".unverifiedSlot4"),
            _number(row["unverifiedSlot5"], path + ".unverifiedSlot5")]


def _action(value, order: int, path: str) -> list:
    row = _record(value, {"order", "recordTag", "uuid", "availabilityToken", "classUuid",
                          "className", "payload", "flagsToken", "captionRecords", "pictureOverride",
                          "bslActionExtension", "auxiliaryOtherClass", "trailerToken"}, path)
    if type(row["order"]) is not int or row["order"] != order:
        raise ValueError(f"{path}.order: expected {order}")
    class_uuid = _uuid(row["classUuid"], path + ".classUuid")
    if class_uuid not in _CLASSES:
        raise ValueError(f"{path}.classUuid: unsupported action class")
    class_name, allowed_flags = _CLASSES[class_uuid]
    if row["className"] != class_name:
        raise ValueError(f"{path}.className: action class differs")
    flags_token = _number(row["flagsToken"], path + ".flagsToken", maximum=15)
    flags = int(flags_token)
    if flags not in allowed_flags:
        raise ValueError(f"{path}.flagsToken: unverified flags for {class_name}")
    # Native separator flag 5 carries one caption and one picture. Its field
    # count differs from the otherwise observed bit-2/bit-4 caption pattern.
    caption_count = 1 if class_name == "separator" and flags == 5 else 2 if flags & 4 else 1 if flags & 2 else 0
    captions = _list(row["captionRecords"], path + ".captionRecords", maximum=2)
    if len(captions) != caption_count:
        raise ValueError(f"{path}.captionRecords: count differs from flags")
    if bool(row["pictureOverride"] is not None) != bool(flags & 1):
        raise ValueError(f"{path}.pictureOverride: differs from flags")
    auxiliary_other = row["auxiliaryOtherClass"]
    if bool(auxiliary_other is not None) != (class_name == "separator" and flags == 15):
        raise ValueError(f"{path}.auxiliaryOtherClass: unsupported for this class and flags")
    extension = row["bslActionExtension"]
    if bool(extension is not None) != (class_name == "bsl" and bool(flags & 8)):
        raise ValueError(f"{path}.bslActionExtension: differs from verified BSL flags")
    result = [_literal(row["recordTag"], "7", path + ".recordTag"),
              _uuid(row["uuid"], path + ".uuid"),
              _literal(row["availabilityToken"], "1", path + ".availabilityToken"),
              class_uuid, _payload(row["payload"], class_name, path + ".payload"), flags_token]
    result.extend(_caption(c, path + ".captionRecords") for c in captions)
    if flags & 1:
        result.append(_picture(row["pictureOverride"], path + ".pictureOverride"))
    if extension is not None:
        ext = _record(extension, {"auxiliary"}, path + ".bslActionExtension")
        aux = _record(ext["auxiliary"], {"slot0", "slot1", "slot2"}, path + ".bslActionExtension.auxiliary")
        result.append([_literal(aux["slot0"], "0", path + ".bslActionExtension.auxiliary.slot0"),
                       _number(aux["slot1"], path + ".bslActionExtension.auxiliary.slot1"),
                       _number(aux["slot2"], path + ".bslActionExtension.auxiliary.slot2")])
    if auxiliary_other is not None:
        aux_other = _record(auxiliary_other, {"slot0", "slot1", "slot2"}, path + ".auxiliaryOtherClass")
        result.append([_literal(aux_other["slot0"], "0", path + ".auxiliaryOtherClass.slot0"),
                       _number(aux_other["slot1"], path + ".auxiliaryOtherClass.slot1"),
                       _number(aux_other["slot2"], path + ".auxiliaryOtherClass.slot2")])
    trailer = _text(row["trailerToken"], path + ".trailerToken")
    if trailer not in ("1", "2"):
        raise ValueError(f"{path}.trailerToken: unsupported trailer")
    result.append(trailer)
    return result


def _item(value, path: str) -> list:
    row = _record(value, {"actionUuid", "actionClass", "itemTag", "nameToken", "displayName",
                          "caption", "overrideFlag", "identity", "role", "display", "unverifiedSlots"}, path)
    name = _quoted(row["nameToken"], path + ".nameToken")
    if row["displayName"] != serialized_text(name):
        raise ValueError(f"{path}.displayName: differs from name token")
    identity = _record(row["identity"], {"namespace", "number"}, path + ".identity")
    slots = _record(row["unverifiedSlots"],
                    {"slot2", "slot3", "slot8", "slot11", "slot12", "slot13", "slot14", "slot15"},
                    path + ".unverifiedSlots")
    return [_literal(row["itemTag"], "8", path + ".itemTag"), name,
            _literal(slots["slot2"], "0", path + ".unverifiedSlots.slot2"),
            _number(slots["slot3"], path + ".unverifiedSlots.slot3"),
            _caption(row["caption"], path + ".caption"),
            _number(row["overrideFlag"], path + ".overrideFlag", maximum=1),
            _uuid(identity["namespace"], path + ".identity.namespace"),
            _number(identity["number"], path + ".identity.number"),
            _literal(slots["slot8"], "1e2", path + ".unverifiedSlots.slot8"),
            _number(row["role"], path + ".role", maximum=2),
            _number(row["display"], path + ".display"),
            _literal(slots["slot11"], "1", path + ".unverifiedSlots.slot11"),
            _literal(slots["slot12"], "0", path + ".unverifiedSlots.slot12"),
            _number(slots["slot13"], path + ".unverifiedSlots.slot13", maximum=1),
            _literal(slots["slot14"], "0", path + ".unverifiedSlots.slot14"),
            _literal(slots["slot15"], "0", path + ".unverifiedSlots.slot15")]


def _collection(value, order: int, path: str) -> list:
    row = _record(value, {"order", "key", "collectionTag", "headerMarker", "entries", "tail"}, path)
    if type(row["order"]) is not int or row["order"] != order:
        raise ValueError(f"{path}.order: expected {order}")
    key = _record(row["key"], {"namespace", "number"}, path + ".key")
    entries = _list(row["entries"], path + ".entries", maximum=10000)
    result: list = [_literal(row["collectionTag"], "5", path + ".collectionTag"),
              _uuid(key["namespace"], path + ".key.namespace"),
              _number(key["number"], path + ".key.number"),
              _number(row["headerMarker"], path + ".headerMarker"), str(len(entries))]
    for index, entry in enumerate(entries):
        entry_path = f"{path}.entries[{index}]"
        item = _item(entry, entry_path)
        result.extend((_uuid(entry["actionUuid"], entry_path + ".actionUuid"), item))
    tail = _record(row["tail"], {"leadingToken", "modeToken", "anchorCountToken", "anchors"}, path + ".tail")
    anchors = _list(tail["anchors"], path + ".tail.anchors", maximum=10000)
    anchor_count = _number(tail["anchorCountToken"], path + ".tail.anchorCountToken")
    if int(anchor_count) != len(anchors):
        raise ValueError(f"{path}.tail: anchor count differs")
    anchor_record = [anchor_count]
    for index, anchor in enumerate(anchors):
        anchor_path = f"{path}.tail.anchors[{index}]"
        link = _record(anchor, {"namespace", "itemNumber", "marker"}, anchor_path)
        anchor_record.extend((_uuid(link["namespace"], anchor_path + ".namespace"),
                              _number(link["itemNumber"], anchor_path + ".itemNumber"),
                              _number(link["marker"], anchor_path + ".marker")))
    result.append([_signed(tail["leadingToken"], path + ".tail.leadingToken"),
                   _number(tail["modeToken"], path + ".tail.modeToken"), anchor_record])
    return result


def parse_explicit_menu(value, path: str) -> ExplicitMenu:
    """Render a bounded, structured declaration and verify its local links."""
    row = _record(value, {"schemaVersion", "rootKey", "sectionHeader", "actions", "collections"}, path)
    if type(row["schemaVersion"]) is not int or row["schemaVersion"] != 0:
        raise ValueError(f"{path}.schemaVersion: expected 0")
    root = _list(row["rootKey"], path + ".rootKey", maximum=2)
    if len(root) != 2:
        raise ValueError(f"{path}.rootKey: expected namespace and number")
    root_key = (_uuid(root[0], path + ".rootKey[0]"), _number(root[1], path + ".rootKey[1]"))
    header = _record(row["sectionHeader"],
                     {"tagToken", "actionNamespace", "nextActionNumberToken", "modeToken"},
                     path + ".sectionHeader")
    action_namespace = _uuid(header["actionNamespace"], path + ".sectionHeader.actionNamespace")
    actions = _list(row["actions"], path + ".actions", maximum=10000)
    collections = _list(row["collections"], path + ".collections", maximum=10000)
    if not actions or not collections:
        raise ValueError(f"{path}: actions and collections must be nonempty")
    rendered_actions = [_action(action, index, f"{path}.actions[{index}]")
                        for index, action in enumerate(actions)]
    rendered_collections = [_collection(collection, index, f"{path}.collections[{index}]")
                            for index, collection in enumerate(collections)]
    action_ids = [action[1].casefold() for action in rendered_actions]
    if len(set(action_ids)) != len(action_ids):
        raise ValueError(f"{path}.actions: duplicate UUID")
    definitions = {action[1].casefold(): action[3].casefold() for action in rendered_actions}
    keys = [(collection[1].casefold(), collection[2]) for collection in rendered_collections]
    if len(set(keys)) != len(keys) or (root_key[0].casefold(), root_key[1]) not in keys:
        raise ValueError(f"{path}.collections: duplicate key or missing root")
    if root_key != (_ROOT, "4"):
        raise ValueError(f"{path}.rootKey: only the observed ordinary-panel root is supported")
    used_actions: list[str] = []
    item_ids: set[tuple[str, str]] = set()
    for collection_index, collection in enumerate(rendered_collections):
        key = collection[1].casefold(), collection[2]
        local_items: dict[tuple[str, str], list] = {}
        for offset in range(int(collection[4])):
            action_uuid = collection[5 + 2 * offset].casefold()
            item = collection[6 + 2 * offset]
            item_key = item[6].casefold(), item[7]
            if item_key[0] != action_namespace.casefold():
                raise ValueError(f"{path}: item identity is outside the panel action namespace")
            declared_class = collections[collection_index]["entries"][offset]["actionClass"]
            if action_uuid not in definitions or not isinstance(declared_class, str) or definitions[action_uuid] != declared_class.casefold():
                raise ValueError(f"{path}: item references unknown action")
            if item_key in item_ids:
                raise ValueError(f"{path}: duplicate item identity")
            item_ids.add(item_key)
            local_items[item_key] = item
            used_actions.append(action_uuid)
            action = rendered_actions[action_ids.index(action_uuid)]
            if action[3].casefold() == "c93a51ed-b2d1-47f1-948d-38373f8710af":
                child = action[4][1].casefold(), action[4][2]
                parent = action[4][3][2].casefold(), action[4][3][3]
                if child not in keys or parent != key or item[9] != "1":
                    raise ValueError(f"{path}: submenu link differs from panel keys")
        for index in range(int(collection[-1][2][0])):
            anchor = collection[-1][2][1 + 3 * index].casefold(), collection[-1][2][2 + 3 * index]
            if anchor not in local_items or local_items[anchor][9] != "1":
                raise ValueError(f"{path}: tail anchor does not refer to a role-1 item in its collection")
    if len(used_actions) != len(action_ids) or set(used_actions) != set(action_ids):
        raise ValueError(f"{path}: actions and menu items must have one-to-one UUID links")
    section = [_literal(header["tagToken"], "5", path + ".sectionHeader.tagToken"),
               action_namespace,
               _number(header["nextActionNumberToken"], path + ".sectionHeader.nextActionNumberToken"),
               _literal(header["modeToken"], "1", path + ".sectionHeader.modeToken"),
               str(len(rendered_actions)), *rendered_actions,
               str(len(rendered_collections)), *rendered_collections]
    return ExplicitMenu(section, root_key, has_form_close=any(
        action[3].casefold() == "fbe38877-b914-4fd5-8540-07dde06ba2e1"
        and is_form_close_payload(action[4]) for action in rendered_actions
    ))
