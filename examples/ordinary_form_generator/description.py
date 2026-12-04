"""Input schema for the synthetic ordinary-form generator."""

import json
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Command:
    name: str
    title: str
    handler: str


@dataclass(frozen=True)
class Control:
    name: str
    kind: str
    rect: tuple[int, int, int, int]
    attribute: str = ""
    title: str = ""
    commands: tuple[Command, ...] = ()
    pages: tuple["Page", ...] = ()


@dataclass(frozen=True)
class Page:
    name: str
    title: str
    controls: tuple[Control, ...]


@dataclass(frozen=True)
class Description:
    title: str
    width: int
    height: int
    attributes: tuple[str, ...]
    page: Page
    module: str


def _object(value, required: set[str], path: str) -> dict:
    if not isinstance(value, dict):
        raise TypeError(f"{path}: expected an object")
    missing = required - value.keys()
    unexpected = value.keys() - required
    if missing:
        raise ValueError(f"{path}: missing keys: {', '.join(sorted(missing))}")
    if unexpected:
        raise ValueError(f"{path}: unsupported keys: {', '.join(sorted(unexpected))}")
    return value


def _array(value, path: str) -> list:
    if not isinstance(value, list):
        raise TypeError(f"{path}: expected an array")
    return value


def _text(value, path: str) -> str:
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError(f"{path}: expected a non-empty string")
    return value


def _name(value, path: str, seen: set[str] | None = None) -> str:
    if not isinstance(value, str) or not value.isidentifier():
        raise ValueError(f"{path}: expected an identifier")
    if seen is not None:
        key = value.casefold()
        if key in seen:
            raise ValueError(f"{path}: duplicate name {value!r}")
        seen.add(key)
    return value


def _coordinates(value, count: int, path: str) -> list[int]:
    array = _array(value, path)
    if len(array) != count or any(type(n) is not int or n < 0 for n in array):
        raise ValueError(f"{path}: expected {count} nonnegative integers")
    return array


_CONTROL_KEYS = {
    "field": {"attribute"},
    "label": {"title"},
    "panel": {"pages"},
    "commandPanel": {"commands"},
}
_PROCEDURE = re.compile(
    r"^\s*(?:Процедура|Procedure)\s+(\w+)\s*\(", re.MULTILINE | re.IGNORECASE
)


def _commands(value, handlers: set[str], path: str) -> tuple[Command, ...]:
    seen: set[str] = set()
    commands = []
    for index, item in enumerate(_array(value, path)):
        location = f"{path}[{index}]"
        item = _object(item, {"name", "title", "handler"}, location)
        name = _name(item["name"], location + ".name", seen)
        title = _text(item["title"], location + ".title")
        handler = _name(item["handler"], location + ".handler")
        if handler.casefold() not in handlers:
            raise ValueError(f"{location}.handler: procedure {handler!r} missing from BSL module")
        commands.append(Command(name, title, handler))
    if not commands:
        raise ValueError(f"{path}: at least one command is required")
    return tuple(commands)


def _pages(
    value, attributes: set[str], handlers: set[str], control_names: set[str], path: str
) -> tuple[Page, ...]:
    seen: set[str] = set()
    pages = []
    for index, page in enumerate(_array(value, path)):
        location = f"{path}[{index}]"
        page = _object(page, {"name", "title", "controls"}, location)
        name = _name(page["name"], location + ".name", seen)
        title = _text(page["title"], location + ".title")
        controls = tuple(
            _control(item, attributes, handlers, control_names, f"{location}.controls[{i}]")
            for i, item in enumerate(_array(page["controls"], location + ".controls"))
        )
        pages.append(Page(name, title, controls))
    if not pages:
        raise ValueError(f"{path}: at least one page is required")
    return tuple(pages)


def _control(value, attributes: set[str], handlers: set[str], names: set[str], path: str) -> Control:
    kind = value.get("kind") if isinstance(value, dict) else None
    if not isinstance(kind, str) or kind not in _CONTROL_KEYS:
        raise ValueError(f"{path}.kind: unsupported control kind {kind!r}")
    item = _object(value, {"kind", "name", "rect"} | _CONTROL_KEYS[kind], path)
    name = _name(item["name"], path + ".name", names)
    left, top, right, bottom = _coordinates(item["rect"], 4, path + ".rect")
    if left >= right or top >= bottom:
        raise ValueError(f"{path}.rect: right and bottom must exceed left and top")
    rect = (left, top, right, bottom)
    if kind == "field":
        attribute = _name(item["attribute"], path + ".attribute")
        if attribute not in attributes:
            raise ValueError(f"{path}.attribute: undeclared attribute {attribute!r}")
        return Control(name, kind, rect, attribute=attribute)
    if kind == "label":
        return Control(name, kind, rect, title=_text(item["title"], path + ".title"))
    if kind == "panel":
        pages = _pages(item["pages"], attributes, handlers, names, path + ".pages")
        return Control(name, kind, rect, pages=pages)
    commands = _commands(item["commands"], handlers, path + ".commands")
    return Control(name, kind, rect, commands=commands)


def load_description(source: Path) -> Description:
    """Read and validate the description and its local BSL module before building."""
    document = _object(
        json.loads(source.read_text(encoding="utf-8-sig")),
        {"version", "title", "size", "attributes", "pages", "module"},
        "description",
    )
    if type(document["version"]) is not int or document["version"] != 1:
        raise ValueError("description.version: expected schema version 1")
    title = _text(document["title"], "description.title")
    width, height = _coordinates(document["size"], 2, "description.size")
    if not width or not height:
        raise ValueError("description.size: width and height must be positive")

    attributes = []
    seen = {"обработкаобъект"}
    for index, attr in enumerate(_array(document["attributes"], "description.attributes")):
        path = f"description.attributes[{index}]"
        attr = _object(attr, {"name", "type"}, path)
        name = _name(attr["name"], path + ".name", seen)
        if attr["type"] != "string":
            raise ValueError(f"{path}.type: unsupported attribute type {attr['type']!r}")
        attributes.append(name)

    filename = _text(document["module"], "description.module")
    if "/" in filename or "\\" in filename or ":" in filename or not filename.endswith(".bsl"):
        raise ValueError("description.module: expected the name of a .bsl file alongside the JSON")
    module = source.with_name(filename).read_text(encoding="utf-8-sig")
    handlers = {match.group(1).casefold() for match in _PROCEDURE.finditer(module)}
    pages = _pages(document["pages"], set(attributes), handlers, set(), "description.pages")
    if len(pages) != 1:
        raise ValueError("description.pages: expected exactly one root page")
    return Description(title, width, height, tuple(attributes), pages[0], module)
