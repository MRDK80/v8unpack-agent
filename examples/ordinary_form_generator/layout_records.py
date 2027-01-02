"""Group, table and edge records for ordinary forms."""

from __future__ import annotations

from copy import deepcopy
from typing import TYPE_CHECKING

from examples.ordinary_form_hello.contract_containers import localized
from examples.ordinary_form_hello.contract_field import input_field_style
from examples.ordinary_form_hello.create_from_scratch import quoted

from .events import set_table_events
from .selection_choices import ChoiceList
from .table_providers import table_provider
from .type_patterns import Domain, wire_pattern

if TYPE_CHECKING:
    from .description import Control

_EDGE_CODES = {"top": 0, "bottom": 1, "left": 2, "right": 3}


def _set_edge_index(record: list, start: int, index: list[list[list]]) -> None:
    entries = []
    for group in index:
        entries.extend([len(group), *group])
    record[start:start + 4] = entries


def attach_edges(panel_style: list, children: list[tuple[Control, str, list]]) -> None:
    """Resolve links after assigning IDs; index dependants on each target edge."""
    ids = {control.identifier.casefold(): element_id for control, element_id, _ in children}
    indices: dict[str, list[list[list]]] = {target: [[], [], [], []] for target in ids.values()}
    page_edges: list[list[list]] = [[], [], [], []]
    for control, element_id, placement in children:
        indexed = set()
        for anchor in control.anchors:
            edge = _EDGE_CODES[anchor.edge]
            target_edge = _EDGE_CODES[anchor.target_edge]
            target = ids[anchor.control.casefold()] if anchor.control else None
            placement[6 + edge][anchor.slot] = [2, target or 0, target_edge, anchor.offset]
            index = indices[target] if target else page_edges
            backlink = (target, target_edge, edge)
            if backlink not in indexed:
                index[target_edge].append([0, element_id, edge])
                indexed.add(backlink)
    _set_edge_index(panel_style, 2, page_edges)
    for _, element_id, placement in children:
        _set_edge_index(placement, 12, indices[element_id])


def group_record(style, placement, name, element_id, title):
    appearance = deepcopy(style)
    line = [3, 0, [0], 4, 1, 0, "cf48d3ca-5bd4-45b9-bb8f-a0922a8335f2"]
    return [
        "90db814a-c75f-4b54-bc96-df62e554d67d",
        element_id,
        [0, [appearance, 8, localized(title) if title else [1, 0], line, 0]],
        placement,
        [14, quoted(name), 4294967295, 0, 0, 0],
        [0],
    ]


def table_record(
    placement, name, element_id, domain: Domain, events: tuple[tuple[str, str], ...] = (),
    *, standalone: bool = False, change_row_composition: bool = True, pattern_domain: Domain | None = None,
    initial_list_display: int = 0, value_table_provider_flag: int | None = None,
    show_header: bool | None = None, report_filter: bool = False, composer_provider_flag: int | None = None,
):
    """Build the table control. Use the native data provider for its declared domain."""
    color = [3, 4, [0]]
    font = [6, 2, 0, [-20], 1]
    view = [
        10, 1, color, color, [6, 3, 0, 1], 0, [3, 3, [-22]], color, color,
        [3, 3, [-7]], [3, 3, [-21]], [3, 1, [-18], 0, 0, 0], [1, 0],
    ]
    flags = 117643277
    if show_header is False:
        # The low bit controls the visible header strip on the verified providers.
        flags &= ~1
    columns = [
        15, flags, color, color, color, color, [3, 3, [-14]], [3, 3, [-15]],
        [3, 3, [-13]], 2, 2, 0, 0, 0, 0, 0, 1, 1, font, font, initial_list_display, 0,
        int(change_row_composition), [0], 0, 0, 0, 0,
    ]
    provider = deepcopy(table_provider(domain, standalone=standalone))
    assert provider is not None
    if value_table_provider_flag is not None:
        provider[1][3] = value_table_provider_flag
    if composer_provider_flag is not None:
        provider[1] = [3, 0, composer_provider_flag]
    elif report_filter:
        provider[1][2] = 1
    config = [
        5, wire_pattern(domain if pattern_domain is None else pattern_domain),
        [view, columns], provider, [0],
    ]
    if events:
        set_table_events(config, domain, events)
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
    caption = localized(title) if title else [1, 0]
    config = [1, [[appearance, 6, caption, 1, 0, 1, 0, 100, 1], 4, 0, 0, 0, 0, 0], [0]]
    return [
        "35af3d93-d7c7-4a2e-a8eb-bac87a1a3f26",
        element_id,
        config,
        placement,
        [14, quoted(name), 4294967295, 0, 0, 0],
        [0],
    ]


def select_field_record(style, placement, name, element_id, choices: ChoiceList | None = None,
                        *, open_button: bool | None = None):
    """Build the selection control independently of the bound value pattern."""
    presentation = input_field_style(style)
    presentation[6], presentation[14], presentation[24] = 1, 255, 1
    if open_button is not None:
        presentation[10] = int(open_button)
    if choices is not None:
        # The marker introduces an optional record before the remaining appearance fields.
        presentation[25] = 1
        presentation.insert(26, choices.wire())
    return [
        "64483e7f-3833-48e2-8c75-2c31aac49f6e",
        element_id,
        [2, presentation, [0]],
        placement,
        [14, quoted(name), 4294967295, 0, 0, 0],
        [0],
    ]
