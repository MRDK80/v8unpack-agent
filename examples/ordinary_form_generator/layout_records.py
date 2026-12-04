"""Group, table and edge records for ordinary forms."""

from copy import deepcopy

from examples.ordinary_form_hello.contract_containers import localized
from examples.ordinary_form_hello.create_from_scratch import quoted

from .description import Anchor
from .type_patterns import VALUE_TABLE_UUID

TABLE_PATTERN = ['"Pattern"', ['"#"', VALUE_TABLE_UUID]]
_EDGE_CODES = {"top": 0, "bottom": 1, "left": 2, "right": 3}


def attach_edges(
    placement: list, anchors: tuple[Anchor, ...], element_id: str, index: list[list[list]]
) -> None:
    for anchor in anchors:
        edge = _EDGE_CODES[anchor.edge]
        page_edge = _EDGE_CODES[anchor.page_edge]
        placement[6 + edge][1] = [2, 0, page_edge, anchor.offset]
        index[page_edge].append([0, element_id, edge])


def set_edge_index(panel_style: list, index: list[list[list]]) -> None:
    """List controls to reposition when each page boundary moves."""
    entries = []
    for group in index:
        entries.extend([len(group), *group])
    panel_style[2:6] = entries


def group_record(style, placement, name, element_id, title):
    appearance = deepcopy(style)
    line = [3, 0, [0], 4, 1, 0, "cf48d3ca-5bd4-45b9-bb8f-a0922a8335f2"]
    return [
        "90db814a-c75f-4b54-bc96-df62e554d67d",
        element_id,
        [0, [appearance, 8, localized(title), line, 0]],
        placement,
        [14, quoted(name), 4294967295, 0, 0, 0],
        [0],
    ]


def table_record(placement, name, element_id):
    """Build the table control. Its bound value table supplies columns at runtime."""
    color = [3, 4, [0]]
    font = [6, 2, 0, [-20], 1]
    view = [
        10, 1, color, color, [6, 3, 0, 1], 0, [3, 3, [-22]], color, color,
        [3, 3, [-7]], [3, 3, [-21]], [3, 1, [-18], 0, 0, 0], [1, 0],
    ]
    columns = [
        15, 117643277, color, color, color, color, [3, 3, [-14]], [3, 3, [-15]],
        [3, 3, [-13]], 2, 2, 0, 0, 0, 0, 0, 1, 1, font, font, 0, 0, 1, [0], 0, 0, 0, 0,
    ]
    config = [
        5, TABLE_PATTERN, [view, columns],
        ["342cf854-134c-42bb-8af9-a2103d5d9723", [5, 0, 0, 1]], [0],
    ]
    return [
        "ea83fe3a-ac3c-4cce-8045-3dddf35b28b1",
        element_id,
        config,
        placement,
        [14, quoted(name), 4294967295, 0, 0, 0],
        [0],
    ]


def check_box_record(style, placement, name, element_id, title):
    appearance = deepcopy(style)
    config = [1, [[appearance, 6, localized(title), 1, 0, 1, 0, 100, 1], 4, 0, 0, 0, 0, 0], [0]]
    return [
        "35af3d93-d7c7-4a2e-a8eb-bac87a1a3f26",
        element_id,
        config,
        placement,
        [14, quoted(name), 4294967295, 0, 0, 0],
        [0],
    ]


def select_field_record(field):
    """Use the field's presentation style in the selection-control record."""
    style = field[2][2][0]
    style[6], style[7], style[8], style[10], style[24] = 1, 0, 0, 0, 1
    field[0] = "64483e7f-3833-48e2-8c75-2c31aac49f6e"
    field[2] = [2, style, [0]]
    return field
