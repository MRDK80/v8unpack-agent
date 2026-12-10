"""Action records for ordinary controls with BSL procedures."""

from examples.ordinary_form_hello.create_from_scratch import picture, quoted

_CHANGE = 2147483647
_CODES = {"onChange": _CHANGE, "onBeginChoice": 2, "onClear": 3, "onOpen": 5}
SUPPORTED_EVENTS = {
    "button": frozenset({"onClick"}),
    "field": frozenset(_CODES),
    "selectField": frozenset({"onChange"}),
    "checkBox": frozenset({"onChange"}),
}


def set_events(raw: list, kind: str, events: tuple[tuple[str, str], ...]) -> None:
    actions = []
    for event, procedure in events:
        handler = quoted(procedure)
        caption = [1, 0]
        presentation = [1, handler, caption, caption, caption, picture(), [0, 0, 0]]
        actions.append(
            [
                0 if event == "onClick" else _CODES[event],
                "e1692cc2-605b-4535-84dd-28440238746c",
                [3, handler, presentation],
            ]
        )
    raw[2][4 if kind == "field" else 2] = [len(actions), *actions]
