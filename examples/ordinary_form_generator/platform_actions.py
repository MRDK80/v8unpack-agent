"""Validate the seven fields of a standard ordinary-form action."""

from uuid import UUID


def _uint32(value, path: str) -> int:
    if type(value) is not int or not 0 <= value <= 4294967295:
        raise ValueError(f"{path}: expected an unsigned 32-bit integer")
    return value


def _uuid(value, path: str) -> str:
    if isinstance(value, str):
        try:
            if str(UUID(value)) == value.lower():
                return value
        except ValueError:
            pass
    raise ValueError(f"{path}: expected a UUID")


def _flag(value, path: str) -> int:
    if type(value) is not int or value not in (0, 1):
        raise ValueError(f"{path}: expected 0 or 1")
    return value


def standard_action(value, path: str) -> list:
    if not isinstance(value, list) or len(value) != 7 or type(value[0]) is not int or value[0] != 6:
        raise ValueError(f"{path}: expected a seven-field version 6 action")
    context = value[4]
    if not isinstance(context, list) or len(context) != 5 or type(context[0]) is not int or context[0] != 1:
        raise ValueError(f"{path}[4]: expected a five-field version 1 action context")
    return [
        6, _uint32(value[1], f"{path}[1]"), _uuid(value[2], f"{path}[2]"), _uint32(value[3], f"{path}[3]"),
        [
            1, _uint32(context[1], f"{path}[4][1]"), _uuid(context[2], f"{path}[4][2]"),
            _uint32(context[3], f"{path}[4][3]"), _flag(context[4], f"{path}[4][4]"),
        ],
        _flag(value[5], f"{path}[5]"), _flag(value[6], f"{path}[6]"),
    ]
