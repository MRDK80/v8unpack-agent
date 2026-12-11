"""Read-only properties carried by ordinary control configurations."""

# Paths are relative to the control configuration, independent of placement.
# Table and list configurations use an editable bit, with inverted polarity.
_SLOTS = {
    "field": ((2, 0, 13), None),
    "selectField": ((1, 13), None),
    "table": ((2, 1, 1), 1024),
    "listField": ((1, 1, 1), 1024),
    "graphicalSchemaField": ((4,), None),
    "tableField": ((20,), None),
    "textDocumentField": ((5,), None),
}
READ_ONLY_KINDS = frozenset(_SLOTS)


def set_read_only(raw: list, kind: str, read_only: bool) -> None:
    path, editable_bit = _SLOTS[kind]
    config = raw[2]
    for index in path[:-1]:
        config = config[index]
    slot = path[-1]
    if editable_bit is None:
        config[slot] = int(read_only)
    elif read_only:
        config[slot] = int(config[slot]) & ~editable_bit
    else:
        config[slot] = int(config[slot]) | editable_bit
