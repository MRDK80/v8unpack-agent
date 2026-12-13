"""BSL action records for ordinary forms and their controls."""

from examples.ordinary_form_hello.create_from_scratch import picture, quoted

_CHANGE = 2147483647
_CODES = {"onChange": _CHANGE, "onBeginChoice": 2, "onClear": 3, "onOpen": 5}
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
SUPPORTED_EVENTS = {
    "button": frozenset({"onClick"}),
    "label": frozenset({"onClick"}),
    "field": frozenset(_CODES),
    "selectField": frozenset({"onChange"}),
    "checkBox": frozenset({"onChange"}),
    "tableField": frozenset({"onDrillDown"}),
}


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
    if kind == "tableField":
        raw[2][17] = _actions(events, {"onDrillDown": 1})
    else:
        codes = {"onClick": 0} if kind in {"button", "label"} else _CODES
        raw[2][4 if kind == "field" else 2] = _actions(events, codes)


def set_form_events(layout: list, events: tuple[tuple[str, str], ...]) -> None:
    layout[4] = _actions(events, FORM_EVENT_CODES)
