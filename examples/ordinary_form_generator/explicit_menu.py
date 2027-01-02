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

_STANDARD_ACTION = "fbe38877-b914-4fd5-8540-07dde06ba2e1"
_BSL_ACTION = "e1692cc2-605b-4535-84dd-28440238746c"
_SEPARATOR_ACTION = "abde0c9a-18a6-4e0c-bbaa-af26b911b3e6"
_SUBMENU_ACTION = "c93a51ed-b2d1-47f1-948d-38373f8710af"
_CLASSES = {
    _BSL_ACTION: ("bsl", {0, 1, 2, 3, 6, 7, 8, 9, 11, 14, 15}),
    _SEPARATOR_ACTION: ("separator", {0, 1, 3, 5, 6, 7, 15}),
    _STANDARD_ACTION: ("standard", {0, 6}),
    _SUBMENU_ACTION: ("submenu", {0}),
}
_ROOT = "b78f2e80-ec68-11d4-9dcf-0050bae2bc79"
_ACTIONS_MENU_KEY = (_ROOT, "55")
_PLATFORM_SUBMENU_NAMESPACE = "875faa24-ba4b-4731-9f11-7a7cea99ef16"
_PLATFORM_SUBMENU_KEYS = {
    (_PLATFORM_SUBMENU_NAMESPACE, "15"),
    (_PLATFORM_SUBMENU_NAMESPACE, "16"),
    ("cbcbb11d-a355-470e-990c-87f7bbfb2146", "3"),
}
_PLATFORM_SUBMENU_WITHOUT_COLLECTION = _PLATFORM_SUBMENU_KEYS - {(_PLATFORM_SUBMENU_NAMESPACE, "15")}
_AUTO_MODES = {
    ("9d0a2e40-b978-11d4-84b6-008048da06df", "0"),
    ("328c234b-87b7-4e20-9d41-45ffb6719ed9", "1"),
}

_STATIC_PANEL_MODE = ("9d0a2e40-b978-11d4-84b6-008048da06df", "0")
_STATIC_PANEL_MODES = {
    _STATIC_PANEL_MODE,
    ("6cd8b989-3231-4cb6-89ac-e6747fcc70aa", "82"),  # BP document selection form (#1044).
    ("6dfaadbf-0a98-4cf4-ae45-b00d0323ef66", "1"),  # BP exchange node form (#1061).
}
_PLAIN_SEPARATOR_PAYLOAD = ["1", "9d0a2e40-b978-11d4-84b6-008048da06df", "0"]

_FORM_COMMAND_CONTEXT = ("1", "0", "357c6a54-357d-425d-a2bd-22f4f6e86c87", "2147483647", "0")
FORM_CLOSE_NUMBER = "10"
_FORM_WRITE_NUMBERS = {
    "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14", "15", "16", "17", "20", "21", "25", "27", "31",
}
_FORM_TARGET_NUMBERS = {
    "140": _FORM_WRITE_NUMBERS,
    "141": _FORM_WRITE_NUMBERS,
    "142": {"2", "3", "4", "5", "7", "8", "9", "11", "12", "13", "14", "15", "16", "17", "18", "25", "27", "31"},
}
_FORM_SENTINEL_TARGETS = {
    ("140", "0"), ("140", "4294967295"),
    ("141", "0"), ("141", "4294967295"),
    ("142", "0"), ("142", "4294967295"),
}
_ZERO_UUID = "00000000-0000-0000-0000-000000000000"
_AUTO_FILL_ENTRY_SLOTS = {"812", "848", "849"}
# These Fill links use a standard root anchor instead of the earlier placement record.
_AUTO_ANCHORED_FILL_VARIANTS = {
    ("2", "4", "2"), ("6", "166", "2"), ("6", "847", "2"), ("6", "887", "0"),
    ("0", "796", "0"), ("6", "604", "0"), ("6", "605", "0"),
}
_AUTO_ANCHORED_FILL_SLOTS = {slot for _, slot, _ in _AUTO_ANCHORED_FILL_VARIANTS if slot != "4"}
_AUTO_LONG_ITEM_SLOTS = (
    {str(n) for n in range(11)} | {"12", "16"} | _AUTO_FILL_ENTRY_SLOTS | _AUTO_ANCHORED_FILL_SLOTS
)
_AUTO_STANDARD_COMMAND_UUID = "6b7291bf-bcd2-41af-bac7-414d47cc6e6a"
_AUTO_STANDARD_SUBMENU = "875faa24-ba4b-4731-9f11-7a7cea99ef16"
_AUTO_SUBMENU_STANDARD_COMMANDS = {
    "44": ("0", _AUTO_STANDARD_COMMAND_UUID, _AUTO_STANDARD_SUBMENU, "6"),
    **dict.fromkeys(("71", "72"),
                    ("4294967295", _AUTO_STANDARD_COMMAND_UUID, _AUTO_STANDARD_SUBMENU, "16")),
    "53": ("4294967295", _AUTO_STANDARD_COMMAND_UUID, _ROOT, "55"),
    **dict.fromkeys(("80", "82", "83", "84", "85", "86", "90", "91", "93", "94", "97", "99"),
                    ("4294967295", _ZERO_UUID, _ROOT, "55")),
}
_SHORT_STATIC_STANDARD_UUIDS = {
    "20": "55c7732c-0c33-4394-adca-9d15082552b6",
    "53": _AUTO_STANDARD_COMMAND_UUID,
    **dict.fromkeys(("80", "82", "83", "84", "90", "91", "93", "94", "97", "99", "300"), _ZERO_UUID),
}
# The nonzero token was observed on BSL entries with these action and item fields.
_SLOT2_VARIANTS = {(_BSL_ACTION, "0", "1", "0", "0"), (_BSL_ACTION, "6", "1", "0", "0")}


def _has_form_command_context(payload: list) -> bool:
    return (len(payload) == 7 and payload[0] == "6" and payload[2] == _ZERO_UUID
            and payload[4] == list(_FORM_COMMAND_CONTEXT) and payload[5:] == ["0", "1"])


def is_form_close_payload(payload: list) -> bool:
    """Identify the observed form-level Close command, including its context."""
    return _has_form_command_context(payload) and (payload[3], payload[1]) == ("142", FORM_CLOSE_NUMBER)


def is_form_choice_payload(payload: list) -> bool:
    """Identify the observed form-level Choose command with number 1."""
    return _has_form_command_context(payload) and (payload[3], payload[1]) == ("95", "1")


def _requires_static_form_target(payload: list) -> bool:
    return is_form_choice_payload(payload) or _is_form_sentinel_payload(payload)


def _is_form_sentinel_payload(payload: list) -> bool:
    return _has_form_command_context(payload) and (payload[3], payload[1]) in _FORM_SENTINEL_TARGETS


_STATIC_TARGET_KINDS = {
    "140": {"field"},
    "141": {"field"},
    "142": {"field", "commandPanel"},
}


def has_zero_trailer(action: list) -> bool:
    """A short action ends with its flags, not a trailer."""
    return action[0] == "7" and action[-1] == "0"


def static_control_target_kinds(payload: list, *, zero_trailer: bool = False) -> set[str]:
    """Return control kinds for the observed static kind-0 target references."""
    if (_has_form_command_context(payload)
            and 2 <= int(payload[1]) < 4294967295 and not is_form_close_payload(payload)):
        kinds = _STATIC_TARGET_KINDS.get(payload[3], set())
        if kinds and zero_trailer:
            return {"checkBox"}
        # The BP payroll form has all three commands pointing to the label at 9 (#1060).
        if kinds and payload[1] == "9":
            return kinds | {"label"}
        return kinds
    return set()


@dataclass(frozen=True)
class ExplicitMenu:
    section: list
    root_key: tuple[str, str]
    has_form_close: bool = False
    auto_mode: tuple[str, str] | None = None
    target_links: tuple[tuple[str, str], ...] = ()
    static_mode: tuple[str, str] | None = None
    form_target_actions: frozenset[str] = frozenset()
    form_target_numbers: frozenset[str] = frozenset()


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


def _reference(value, path: str, *, auto_standard: bool = False) -> list:
    row = _record(value, {"tagToken", "kindToken", "namespace", "numberToken", "markerToken"}, path)
    if auto_standard:
        observed = (_FORM_COMMAND_CONTEXT, ("1", "99", _ROOT, "4", "0"))
        rendered = (row["tagToken"], row["kindToken"], row["namespace"],
                    row["numberToken"], row["markerToken"])
        if rendered not in observed:
            raise ValueError(f"{path}: unverified standard-action parent reference")
        return list(rendered)
    return [_literal(row["tagToken"], "1", path + ".tagToken"),
            _literal(row["kindToken"], "99", path + ".kindToken"),
            _uuid(row["namespace"], path + ".namespace"),
            _number(row["numberToken"], path + ".numberToken"),
            _number(row["markerToken"], path + ".markerToken")]


def _is_auto_submenu_standard_payload(payload: list) -> bool:
    observed = _AUTO_SUBMENU_STANDARD_COMMANDS.get(payload[3])
    if observed is None:
        return False
    target, platform, namespace, number = observed
    return (payload[1:3] == [target, platform]
            and payload[4] == ["1", "99", namespace, number, "1"]
            and payload[5:] == ["0", "1"])


def _picture(value, path: str, *, allow_calendar_state_zero: bool = False) -> list:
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
        supported_state = row["stateToken"] == "1" or (
            allow_calendar_state_zero and first_token == "-5" and row["stateToken"] == "0"
        )
        if (kind != "reference" or row["modeToken"] != "1" or refs["additionalTokens"] != []
                or row["pathToken"] != '""' or row["widthToken"] != "-1"
                or row["heightToken"] != "-1" or not supported_state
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


def _payload(value, action_class: str, path: str, *, auto: bool = False) -> list:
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
        static_target = not auto and (_requires_static_form_target(wire) or static_control_target_kinds(wire))
        if not (is_form_close_payload(wire) or static_target
                or (auto and _is_auto_submenu_standard_payload(wire))):
            wire[4] = _reference(parent, parent_path, auto_standard=auto)
        return wire
    row = _record(value, {"payloadTag", "childNamespace", "childNumberToken",
                          "parentReference", "unverifiedSlot4", "unverifiedSlot5"}, path)
    return [_literal(row["payloadTag"], "4", path + ".payloadTag"),
            _uuid(row["childNamespace"], path + ".childNamespace"),
            _number(row["childNumberToken"], path + ".childNumberToken"),
            _reference(row["parentReference"], path + ".parentReference"),
            _number(row["unverifiedSlot4"], path + ".unverifiedSlot4"),
            _number(row["unverifiedSlot5"], path + ".unverifiedSlot5")]


def _action(value, order: int, path: str, *, auto: bool = False) -> list:
    keys = {"order", "recordTag", "uuid", "availabilityToken", "classUuid",
            "className", "payload", "flagsToken", "captionRecords", "pictureOverride",
            "bslActionExtension", "auxiliaryOtherClass", "trailerToken"}
    if auto or (isinstance(value, dict) and "trailerPresent" in value):
        keys.add("trailerPresent")
    row = _record(value, keys, path)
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
    bsl_single_caption = class_name == "bsl" and flags == 4
    bsl_print_picture = not auto and class_name == "bsl" and flags == 5
    static_submenu_text = not auto and class_name == "submenu" and flags in (2, 6)
    static_separator_text = not auto and class_name == "separator" and flags in (2, 14)
    auto_submenu_text = auto and class_name == "submenu" and flags == 2
    auto_separator_text = auto and class_name == "separator" and flags == 2
    if flags not in allowed_flags and not (
        bsl_single_caption or bsl_print_picture or static_submenu_text or static_separator_text
        or auto_submenu_text or auto_separator_text
    ):
        raise ValueError(f"{path}.flagsToken: unverified flags for {class_name}")
    # The verified BSL flag 4 and flag 5 variants carry one text record.
    caption_count = 1 if flags == 5 or bsl_single_caption else 2 if flags & 4 else 1 if flags & 2 else 0
    captions = _list(row["captionRecords"], path + ".captionRecords", maximum=2)
    if len(captions) != caption_count:
        raise ValueError(f"{path}.captionRecords: count differs from flags")
    if bool(row["pictureOverride"] is not None) != bool(flags & 1):
        raise ValueError(f"{path}.pictureOverride: differs from flags")
    auxiliary_other = row["auxiliaryOtherClass"]
    separator_has_auxiliary = class_name == "separator" and (flags == 15 or (not auto and flags == 14))
    if (auxiliary_other is not None) != separator_has_auxiliary:
        raise ValueError(f"{path}.auxiliaryOtherClass: unsupported for this class and flags")
    extension = row["bslActionExtension"]
    if bool(extension is not None) != (class_name == "bsl" and bool(flags & 8)):
        raise ValueError(f"{path}.bslActionExtension: differs from verified BSL flags")
    present = row.get("trailerPresent", True)
    if type(present) is not bool:
        raise ValueError(f"{path}.trailerPresent: expected a boolean")
    record_tag = _literal(row["recordTag"], "7" if present else "6", path + ".recordTag")
    action_uuid = _uuid(row["uuid"], path + ".uuid")
    availability = _literal(row["availabilityToken"], "1", path + ".availabilityToken")
    payload = _payload(row["payload"], class_name, path + ".payload", auto=auto)
    result = [record_tag, action_uuid, availability, class_uuid, payload, flags_token]
    if auto_submenu_text and (payload != ["4", _ROOT, "55", ["1", "99", _ROOT, "4", "1"], "0", "0"]
                              or row["trailerToken"] != "2"):
        raise ValueError(f"{path}.flagsToken: unverified captioned auto submenu")
    caption_records = [_caption(c, path + ".captionRecords") for c in captions]
    if auto and bsl_single_caption:
        caption = caption_records[0]
        if caption[1] != "1" or caption[2][0] != '"ru"' or caption[2][1] == '""':
            raise ValueError(f"{path}.captionRecords: expected one nonempty Russian text")
    result.extend(caption_records)
    if flags & 1:
        picture = _picture(
            row["pictureOverride"], path + ".pictureOverride",
            allow_calendar_state_zero=not auto and class_name == "bsl" and flags == 15,
        )
        if bsl_print_picture and picture != [
            "4", "1", ["-13"], '""', "-1", "-1", "1", "0", '""',
        ]:
            raise ValueError(f"{path}.pictureOverride: unverified BSL picture for flags 5")
        result.append(picture)
    if extension is not None:
        ext = _record(extension, {"auxiliary"}, path + ".bslActionExtension")
        aux = _record(ext["auxiliary"], {"slot0", "slot1", "slot2"}, path + ".bslActionExtension.auxiliary")
        result.append([_literal(aux["slot0"], "0", path + ".bslActionExtension.auxiliary.slot0"),
                       _number(aux["slot1"], path + ".bslActionExtension.auxiliary.slot1"),
                       _number(aux["slot2"], path + ".bslActionExtension.auxiliary.slot2")])
    if auxiliary_other is not None:
        aux_other = _record(auxiliary_other, {"slot0", "slot1", "slot2"}, path + ".auxiliaryOtherClass")
        auxiliary_record = [_literal(aux_other["slot0"], "0", path + ".auxiliaryOtherClass.slot0"),
                            _number(aux_other["slot1"], path + ".auxiliaryOtherClass.slot1"),
                            _number(aux_other["slot2"], path + ".auxiliaryOtherClass.slot2")]
        if flags == 14 and (auxiliary_record, row["trailerToken"]) not in (
            (["0", "112", "12"], "1"), (["0", "0", "0"], "2")
        ):
            raise ValueError(f"{path}.auxiliaryOtherClass: unverified separator auxiliary and trailer")
        result.append(auxiliary_record)
    if not present:
        short_classes = ("standard", "separator") if auto else ("standard", "separator", "submenu")
        if class_name not in short_classes or flags != 0 or row["trailerToken"] is not None:
            raise ValueError(f"{path}.trailerPresent: unverified trailer omission")
    else:
        trailer = _text(row["trailerToken"], path + ".trailerToken")
        allow_zero = auto and class_name in ("submenu", "separator")
        if not auto and flags == 0:
            allow_zero = (
                (class_name == "standard" and bool(static_control_target_kinds(payload)))
                or (class_name == "separator" and payload == _PLAIN_SEPARATOR_PAYLOAD)
            )
        allowed_trailers: tuple[str, ...] = ("0", "1", "2") if allow_zero else ("1", "2")
        if bsl_single_caption:
            allowed_trailers = ("2",) if auto else ("1",)
        if trailer not in allowed_trailers:
            raise ValueError(f"{path}.trailerToken: unsupported trailer")
        result.append(trailer)
    return result


def _item(value, path: str, *, auto: bool = False) -> list:
    keys = {"actionUuid", "actionClass", "itemTag", "nameToken", "displayName",
            "caption", "overrideFlag", "identity", "role", "display", "unverifiedSlots"}
    if auto or (isinstance(value, dict) and "recordShape" in value):
        keys.add("recordShape")
    row = _record(value, keys, path)
    shape = row.get("recordShape", "long-8")
    short = shape == "short-7"
    if (shape, row["itemTag"]) not in (("short-7", "7"), ("long-8", "8")):
        raise ValueError(f"{path}.recordShape: unsupported item shape")
    name = _quoted(row["nameToken"], path + ".nameToken")
    if row["displayName"] != serialized_text(name):
        raise ValueError(f"{path}.displayName: differs from name token")
    identity = _record(row["identity"], {"namespace", "number"}, path + ".identity")
    slot_keys = {"slot2", "slot3", "slot8", "slot11", "slot12"}
    slots = _record(row["unverifiedSlots"], slot_keys if short else slot_keys | {"slot13", "slot14", "slot15"},
                    path + ".unverifiedSlots")
    slot2 = _number(slots["slot2"], path + ".unverifiedSlots.slot2", maximum=1)
    slot3 = _number(slots["slot3"], path + ".unverifiedSlots.slot3")
    slot8 = _text(slots["slot8"], path + ".unverifiedSlots.slot8")
    if auto and (slot2 not in ({"0"} if short else {"0", "1"})
                 or slot3 not in ({"1"} if short else _AUTO_LONG_ITEM_SLOTS)
                 or slot8 not in ({"1e2", "100"} if short else {"1e2", "99"})
                 or row["display"] not in ("0", "1", "2", "3")):
        raise ValueError(f"{path}: unverified auto-menu item token")
    slot11_path = path + ".unverifiedSlots.slot11"
    slot11 = _number(slots["slot11"], slot11_path, maximum=1)
    slot12_path = path + ".unverifiedSlots.slot12"
    slot12 = (_literal(slots["slot12"], "0", slot12_path) if auto
              else _number(slots["slot12"], slot12_path, maximum=1))
    result = [_literal(row["itemTag"], "7" if short else "8", path + ".itemTag"), name,
            slot2, slot3,
            _caption(row["caption"], path + ".caption"),
            _number(row["overrideFlag"], path + ".overrideFlag", maximum=1),
            _uuid(identity["namespace"], path + ".identity.namespace"),
            _number(identity["number"], path + ".identity.number"),
            slot8,
            _number(row["role"], path + ".role", maximum=2),
            _number(row["display"], path + ".display"),
            slot11,
            slot12]
    if not short:
        result.extend((_number(slots["slot13"], path + ".unverifiedSlots.slot13", maximum=1),
                       _literal(slots["slot14"], "0", path + ".unverifiedSlots.slot14"),
                       _literal(slots["slot15"], "0", path + ".unverifiedSlots.slot15")))
    return result


def _auto_placement_tail(value, path: str) -> list:
    tail = _record(value, {"kind", "leadingToken", "linkCountToken", "placements"}, path)
    placements = _list(tail["placements"], path + ".placements", maximum=10000)
    count = _number(tail["linkCountToken"], path + ".linkCountToken")
    if int(count) != len(placements):
        raise ValueError(f"{path}: placement count differs")
    if count not in ("1", "2", "3") or tail["leadingToken"] not in ("0", "2"):
        raise ValueError(f"{path}: unverified auto-placement tokens")
    flat: list[str] = []
    nested: list[str] = [count]
    for index, placement_value in enumerate(placements):
        link_path = f"{path}.placements[{index}]"
        link = _record(placement_value, {"namespace", "itemNumber", "marker"}, link_path)
        namespace = _uuid(link["namespace"], link_path + ".namespace")
        number = _number(link["itemNumber"], link_path + ".itemNumber")
        marker = _number(link["marker"], link_path + ".marker")
        if marker not in ("0", "1"):
            raise ValueError(f"{link_path}.marker: unverified auto-placement token")
        flat.extend((namespace, number))
        nested.extend((namespace, number, marker))
    return [tail["leadingToken"], count, *flat, nested]


def _linked_tail(value, path: str) -> list:
    tail = _record(value, {"kind", "leadingToken", "linkCountToken", "links",
                           "anchorCountToken", "anchors"}, path)
    leading = _number(tail["leadingToken"], path + ".leadingToken")
    if leading not in ("0", "2"):
        raise ValueError(f"{path}.leadingToken: unverified linked-placement token")
    link_count = _number(tail["linkCountToken"], path + ".linkCountToken", maximum=10000)
    anchor_count = _number(tail["anchorCountToken"], path + ".anchorCountToken", maximum=10000)
    links = _list(tail["links"], path + ".links")
    anchors = _list(tail["anchors"], path + ".anchors")
    if int(link_count) != len(links):
        raise ValueError(f"{path}: link count differs")
    if int(anchor_count) != len(anchors):
        raise ValueError(f"{path}: anchor count differs")
    if not 0 < len(links) < len(anchors):
        raise ValueError(f"{path}: expected fewer flat links than nested anchors")

    flat: list[str] = []
    for index, link_value in enumerate(links):
        link_path = f"{path}.links[{index}]"
        link = _record(link_value, {"namespace", "itemNumber"}, link_path)
        flat.extend((_uuid(link["namespace"], link_path + ".namespace"),
                     _number(link["itemNumber"], link_path + ".itemNumber")))
    nested = [anchor_count]
    anchor_ids = set()
    for index, anchor_value in enumerate(anchors):
        anchor_path = f"{path}.anchors[{index}]"
        anchor = _record(anchor_value, {"namespace", "itemNumber", "marker"}, anchor_path)
        namespace = _uuid(anchor["namespace"], anchor_path + ".namespace")
        number = _number(anchor["itemNumber"], anchor_path + ".itemNumber")
        marker = _number(anchor["marker"], anchor_path + ".marker", maximum=1)
        anchor_id = namespace.casefold(), number
        if anchor_id in anchor_ids:
            raise ValueError(f"{anchor_path}: duplicate tail anchor")
        anchor_ids.add(anchor_id)
        if index < len(links) and flat[2 * index:2 * index + 2] != [namespace, number]:
            raise ValueError(f"{path}: flat links must match the prefix of nested anchors")
        nested.extend((namespace, number, marker))
    return [leading, link_count, *flat, nested]


def linked_tail_to_model(raw: list) -> dict:
    """Read the observed unequal-count Form.bin tail into explicitMenu.tail."""
    path = "linked-placement tail"
    if not isinstance(raw, list) or len(raw) < 3 or not isinstance(raw[-1], list) or not raw[-1]:
        raise ValueError(f"{path}: expected a leading token, flat links and a nested anchor record")
    leading, link_count = raw[:2]
    nested = raw[-1]
    count = _number(link_count, path + ".linkCountToken", maximum=10000)
    anchor_count = _number(nested[0], path + ".anchorCountToken", maximum=10000)
    if len(raw) != 3 + 2 * int(count):
        raise ValueError(f"{path}: link count differs")
    if len(nested) != 1 + 3 * int(anchor_count):
        raise ValueError(f"{path}: anchor count differs")
    tail = {
        "kind": "linked-placement", "leadingToken": leading, "linkCountToken": count,
        "links": [{"namespace": raw[i], "itemNumber": raw[i + 1]} for i in range(2, len(raw) - 1, 2)],
        "anchorCountToken": anchor_count,
        "anchors": [{"namespace": nested[i], "itemNumber": nested[i + 1], "marker": nested[i + 2]}
                    for i in range(1, len(nested), 3)],
    }
    _linked_tail(tail, path)
    return tail


def _collection(value, order: int, path: str, *, auto: bool = False) -> list:
    row = _record(value, {"order", "key", "collectionTag", "headerMarker", "entries", "tail"}, path)
    if type(row["order"]) is not int or row["order"] != order:
        raise ValueError(f"{path}.order: expected {order}")
    key = _record(row["key"], {"namespace", "number"}, path + ".key")
    entries = _list(row["entries"], path + ".entries", maximum=10000)
    result: list = [_literal(row["collectionTag"], "5", path + ".collectionTag"),
              _uuid(key["namespace"], path + ".key.namespace"),
              _number(key["number"], path + ".key.number"),
              _number(row["headerMarker"], path + ".headerMarker"), str(len(entries))]
    if auto and row["headerMarker"] not in ("0", "1"):
        raise ValueError(f"{path}.headerMarker: unverified auto-menu token")
    for index, entry in enumerate(entries):
        entry_path = f"{path}.entries[{index}]"
        item = _item(entry, entry_path, auto=auto)
        result.extend((_uuid(entry["actionUuid"], entry_path + ".actionUuid"), item))
    tail_value = row["tail"]
    if isinstance(tail_value, dict) and tail_value.get("kind") == "linked-placement":
        result.append(_linked_tail(tail_value, path + ".tail"))
        return result
    if auto and isinstance(tail_value, dict) and tail_value.get("kind") == "auto-placement":
        result.append(_auto_placement_tail(tail_value, path + ".tail"))
        return result
    tail = _record(row["tail"], {"leadingToken", "modeToken", "anchorCountToken", "anchors"}
                   | ({"kind"} if auto else set()), path + ".tail")
    if auto:
        _literal(tail["kind"], "standard", path + ".tail.kind")
        two_root_anchors = (result[1:3] == [_ROOT, "4"] and tail["leadingToken"] == "0"
                            and tail["anchorCountToken"] == "2")
        if (tail["leadingToken"] not in ("-1", "0", "1", "2", "3", "4", "5", "6")
                or tail["modeToken"] != "0"
                or (tail["anchorCountToken"] not in ("0", "1") and not two_root_anchors)):
            raise ValueError(f"{path}.tail: unverified standard auto-menu tail tokens")
    anchors = _list(tail["anchors"], path + ".tail.anchors", maximum=10000)
    anchor_count = _number(tail["anchorCountToken"], path + ".tail.anchorCountToken")
    if int(anchor_count) != len(anchors):
        raise ValueError(f"{path}.tail: anchor count differs")
    anchor_record = [anchor_count]
    for index, anchor in enumerate(anchors):
        anchor_path = f"{path}.tail.anchors[{index}]"
        link = _record(anchor, {"namespace", "itemNumber", "marker"}, anchor_path)
        if auto:
            _literal(link["marker"], "0", anchor_path + ".marker")
        anchor_record.extend((_uuid(link["namespace"], anchor_path + ".namespace"),
                              _number(link["itemNumber"], anchor_path + ".itemNumber"),
                              _number(link["marker"], anchor_path + ".marker")))
    result.append([_signed(tail["leadingToken"], path + ".tail.leadingToken"),
                   _number(tail["modeToken"], path + ".tail.modeToken"), anchor_record])
    return result


def _supports_nonzero_slot2(action: list, item: list) -> bool:
    action_class, flags = action[3].casefold(), action[5]
    variant = action_class, flags, item[5], item[9], item[10]
    if variant in _SLOT2_VARIANTS:
        return True
    if item[8] != "1e2" or item[11:13] != ["1", "0"]:
        return False
    if item[13] == "1":
        return (variant == (_BSL_ACTION, "7", "1", "0", "0")
                and action[-1] == "2" and item[3] == "2")
    if variant == (_SEPARATOR_ACTION, "14", "1", "1", "3"):
        return action[-2:] == [["0", "112", "12"], "1"] and item[3] in {"70", "71", "72", "73", "75"}
    if action_class == _STANDARD_ACTION:
        return _supports_standard_slot2(action, item)
    if action_class != _BSL_ACTION or item[9] != "0":
        return False
    trailer, position, override, display = action[-1], item[3], item[5], item[10]
    if flags == "9":
        return (trailer == "2" and override == "1" and action[-2] == ["0", "0", "0"]
                and (position, display) in {("1", "3"), ("2", "2")})
    if flags == "15":
        return (trailer == "1" and (override, display) == ("1", "3") and position in {"2", "3"}
                and action[-2] in (["0", "68", "8"], ["0", "76", "8"]))
    return (
        variant == (_BSL_ACTION, "14", "1", "0", "0")
        and action[-2:] == [["0", "0", "0"], "1"]
        and item[3] in {"4", "5", "6", "7", "10", "11", "13", "14"}
    ) or (flags, trailer, position, override, display) in {
        ("7", "2", "3", "1", "0"), ("7", "2", "3", "0", "3"), ("7", "2", "1", "1", "3"),
        ("7", "2", "1", "1", "0"), ("0", "2", "1", "0", "0"), ("3", "2", "3", "0", "0"),
        ("1", "2", "1", "1", "0"), ("4", "1", "1", "1", "0"), ("6", "1", "1", "1", "1"),
        ("7", "1", "1", "1", "3"),
    }


def _supports_standard_slot2(action: list, item: list) -> bool:
    if action[-1] != "1" or (item[3], item[9]) != ("1", "0"):
        return False
    payload = action[4]
    if payload[2] != _ZERO_UUID or payload[5:] != ["0", "1"]:
        return False
    flags, code, override, display = action[5], payload[3], item[5], item[10]
    if payload[1] == "4294967295" and payload[4] == [
        "1", "99", _FORM_COMMAND_CONTEXT[2], _FORM_COMMAND_CONTEXT[3], "0",
    ]:
        return flags == "0" and display == "0" and (code, override) in {
            ("84", "1"), ("85", "1"), ("86", "0"), ("88", "0"), ("89", "0"),
        }
    if payload[1] == "0" and payload[4] == ["1", "99", _ROOT, "4", "1"]:
        return (flags, override, display) == ("6", "1", "1") and code in {"140", "141"}
    return (flags, code, override, display) == ("0", "141", "1", "1") and bool(
        static_control_target_kinds(payload)
    )


def _supports_alternate_slot8(action: list, item: list, collection: list) -> bool:
    if action[3].casefold() != _SUBMENU_ACTION or action[5:] != ["0", "1"] or item[5] != "0":
        return False
    key = collection[1].casefold(), collection[2]
    if key == (_ROOT, "4"):
        return (action[4] == ["4", _ROOT, "55", ["1", "99", _ROOT, "4", "1"], "0", "0"]
                and item[2:4] == ["0", "73"]
                and item[8:] == ["99", "1", "0", "1", "0", "0", "0", "0"])
    tail = collection[-1]
    return (key == _ACTIONS_MENU_KEY
            and action[4] == ["4", _PLATFORM_SUBMENU_NAMESPACE, "16", ["1", "99", _ROOT, "55", "1"], "0", "0"]
            and item[2:4] == ["0", "0"] and item[8:] == ["99", "1", "0", "1", "0", "0", "0", "0"]
            and any(tail[index:index + 2] == item[6:8] for index in range(2, len(tail) - 1, 2)))


def _supports_anchored_auto_fill(action: list, item: list, collection: list,
                                 collection_keys: set[tuple[str, str]]) -> bool:
    if (action[3].casefold() != _SEPARATOR_ACTION or action[-1] != "2"
            or (action[5], item[3], item[10]) not in _AUTO_ANCHORED_FILL_VARIANTS
            or (item[2], item[5]) != ("0", "1")
            or item[8:10] != ["1e2", "1"] or item[11:] != ["1", "0", "0", "0", "0"]):
        return False
    child = action[4][1].casefold(), action[4][2]
    tail = collection[-1]
    if child not in collection_keys or child == (_ROOT, "4") or tail[:2] != ["0", "0"]:
        return False
    anchor = tail[2]
    return (len(anchor) == 4 and anchor[0] == "1" and anchor[1].casefold() == item[6].casefold()
            and anchor[2:] == [item[7], "0"])


def _supports_zero_auto_slot11(action: list, item: list) -> bool:
    return (action[3].casefold() == _SEPARATOR_ACTION and action[4] == ["1", _STATIC_PANEL_MODE[0], "0"]
            and action[5] == "6" and action[-1] == "2" and item[2:4] == ["0", "2"] and item[5] == "0"
            and item[8:] == ["1e2", "2", "0", "0", "0", "0", "0", "0"])


def _supports_zero_slot11(action: list, item: list) -> bool:
    if (action[3].casefold() != _BSL_ACTION or item[2] != "0" or item[5] != "1"
            or item[8:10] != ["1e2", "0"] or item[12] != "0"):
        return False
    flags = action[5]
    if flags == "15" and action[-2] != ["0", "79", "16"]:
        return False
    return (flags, action[-1], item[3], item[10], item[13]) in {
        ("2", "1", "1", "0", "1"), ("6", "1", "1", "1", "1"), ("6", "1", "1", "0", "0"),
        ("6", "2", "1", "0", "0"), ("6", "2", "2", "0", "0"),
        ("7", "1", "2", "3", "0"), ("7", "2", "3", "0", "0"), ("15", "1", "2", "3", "0"),
    }


def _supports_nonzero_slot12(action: list, item: list) -> bool:
    action_class = action[3].casefold()
    if action_class == _SEPARATOR_ACTION:
        return (action[5:] == ["0", "2"] and action[4] == ["1", _STATIC_PANEL_MODE[0], "0"]
                and item[2:4] == ["0", "1"] and item[5] == "0"
                and item[8:] == ["1e2", "2", "0", "1", "1", "0", "0", "0"])
    if action_class != _BSL_ACTION or (item[2], item[9], item[13]) != ("0", "0", "0"):
        return False

    flags, override, display = action[5], item[5], item[10]
    if (flags, override, display) == ("15", "1", "3"):
        return True

    return item[8] == "1e2" and (flags, action[-1], item[3], override, display) in {
        ("0", "1", "1", "1", "0"),
        ("1", "1", "2", "0", "2"),
        ("1", "2", "1", "0", "0"),
        ("6", "1", "1", "1", "0"),
        ("6", "1", "2", "1", "0"),
        ("7", "1", "9", "1", "2"),
        ("7", "2", "1", "1", "0"),
        ("7", "2", "2", "0", "0"),
        ("7", "2", "4", "0", "0"),
        ("7", "2", "4", "1", "0"),
        ("7", "2", "4", "1", "3"),
        ("7", "2", "5", "1", "3"),
        ("7", "2", "6", "1", "3"),
    }


def _static_platform_submenu_link(
    payload: list, container: tuple[str, str], parent: tuple[str, str], child: tuple[str, str],
    collection_keys: set[tuple[str, str]], action_namespace: str,
) -> bool:
    """Check the platform-owned submenu references observed in static BP panels."""
    if child not in _PLATFORM_SUBMENU_KEYS or payload[3][4] != "1" or payload[4:] != ["0", "0"]:
        return False
    root = (_ROOT, "4")
    if container == root:
        if parent == root:
            return child == (_PLATFORM_SUBMENU_NAMESPACE, "16")
        return parent == _ACTIONS_MENU_KEY and (
            child in collection_keys
            or (parent in collection_keys and child in _PLATFORM_SUBMENU_WITHOUT_COLLECTION)
        )
    return (parent == root and child in collection_keys and child != container
            and (container == _ACTIONS_MENU_KEY or container[0] == action_namespace))


def _validate_short_static_entry(action: list, item: list, key: tuple[str, str], path: str) -> None:
    """Verify the paired short records observed in static BP panels."""
    root = (_ROOT, "4")
    if (action[0], item[0]) != ("6", "7"):
        raise ValueError(f"{path}: short static definitions and items must be paired")
    if item[2] != "0" or item[8] != "1e2" or item[11:] != ["1", "0"]:
        raise ValueError(f"{path}: unverified short static item tokens")
    payload = action[4]
    action_class = action[3].casefold()
    slots = item[3], item[5], item[9], item[10]
    if action_class == _STANDARD_ACTION:
        if _has_form_command_context(payload):
            valid = (key == root and payload[1] == "7" and payload[3] in ("140", "141", "142")
                     and slots == ("1", "1", "0", "1"))
        else:
            if payload[4] != ["1", "99", *key, "1"]:
                raise ValueError(f"{path}: standard-action parent reference differs from its collection")
            code = payload[3]
            display = "3" if key == root and code == "80" else "0"
            valid = (key in (root, _ACTIONS_MENU_KEY)
                     and (code not in ("97", "99") or key == _ACTIONS_MENU_KEY)
                     and (code != "300" or key == root)
                     and payload[1] == "4294967295"
                     and payload[2] == _SHORT_STATIC_STANDARD_UUIDS.get(code)
                     and payload[5:] == ["0", "1"] and slots == ("1", "0", "0", display))
    elif action_class == _SEPARATOR_ACTION:
        valid = (payload == ["1", _STATIC_PANEL_MODE[0], "0"]
                 and (key, slots) in {
                     (root, ("1", "0", "2", "0")), (root, ("1", "0", "2", "1")),
                     (root, ("2", "0", "2", "0")), (_ACTIONS_MENU_KEY, ("1", "0", "2", "0")),
                 })
    else:
        child = tuple(payload[1:3])
        valid = (payload[3] == ["1", "99", *key, "1"] and payload[4:] == ["0", "0"]
                 and slots == ("1", "0", "1", "0")
                 and (key, child) in {
                     (root, _ACTIONS_MENU_KEY), (root, (_PLATFORM_SUBMENU_NAMESPACE, "16")),
                     (_ACTIONS_MENU_KEY, (_PLATFORM_SUBMENU_NAMESPACE, "15")),
                     (_ACTIONS_MENU_KEY, (_PLATFORM_SUBMENU_NAMESPACE, "16")),
                 })
    if not valid:
        raise ValueError(f"{path}: unverified short static action or item variant")


def parse_explicit_menu(value, path: str, *, auto_fill: bool = False) -> ExplicitMenu:
    """Render a bounded, structured declaration and verify its local links."""
    if not isinstance(value, dict):
        raise TypeError(f"{path}: expected an object")
    schema = value.get("schemaVersion")
    if type(schema) is not int or schema not in (0, 1):
        raise ValueError(f"{path}.schemaVersion: expected 0 or 1")
    auto = schema == 1
    if auto != auto_fill:
        raise ValueError(f"{path}: schemaVersion 1 requires autoFill; version 0 forbids it")
    input_fields = {"schemaVersion", "rootKey", "sectionHeader", "actions", "collections"}
    input_fields.update(value.keys() & {"formTargetActions"})
    if auto:
        input_fields.update(("autoPanel", "standardTargetLinks"))
    elif "staticPanelMode" in value:
        input_fields.add("staticPanelMode")
    row = _record(value, input_fields, path)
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
    if not collections or (not auto and not actions):
        raise ValueError(f"{path}: collections must be nonempty; static menus also require actions")
    rendered_actions = [_action(action, index, f"{path}.actions[{index}]", auto=auto)
                        for index, action in enumerate(actions)]
    rendered_collections = [_collection(collection, index, f"{path}.collections[{index}]", auto=auto)
                            for index, collection in enumerate(collections)]
    action_ids = [action[1].casefold() for action in rendered_actions]
    if len(set(action_ids)) != len(action_ids):
        raise ValueError(f"{path}.actions: duplicate UUID")
    actions_by_id = dict(zip(action_ids, rendered_actions))
    keys = [(collection[1].casefold(), collection[2]) for collection in rendered_collections]
    collection_keys = set(keys)
    if len(collection_keys) != len(keys) or (root_key[0].casefold(), root_key[1]) not in collection_keys:
        raise ValueError(f"{path}.collections: duplicate key or missing root")
    if root_key != (_ROOT, "4"):
        raise ValueError(f"{path}.rootKey: only the observed ordinary-panel root is supported")
    used_actions: dict[str, list[tuple[tuple[str, str], str]]] = {}
    item_ids: set[tuple[str, str]] = set()
    root_submenus: dict[tuple[str, str], list[list]] = {}
    shared_submenus: list[tuple[tuple[str, str], tuple[str, str], list]] = []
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
            action = actions_by_id.get(action_uuid)
            if action is None or not isinstance(declared_class, str) or action[3].casefold() != declared_class.casefold():
                raise ValueError(f"{path}: item references unknown action")
            # The native Fill entry has a separator action pointing to a local collection.
            if auto and item[3] in _AUTO_FILL_ENTRY_SLOTS and (
                key != root_key or action[3].casefold() != _SEPARATOR_ACTION
                or (action[4][1].casefold(), action[4][2]) not in keys
                or (action[4][1].casefold(), action[4][2]) == key
                or action[5] != "6" or action[-1] != "2" or (item[2], item[5]) != ("0", "1")
                or item[8:] != ["1e2", "1", "2", "1", "0", "0", "0", "0"]
            ):
                raise ValueError(f"{path}: unverified auto-menu fill entry")
            if auto and action[3].casefold() == _STANDARD_ACTION and action[4][4][-1] == "1":
                parent = action[4][4][2].casefold(), action[4][4][3]
                if parent != key or item[9] != "0":
                    raise ValueError(f"{path}: standard-action parent reference differs from its collection")
            if item_key in item_ids:
                raise ValueError(f"{path}: duplicate item identity")
            item_ids.add(item_key)
            local_items[item_key] = item
            used_actions.setdefault(action_uuid, []).append((key, item[9]))
            slot_path = f"{path}.collections[{collection_index}].entries[{offset}].unverifiedSlots"
            if auto:
                captioned_separator = action[3].casefold() == _SEPARATOR_ACTION and action[5] == "2"
                if (captioned_separator or item[3] in _AUTO_ANCHORED_FILL_SLOTS) and (
                    key != root_key or not _supports_anchored_auto_fill(action, item, collection, collection_keys)
                ):
                    raise ValueError(f"{path}: unverified auto-menu fill entry")
                if item[11] == "0" and (key != root_key or not _supports_zero_auto_slot11(action, item)):
                    raise ValueError(f"{slot_path}.slot11: expected '1'")
            elif action[0] == "6" or item[0] == "7":
                _validate_short_static_entry(action, item, key, slot_path)
            else:
                if item[8] != "1e2" and not _supports_alternate_slot8(action, item, collection):
                    raise ValueError(f"{slot_path}.slot8: expected '1e2'")
                if item[11] == "0" and not _supports_zero_slot11(action, item):
                    raise ValueError(f"{slot_path}.slot11: expected '1'")
                if item[12] == "1" and not _supports_nonzero_slot12(action, item):
                    raise ValueError(f"{slot_path}.slot12: unsupported nonzero entry variant")
                if item[2] == "1" and not _supports_nonzero_slot2(action, item):
                    raise ValueError(f"{slot_path}.slot2: unsupported nonzero entry variant")
            if action[3].casefold() == _SUBMENU_ACTION:
                payload = action[4]
                child = payload[1].casefold(), payload[2]
                parent = payload[3][2].casefold(), payload[3][3]
                if item[9] != "1":
                    raise ValueError(f"{path}: submenu link differs from panel keys")
                if parent == key and child in collection_keys:
                    if key == root_key:
                        root_submenus.setdefault(child, []).append(payload)
                elif not auto and (
                    _static_platform_submenu_link(
                        payload, key, parent, child, collection_keys, action_namespace.casefold(),
                    )
                    or (action[0] == "6" and key == parent == _ACTIONS_MENU_KEY
                        and child == (_PLATFORM_SUBMENU_NAMESPACE, "16"))
                ):
                    pass
                elif parent == root_key and child != key and child in collection_keys:
                    if auto and not (
                        (key == _ACTIONS_MENU_KEY or key[0] == action_namespace.casefold())
                        and child == (_AUTO_STANDARD_SUBMENU, "6") and payload[3][-1] == "1"
                    ):
                        raise ValueError(f"{path}: submenu link differs from panel keys")
                    shared_submenus.append((key, child, payload))
                else:
                    raise ValueError(f"{path}: submenu link differs from panel keys")
        tail = collections[collection_index]["tail"]
        kind = tail.get("kind")
        anchor_record = collection[-1][-1]
        anchors = [(anchor_record[index].casefold(), anchor_record[index + 1])
                   for index in range(1, len(anchor_record), 3)]
        if auto and kind == "standard" and len(anchors) == 2 and anchors[0] == anchors[1]:
            raise ValueError(f"{path}: duplicate tail anchor")
        for anchor in anchors:
            if anchor not in local_items or local_items[anchor][9] != "1":
                raise ValueError(f"{path}: tail anchor does not refer to a role-1 item in its collection")
    # A nested item can repeat the root's exact link to another root submenu.
    for container, child, payload in shared_submenus:
        if container not in root_submenus or payload not in root_submenus.get(child, []):
            raise ValueError(f"{path}: submenu link differs from panel keys")
    for action_uuid, action in actions_by_id.items():
        placements = used_actions.get(action_uuid, [])
        # A static separator can share one action between the root and Actions collections.
        shared_separator = (not auto and action[3] == _SEPARATOR_ACTION and len(placements) == 2
                            and set(placements) == {(root_key, "2"), (_ACTIONS_MENU_KEY, "2")})
        if len(placements) != 1 and not shared_separator:
            raise ValueError(f"{path}: actions and menu items must have one-to-one UUID links")
    section = [_literal(header["tagToken"], "5", path + ".sectionHeader.tagToken"),
               action_namespace,
               _number(header["nextActionNumberToken"], path + ".sectionHeader.nextActionNumberToken"),
               _literal(header["modeToken"], "1", path + ".sectionHeader.modeToken"),
               str(len(rendered_actions)), *rendered_actions,
               str(len(rendered_collections)), *rendered_collections]
    has_form_close = any(action[3].casefold() == _STANDARD_ACTION and is_form_close_payload(action[4])
                         for action in rendered_actions)
    targets_path = path + ".formTargetActions"
    target_actions: set[str] = set()
    target_numbers: set[str] = set()
    for index, target in enumerate(_list(row.get("formTargetActions", []), targets_path)):
        target_path = f"{targets_path}[{index}]"
        action_id = _uuid(target, target_path).casefold()
        action = actions_by_id.get(action_id)
        if action is None or action_id in target_actions or action[3].casefold() != _STANDARD_ACTION:
            raise ValueError(f"{target_path}: expected a unique declared standard action UUID")
        payload = action[4]
        reserved_number = (not auto and not has_zero_trailer(action) and static_control_target_kinds(payload)
                           and payload[1] in _FORM_TARGET_NUMBERS.get(payload[3], ()))
        if reserved_number:
            target_numbers.add(payload[1])
        elif not (is_form_choice_payload(payload) if auto else _requires_static_form_target(payload)):
            raise ValueError(f"{target_path}: unverified form-level standard action")
        target_actions.add(action_id)
    if not auto:
        static_mode = None
        if "staticPanelMode" in row:
            mode_path = path + ".staticPanelMode"
            static_panel = _record(row["staticPanelMode"], {"modeUuid", "modeToken"}, mode_path)
            static_mode = (_uuid(static_panel["modeUuid"], mode_path + ".modeUuid"),
                           _number(static_panel["modeToken"], mode_path + ".modeToken"))
            if static_mode not in _STATIC_PANEL_MODES:
                raise ValueError(f"{mode_path}: unverified static panel mode pair")
        for action_id, action in actions_by_id.items():
            if (action[3].casefold() == _STANDARD_ACTION
                    and (_requires_static_form_target(action[4])
                         or (action[0] == "6" and _has_form_command_context(action[4])))
                    and action_id not in target_actions):
                raise ValueError(f"{targets_path}: missing form-level standard action {action_id}")
        return ExplicitMenu(section, root_key, has_form_close=has_form_close, static_mode=static_mode,
                            form_target_actions=frozenset(target_actions),
                            form_target_numbers=frozenset(target_numbers))
    panel = _record(row["autoPanel"], {"modeUuid", "modeToken", "rootPlacement"}, path + ".autoPanel")
    mode = (_uuid(panel["modeUuid"], path + ".autoPanel.modeUuid"),
            _number(panel["modeToken"], path + ".autoPanel.modeToken"))
    if mode not in _AUTO_MODES:
        raise ValueError(f"{path}.autoPanel: unverified auto-fill mode pair")
    placement = _record(panel["rootPlacement"], {"collectionOrder", "offsetToken", "tailKind"},
                        path + ".autoPanel.rootPlacement")
    root_order = keys.index((root_key[0].casefold(), root_key[1]))
    root_tail = collections[root_order]["tail"]
    root_offset = _signed(placement["offsetToken"], path + ".autoPanel.rootPlacement.offsetToken")
    if (type(placement["collectionOrder"]) is not int or placement["collectionOrder"] != root_order
            or root_offset != root_tail["leadingToken"] or placement["tailKind"] != root_tail["kind"]):
        raise ValueError(f"{path}.autoPanel.rootPlacement: differs from the declared root collection")
    expected = {action[1].casefold(): action[4][1] for action in rendered_actions
                if action[3].casefold() == _STANDARD_ACTION
                and action[1].casefold() not in target_actions
                and not is_form_close_payload(action[4])
                and action[4][1] not in ("0", "4294967295")}
    links = _list(row["standardTargetLinks"], path + ".standardTargetLinks")
    targets: list[tuple[str, str]] = []
    seen_targets: set[str] = set()
    for index, link_value in enumerate(links):
        link_path = f"{path}.standardTargetLinks[{index}]"
        link = _record(link_value, {"actionUuid", "nativeControlId", "control"}, link_path)
        action_uuid = _uuid(link["actionUuid"], link_path + ".actionUuid").casefold()
        native_id = _number(link["nativeControlId"], link_path + ".nativeControlId")
        if action_uuid in seen_targets or expected.get(action_uuid) != native_id:
            raise ValueError(f"{link_path}: unverified standard-action target")
        seen_targets.add(action_uuid)
        targets.append((action_uuid, _text(link["control"], link_path + ".control")))
    if seen_targets != set(expected):
        raise ValueError(f"{path}.standardTargetLinks: unresolved standard-action target")
    return ExplicitMenu(section, root_key, has_form_close=has_form_close, auto_mode=mode,
                        target_links=tuple(targets), form_target_actions=frozenset(target_actions))
