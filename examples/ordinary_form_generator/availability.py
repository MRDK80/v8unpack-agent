"""Initial availability in the native configurations of ordinary controls."""

# Most controls store the flag in their appearance, at index 1. The
# spreadsheet control keeps it directly in its configuration.
_ENABLED_SLOTS = {
    "button": (1, 0, 1),
    "calendarBox": (1, 0, 1),
    "checkBox": (1, 0, 0, 1),
    "commandPanel": (1, 0, 1),
    "field": (2, 0, 0, 1),
    "graphicalSchemaField": (0, 1),
    "group": (1, 0, 1),
    "image": (1, 0, 1),
    "indicator": (1, 0, 1),
    "label": (1, 0, 1),
    "listField": (1, 0, 1),
    "panel": (1, 0, 1),
    "radioBtn": (2, 0, 0, 1),
    "selectField": (1, 0, 1),
    "separator": (1, 0, 1),
    "table": (2, 0, 1),
    "tableField": (8,),
    "textDocumentField": (0, 1),
    "trackBar": (1, 0, 1),
}
ENABLED_KINDS = frozenset(_ENABLED_SLOTS)


def set_enabled(raw: list, kind: str, enabled: bool) -> None:
    path = _ENABLED_SLOTS[kind]
    record = raw[2]
    for index in path[:-1]:
        record = record[index]
    record[path[-1]] = int(enabled)
