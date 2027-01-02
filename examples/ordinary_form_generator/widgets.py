"""Ordinary form controls with their native versioned property records."""

import json
import math
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

from examples.ordinary_form_hello.contract_containers import button_menu_records
from examples.ordinary_form_hello.create_from_scratch import appearance, picture, quoted

from .type_patterns import parse_domain, wire_pattern

WIDGETS = {
    "button": "6ff79819-710e-4145-97cd-1618da79e3e2",
    "chart": "a8b97779-1a4b-4059-b09c-807f86d2a461",
    "pivotChart": "a26da99e-184a-4823-b0d6-62816d38dc4e",
    "tableField": "236a17b3-7f44-46d9-a907-75f9cdc61ab5",
    "calendarBox": "e3c063d8-ef92-41be-9c89-b70290b5368b",
    "fieldHtml": "d92a805c-98ae-4750-9158-d9ce7cec2f20",
    "graphicalSchemaField": "42248403-7748-49da-b782-e4438fd7bff3",
    "image": "151ef23e-6bb2-4681-83d0-35bc2217230c",
    "indicator": "b1db1f86-abbb-4cf0-8852-fe6ae21650c2",
    "listField": "19f8b798-314e-4b4e-8121-905b2a7a03f5",
    "radioBtn": "782e569a-79a7-4a4f-a936-b48d013936ec",
    "separator": "36e52348-5d60-4770-8e89-a16ed50a2006",
    "textDocumentField": "14c4a229-bfc3-42fe-9ce1-2da049fd0109",
    "trackBar": "6c06cd5d-8481-4b6f-a90a-7a97a8bb8bef",
}
SEPARATOR_ORIENTATION = {"vertical": 0, "horizontal": 1, "auto": 2}
IMAGE_SIZE_MODES = {"actual": 0, "stretch": 1, "proportional": 2, "tile": 3, "auto": 4, "actualUnscaled": 5}
DATA_WIDGETS = {"calendarBox": "date", "indicator": "number", "listField": "valueList", "trackBar": "number"}


@lru_cache(maxsize=1)
def _empty_objects() -> dict:
    # Platform serialization of new, empty objects (no application metadata).
    path = Path(__file__).with_name("empty_objects.json")
    return json.loads(path.read_text(encoding="utf-8"))


def empty_spreadsheet() -> list:
    return deepcopy(_empty_objects()["spreadsheet"][0])


def option_value(value, export, path: str) -> list:
    if isinstance(value, bool):
        return ['"B"', int(value)]
    if isinstance(value, int) or isinstance(value, float) and math.isfinite(value):
        return ['"N"', str(value)]
    if isinstance(value, str):
        return ['"S"', quoted(value)]
    if value is None:
        return ['"U"']
    if isinstance(value, dict) and value.keys() == {"enum", "member"} and export is not None:
        name, member = value["enum"], value["member"]
        if isinstance(name, str) and name.startswith("EnumRef."):
            domain = parse_domain({"kind": "reference", "name": name}, export, path)
            type_id = domain[0].qualifiers[0]
            if member is None:
                member_id = "00000000-0000-0000-0000-000000000000"
            elif isinstance(member, str):
                owner = export.owner_object("Enum." + name.partition(".")[2], path)
                for item in owner.findall("./{*}ChildObjects/{*}EnumValue"):
                    if item.findtext("./{*}Properties/{*}Name", "").casefold() == member.casefold():
                        member_id = item.attrib["uuid"]
                        break
                else:
                    raise ValueError(f"{path}.member: unknown enum member {member!r} in {name}")
            else:
                raise ValueError(f"{path}.member: expected an enum member name or null")
            return ['"#"', "5c14e26f-099b-4d37-84a6-b433d87400da", [0, type_id, member_id]]
    raise ValueError(f"{path}: expected a scalar or an enum member with --metadata-root")


def widget_record(control, element_id, placement, caption):
    kind = control.kind
    style = appearance(0)[0]
    if control.border_color is not None:
        style[6] = control.border_color
    color = [3, 4, [0]]
    border = [3, 1, [-18], 0, 0, 0]
    background = [3, 3, [-22]]
    no_id = "00000000-0000-0000-0000-000000000000"
    extra = []
    image = control.picture if control.picture is not None else picture()
    if kind == "chart":
        config, chart = deepcopy(_empty_objects()["chart"])
        extra.append(chart)
    elif kind == "pivotChart":
        config = deepcopy(_empty_objects()["pivotChart"][0])
    elif kind == "tableField":
        document = empty_spreadsheet()
        width, height = control.page_size or (0, 0)
        if control.rect is not None:
            left, top, right, bottom = control.rect
            width, height = right - left, bottom - top
        printing = [1, 0, 0, 100, 0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
                    1, '""', 0, 1, [3, 0, 0, 0, 0, no_id], 0]
        config = [13, 0, 24, width, height, 5, 5, 1, 1, background, border, document, 0, 1,
                  printing, 1, 1, [0], 0, 0, 0, 0, 0, 1, 0, 1, 1, 0]
    elif kind == "button":
        if control.commands:
            properties = [style, 10, caption, 1, 1, 0, 0, 0, image, [0, 0, 0], 0, 1,
                          button_menu_records(control.commands)]
        else:
            properties = [style, 14, caption, 1, 1, 0, 0, 0, image, [0, 0, 0], 0, 0, 0, 0, 0, 2]
        config = [1, properties, [0]]
    elif kind == "fieldHtml":
        config = [5, 0, [0], background, control.html_frame or border,
                  1 if control.html_view else 2, control.html_tail_token]
    elif kind == "image":
        style[5] = int(control.transparent_background)
        config = [1, [style, 15, control.image_size_mode, int(bool(control.hyperlink)), image,
                      [0, 0, 0], int(control.image_tab_stop), 1, 0, 0, [1, 0]], [0]]
    elif kind == "indicator":
        config = [0, [style, 3, control.minimum, control.maximum, 1, 1, 0, 2]]
    elif kind == "calendarBox":
        config = [1, [style, 7, [3, 3, [-16]], [3, 3, [-14]], [3, 3, [-15]],
                      "00010101000000", "00010101000000", 1, 1, 0, 0, 0], [0]]
    elif kind == "listField":
        font = [6, 2, 0, [-20], 1]
        columns = [12, 100744736, color, color, color, color, [3, 3, [-14]], [3, 3, [-15]],
                   [3, 3, [-13]], 2, 2, 0, 0, 0, 1, 0, 1, 1, font, font, 2, 0, 1, 0]
        config = [1, [style, columns, 6, 0, 0, 1, 0], [0]]
    elif kind == "radioBtn":
        domain = control.binding.domain if control.binding else ()
        config = [4, wire_pattern(domain or ()), [[style, 4, caption, 1, 0, 1], 1], 0, control.option, [0]]
    elif kind == "separator":
        config = [0, [style, 2, SEPARATOR_ORIENTATION[control.orientation], 0]]
    elif kind == "textDocumentField":
        config = [style, 6, 1, no_id, [0], 1, 0]
    elif kind == "graphicalSchemaField":
        config = [style, 5, deepcopy(_empty_objects()["graphicalSchema"]), [0], 1, 0]
    elif kind == "trackBar":
        config = [1, [style, 4, control.minimum, control.maximum, control.step, control.page_step, 2, 2, 10], [0]]
    else:
        raise ValueError(f"Unknown ordinary control {kind!r}")
    return [WIDGETS[kind], element_id, config, *extra, placement, [14, quoted(control.name), 4294967295, 0, 0, int(control.group_start)], [0]]
