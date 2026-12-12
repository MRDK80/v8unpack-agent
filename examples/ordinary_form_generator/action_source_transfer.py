"""Translate native command panel source IDs before loading a description.

``native_controls`` must contain every element from the original form, not
just elements selected for transfer. For a transferred element with a
declared key, map the original ID to that key. Otherwise an omitted
target could look like a dangling reference.
"""

from collections.abc import Iterable, Iterator, Mapping
from copy import deepcopy
from typing import Any


def resolve_action_sources(
    description: dict[str, Any], native_controls: Mapping[int, str],
) -> dict[str, Any]:
    """Replace native source IDs with declarative control references.

    A source ID missing from the original form behaves as ``None`` in the
    client. An existing source must resolve to a transferred table or HTML
    field; silently dropping that reference would change its actions.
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
    for node in nodes:
        if node["kind"] != "commandPanel":
            continue
        source = node.get("actionSource")
        if not isinstance(source, dict) or set(source) != {"sourceId"}:
            continue
        source_id = source["sourceId"]
        if type(source_id) is not int or not 0 <= source_id <= 4294967295:
            raise ValueError(f"{node['name']}.actionSource.sourceId: expected a 32-bit integer")
        if source_id == 0:
            node["actionSource"] = "form"
        elif source_id == 4294967295:
            node["actionSource"] = None
        elif source_id not in native_controls:
            if node.get("autoFill", False) is not False:
                raise ValueError(f"{node['name']}.actionSource: missing source with autoFill enabled")
            node["actionSource"] = None
        else:
            name = native_controls[source_id]
            if controls.get(name.casefold()) not in {"table", "fieldHtml"}:
                raise ValueError(f"{node['name']}.actionSource: source ID {source_id}"
                                 " does not name a transferred table or HTML field")
            node["actionSource"] = {"control": name}
    return result
