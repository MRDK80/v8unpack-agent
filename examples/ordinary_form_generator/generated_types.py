"""Look up named Designer types, including declarations on nested metadata objects."""

from collections import defaultdict
from functools import cached_property
from itertools import chain
from pathlib import Path
from uuid import UUID
from xml.etree import ElementTree

_TYPE_PREFIXES = {
    "http://www.w3.org/2001/XMLSchema": "xs",
    "http://v8.1c.ru/8.1/data/core": "v8",
    "http://v8.1c.ru/8.1/data/enterprise": "enterprise",
    "http://v8.1c.ru/8.1/data/enterprise/current-config": "cfg",
    "http://v8.1c.ru/8.1/data-composition-system/settings": "dcsset",
}


def _qualified(value, path: str) -> str:
    if not isinstance(value, str) or not all(part.isidentifier() for part in value.split(".")):
        raise ValueError(f"{path}: expected a qualified metadata name")
    return value


class UnknownGeneratedType(ValueError):
    """No matching type is present in the specified metadata export."""


class MetadataExport:
    def __init__(self, root: Path):
        self.root = root
        self._objects: dict[str, ElementTree.Element] = {}
        self._type_names: dict[ElementTree.Element, str] = {}

    def _parse_owner(self, file: Path) -> ElementTree.Element:
        # ElementTree expands element names but leaves QName values as text.
        document = ElementTree.iterparse(file, events=("start-ns", "start", "end"))
        root: ElementTree.Element | None = None
        scope: list[dict[str, str]] = [{}]
        declarations: dict[str, str] = {}
        for event, node in document:
            if event == "start-ns":
                prefix, uri = node
                declarations[prefix] = uri
            elif event == "start":
                if len(scope) == 1:
                    root = node
                scope.append(scope[-1] | declarations if declarations else scope[-1])
                declarations.clear()
            else:
                namespaces = scope.pop()
                if node.tag.rsplit("}", 1)[-1] in {"Type", "TypeSet"}:
                    name = (node.text or "").strip()
                    prefix, colon, local = name.partition(":")
                    if colon and prefix in namespaces:
                        uri = namespaces[prefix]
                        canonical = _TYPE_PREFIXES.get(uri)
                        name = f"{canonical}:{local}" if canonical else f"{{{uri}}}{local}"
                    if name:
                        self._type_names[node] = name
        assert root is not None
        return root[0]

    def type_names(self, element: ElementTree.Element) -> list[str]:
        return [self._type_names[child] for child in element if child in self._type_names]

    @cached_property
    def _index(self) -> tuple[dict[str, set[tuple[str, str]]], dict[str, list[Path]], dict[str, list[str]]]:
        declarations: dict[str, set[tuple[str, str]]] = defaultdict(set)
        owners: dict[str, list[Path]] = defaultdict(list)
        constants: dict[str, list[str]] = defaultdict(list)
        if not self.root.is_dir():
            raise ValueError(f"--metadata-root: expected a directory, got {self.root}")
        for file in chain(sorted(self.root.glob("*.xml")), sorted(self.root.glob("*/*.xml"))):
            document = ElementTree.parse(file).getroot()
            if document.tag.split("}")[-1] != "MetaDataObject" or len(document) == 0:
                continue
            obj = document[0]
            name = obj.findtext("./{*}Properties/{*}Name")
            if not name:
                continue
            owner = f"{obj.tag.split('}')[-1]}.{name}"
            owners[owner].append(file)
            if owner.startswith("Constant."):
                constants[name.casefold()].append(owner)
                uid = obj.get("uuid", "").lower()
                if uid:
                    constants[uid].append(owner)
            for entry in obj.findall(".//{*}InternalInfo/{*}GeneratedType"):
                declared_name = entry.get("name")
                if declared_name:
                    declarations[declared_name].add((owner, entry.findtext("{*}TypeId", "")))
        return declarations, owners, constants

    def type_id(self, name, owner, path: str) -> str:
        name = _qualified(name, path)
        candidates = self._index[0].get(name, set())
        if owner is not None:
            owner = _qualified(owner, path + ".owner")
            candidates = {(declared_by, uid) for declared_by, uid in candidates if declared_by == owner}
        if not candidates:
            scope = f" in {owner!r}" if owner is not None else ""
            raise UnknownGeneratedType(f"{path}: no GeneratedType declaration for {name!r}{scope}")
        if len(candidates) != 1:
            declared_by = ", ".join(sorted({entry[0] for entry in candidates}))
            raise ValueError(f"{path}: ambiguous GeneratedType {name!r} in {declared_by}")
        _, uid = next(iter(candidates))
        try:
            return str(UUID(uid))
        except ValueError as error:
            raise ValueError(f"{path}: invalid or missing TypeId for {name!r}") from error

    def type_owner(self, name: str, uid: str) -> str | None:
        owners = {owner for owner, type_id in self._index[0].get(name, ()) if type_id.lower() == uid.lower()}
        return next(iter(owners)) if len(owners) == 1 else None

    def constant(self, selector: str, path: str) -> ElementTree.Element | None:
        owners = self._index[2].get(selector.casefold(), [])
        if len(owners) > 1:
            raise ValueError(f"{path}: ambiguous constant {selector!r}")
        return self.owner_object(owners[0], path) if owners else None

    def owner_object(self, owner, path: str) -> ElementTree.Element:
        owner = _qualified(owner, path)
        files = self._index[1].get(owner, [])
        if not files:
            raise ValueError(f"{path}: unknown metadata owner {owner!r}")
        if len(files) > 1:
            raise ValueError(f"{path}: ambiguous metadata owner {owner!r}")
        if owner not in self._objects:
            self._objects[owner] = self._parse_owner(files[0])
        return self._objects[owner]
