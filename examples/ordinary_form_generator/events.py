"""BSL action records for ordinary forms and their controls."""

from examples.ordinary_form_hello.create_from_scratch import picture, quoted

from .table_providers import table_provider_family
from .type_patterns import Domain

_CHANGE = 2147483647
_EVENT_CODES = {
    "button": {"onClick": 0},
    "label": {"onClick": 0},
    "field": {"onChange": _CHANGE, "onBeginChoice": 2, "onClear": 3, "onOpen": 5},
    "selectField": {"onChange": _CHANGE, "onOpen": 5},
    "checkBox": {"onChange": _CHANGE},
    "radioBtn": {"onChange": _CHANGE},
    "panel": {"onPageChange": 0},
    "image": {"onClick": 0},
    "fieldHtml": {"onDocumentFormed": 0, "onclick": 2, "ondragstart": 17},
    "calendarBox": {
        "onChange": _CHANGE, "onChoice": 1, "onPeriodOutput": 2,
        "onDragCheck": 4, "onDrag": 6,
    },
    "listField": {"onRowActivate": 37, "onCheckChange": 17, "onChoice": 34},
    "graphicalSchemaField": {"onActivate": 1},
    "tableField": {
        "onChoice": 0,
        "onDrillDown": 1,
        "onAreaActivate": 2,
        "onDragStart": 3,
        "onDragCheck": 4,
        "onDragEnd": 5,
        "onDrag": 6,
    },
}
_EDITOR_EVENT_RECORDS = {
    "field": (4, {
        "onChange": _CHANGE,
        "onBeginChoiceFromList": 1,
        "onBeginChoice": 2,
        "onClear": 3,
        "onAdjust": 4,
        "onOpen": 5,
        "onChoice": 7,
        "onEndTextInput": 10,
        "onAutoCompleteText": 11,
    }),
    "selectField": (2, {
        "onChange": _CHANGE,
        "onBeginChoiceFromList": 1,
        "onClear": 3,
        "onOpen": 5,
        "onChoice": 7,
    }),
    "checkBox": (2, {"onChange": _CHANGE}),
}
EDITOR_SUPPORTED_EVENTS = {kind: frozenset(codes) for kind, (_, codes) in _EDITOR_EVENT_RECORDS.items()}
FORM_EVENT_CODES = {
    "onBeforeOpen": 70000,
    "onOpen": 70001,
    "onBeforeClose": 70002,
    "onClose": 70003,
    "onChoice": 70004,
    "onObjectActivation": 70005,
    "onNewObjectWrite": 70006,
    "onNotification": 70007,
    "onReopen": 70008,
    "onRefreshDisplay": 70009,
    "onExternalEvent": 70010,
}
_TABLE_EVENT_CODES = {
    "onChoice": 34,
    "onRowActivate": 35,
    "onColumnActivate": 36,
    "onCellActivate": 37,
    "onBeforeAdd": 40,
    "onBeforeChange": 41,
    "onBeforeDelete": 42,
    "onBeginEdit": 43,
    "onBeforeEndEdit": 44,
    "onCheckChange": 45,
    "onRowOutput": 47,
    "onValueChoice": 48,
    "onEndEdit": 49,
    "onNewObjectWrite": 50,
    "onAfterDelete": 51,
    "onChoiceProcessing": 52,
    "onGetData": 53,
    "onDragStart": 900,
    "onDragCheck": 901,
    "onDragEnd": 902,
    "onDrag": 903,
}
_PROVIDER_EVENTS = {
    "CatalogList": (8, {"onBeforeSetDeletionMark": 10001}),
    "DocumentJournalList": (1, {"onBeforeSetDeletionMark": 10000}),
    "DocumentList": (1, {"onBeforeSetDeletionMark": 10000}),
    "valueTree": (3, {"onBeforeExpand": 10000}),
}
SUPPORTED_EVENTS = {kind: frozenset(codes) for kind, codes in _EVENT_CODES.items()}


def _actions(events: tuple[tuple[str, str], ...], codes: dict[str, int]) -> list:
    actions = []
    for event, procedure in events:
        handler = quoted(procedure)
        caption = [1, 0]
        presentation = [1, handler, caption, caption, caption, picture(), [0, 0, 0]]
        actions.append(
            [
                codes[event],
                "e1692cc2-605b-4535-84dd-28440238746c",
                [3, handler, presentation],
            ]
        )
    return [len(actions), *actions]


def set_events(raw: list, kind: str, events: tuple[tuple[str, str], ...]) -> None:
    slot = {"field": 4, "radioBtn": 5, "graphicalSchemaField": 3, "tableField": 17}.get(kind, 2)
    raw[2][slot] = _actions(events, _EVENT_CODES[kind])


def set_form_events(layout: list, events: tuple[tuple[str, str], ...]) -> None:
    layout[4] = _actions(events, FORM_EVENT_CODES)


def table_event_keys(domain: Domain) -> frozenset[str]:
    """Return events for a table and its bound provider."""
    provider = _PROVIDER_EVENTS.get(table_provider_family(domain))
    return frozenset(_TABLE_EVENT_CODES).union(provider[1] if provider else ())


def set_table_events(config: list, domain: Domain, events: tuple[tuple[str, str], ...]) -> None:
    common = tuple(event for event in events if event[0] in _TABLE_EVENT_CODES)
    config[4] = _actions(common, _TABLE_EVENT_CODES)
    provider_events = tuple(event for event in events if event[0] not in _TABLE_EVENT_CODES)
    if provider_events:
        slot, codes = _PROVIDER_EVENTS[table_provider_family(domain)]
        config[3][1][slot] = _actions(provider_events, codes)


def set_editor_events(raw: list, kind: str, events: tuple[tuple[str, str], ...]) -> None:
    """Place actions on the nested editor of a static screen column."""
    slot, codes = _EDITOR_EVENT_RECORDS[kind]
    raw[2][slot] = _actions(events, codes)
