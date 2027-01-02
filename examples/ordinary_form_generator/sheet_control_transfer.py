"""Convert inline controls from an ordinary 0-27 TableField to declarations."""

from collections.abc import Callable
from typing import Any

from v8unpack.MetaDataObject.Form.FormElements27.FormElement import (  # type: ignore[import-untyped]
    FormItemTypes,
)
from v8unpack.MetaDataObject.Form.FormElements27.Panel import (  # type: ignore[import-untyped]
    Panel,
)

from .native_locales import localized_text, serialized_text

_KINDS = {
    FormItemTypes.Panel.value: "panel",
    FormItemTypes.Field.value: "field",
    FormItemTypes.Label.value: "label",
    FormItemTypes.Group.value: "group",
}
_DescribeProperties = Callable[[dict[str, Any], list, str], None]


def _counted(records: list, path: str) -> list:
    if not records or str(records[0]) != str(len(records) - 1):
        raise ValueError(f"{path}: child count does not match inline records")
    return records[1:]


def _caption(raw: list) -> dict[str, str] | str:
    if str(raw[0]) != "1" or str(raw[1]) != str(len(raw) - 2):
        raise ValueError("invalid localized caption record")
    return {serialized_text(lang): serialized_text(text) for lang, text in raw[2:]} or ""


def _flag(value: str | int, path: str) -> bool:
    if str(value) not in {"0", "1"}:
        raise ValueError(f"{path}: expected a 0 or 1 flag")
    return str(value) == "1"


def _placement(raw: list, path: str) -> dict[str, Any]:
    if len(raw) != 15 or str(raw[0]) != "3":
        raise ValueError(f"{path}: expected a version 3 spreadsheet placement")
    start = [int(value) for value in raw[1:5]]
    end = [int(value) for value in raw[5:9]]
    if min(*start[:2], *end[:2]) < 0:
        raise ValueError(f"{path}: cell row and column must be nonnegative")
    return {
        "start": start, "end": end,
        "embeddedInCell": _flag(raw[9], path), "visible": _flag(raw[10], path),
        "parameters": [int(value) for value in raw[11:15]],
    }


def _panel_pages(raw: list, path: str) -> tuple[list[dict[str, Any]], list[int]]:
    style = raw[2][1]
    offset = Panel.pages_offset(style)
    page_section = style[offset]
    if str(page_section[0]) != "1":
        raise ValueError(f"{path}: expected a version 1 panel page collection")
    pages: list[dict[str, Any]] = []
    for page in _counted(page_section[1:], path):
        declaration: dict[str, Any] = {
            "name": serialized_text(page[6]), "title": _caption(page[1]),
            "visible": _flag(page[4], path), "controls": [],
        }
        if not _flag(page[5], path):
            declaration["enabled"] = False
        pages.append(declaration)
    edges = style[offset + 4:]
    count = int(edges[0])
    if not pages or count < 4 * len(pages) or len(edges) <= count:
        raise ValueError(f"{path}: incomplete panel page geometry")
    # Saby associates any additional edge records with the first page.
    extra_edges = count - 4 * len(pages)
    sizes = set()
    for index in range(len(pages)):
        start = 1 + 4 * index + (extra_edges if index else 0)
        left, top, right, bottom = edges[start:start + 4]
        if [str(edge[4]) for edge in (left, top, right, bottom)] != ["1", "2", "3", "4"]:
            raise ValueError(f"{path}: unsupported panel page edges")
        sizes.add((int(right[1]), int(bottom[1])))
    if len(sizes) != 1:
        raise ValueError(f"{path}: pages have different sizes")
    size = list(sizes.pop())
    if min(size) < 0:
        raise ValueError(f"{path}: panel page size must be nonnegative")
    return pages, size


def transfer_sheet_controls(
    records: list, path: str, describe_properties: _DescribeProperties,
) -> list[dict[str, Any]]:
    """Read the counted inline child list retained in Saby's TableField raw record.

    Preserve structure and placement for panels, labels, groups and fields.
    The caller resolves form-specific properties such as field bindings and
    event handlers. Label and group captions use the Russian text, as
    required by their declaration fields. The callback runs in generator order and
    may add those properties to the declaration.
    """

    def describe(raw: list, parent: str, *, on_sheet: bool) -> dict[str, Any]:
        kind = _KINDS.get(raw[0].lower())
        if kind is None:
            raise ValueError(f"{parent}: unsupported control type {raw[0]}")
        name = serialized_text(raw[-2][1])
        location = f"{parent}/{name}"
        control: dict[str, Any] = {"kind": kind, "name": name}
        placement = raw[-3]
        if on_sheet:
            control["placement"] = _placement(placement, location)
        else:
            if len(placement) < 13 or str(placement[0]) != "8":
                raise ValueError(f"{location}: expected a version 8 panel placement")
            control["rect"] = [int(value) for value in placement[1:5]]
            control["visible"] = _flag(placement[5], location)
        if kind in {"label", "group"}:
            control["title"] = localized_text(raw[2][1][2])
        describe_properties(control, raw, location)
        children = _counted(raw[-1], location)
        if kind == "panel":
            pages, size = _panel_pages(raw, location)
            control["pages"] = pages
            if on_sheet:
                control["pageSize"] = size
            by_page: list[list] = [[] for _ in pages]
            for child in children:
                index = int(child[-3][-5])
                if not 0 <= index < len(pages):
                    raise ValueError(f"{location}: child page index {index} is out of range")
                by_page[index].append(child)
            for page, page_children in zip(pages, by_page):
                page_path = f"{location}/{page['name']}" if page["name"] else location
                page["controls"] = [describe(child, page_path, on_sheet=False) for child in page_children]
        elif children:
            raise ValueError(f"{location}: unsupported children of {kind}")
        return control

    return [describe(raw, path, on_sheet=True) for raw in _counted(records, path)]
