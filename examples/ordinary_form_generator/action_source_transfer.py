"""Translate native command panel source IDs before loading a description.

``native_controls`` must contain every element from the original form, not
just elements selected for transfer. For a transferred element with a
declared key, map the original ID to that key. Otherwise an omitted
target could look like a dangling reference.
"""

from collections.abc import Iterable, Iterator, Mapping
from copy import deepcopy
from typing import Any, Literal


def resolve_panel_action_source(
    source_id: object, *, panel: str, auto_fill: bool, native_controls: Mapping[int, str | None],
) -> Literal["form"] | dict[str, str] | None:
    """Resolve one wire ID during transfer, using the full original control inventory.

    Map each ID to the declared key of its transferred table or HTML field,
    or to None if the element cannot serve as a source in the new form.
    """
    path = f"{panel}.actionSource"
    if type(source_id) is not int or not 0 <= source_id <= 4294967295:
        raise ValueError(f"{path}.sourceId: expected a 32-bit integer")
    if source_id == 0:
        return "form"
    if source_id == 4294967295:
        return None
    if source_id not in native_controls:
        if auto_fill is not False:
            raise ValueError(f"{path}: missing source with autoFill enabled (source ID {source_id})")
        return None
    target = native_controls[source_id]
    if target is None:
        raise ValueError(f"{path}: source ID {source_id} does not name a transferred table or HTML field")
    return {"control": target}


def resolve_action_sources(
    description: dict[str, Any], native_controls: Mapping[int, str],
) -> dict[str, Any]:
    """Replace native source IDs with declarative control references.

    A source ID missing from the original form is normalized with auto-fill
    disabled. An existing source must resolve to a transferred table or HTML
    field.
    """
    result = deepcopy(description)
    controls: dict[str, str] = {}

    def walk(items: Iterable[dict[str, Any]]) -> Iterator[dict[str, Any]]:
        for control in items:
            yield control
            for page in control.get("pages", []):
                yield from walk(page.get("controls", []))
            yield from walk(control.get("controls", []))

    nodes = list(walk(control for page in result.get("pages", []) for control in page.get("controls", [])))
    for node in nodes:
        identifier = node.get("key", node.get("name"))
        if isinstance(identifier, str):
            controls[identifier.casefold()] = node["kind"]
    source_targets = {
        native_id: name if controls.get(name.casefold()) in {"table", "fieldHtml"} else None
        for native_id, name in native_controls.items()
    }
    for node in nodes:
        if node["kind"] != "commandPanel":
            continue
        source = node.get("actionSource")
        if not isinstance(source, dict) or set(source) != {"sourceId"}:
            continue
        node["actionSource"] = resolve_panel_action_source(
            source["sourceId"], panel=node["name"], auto_fill=node.get("autoFill", False),
            native_controls=source_targets,
        )
    return result
