"""Type patterns for the ordinary-form compiler and the local 1C metadata export."""

from dataclasses import dataclass
from pathlib import Path
from uuid import UUID
from xml.etree import ElementTree

from examples.ordinary_form_hello.create_from_scratch import quoted

_TYPES = {"string": "S", "number": "N", "date": "D", "boolean": "B", "reference": "#"}
_LENGTH = {"fixed": 0, "variable": 1}
_SIGN = {"any": 0, "nonnegative": 1}
_DATE = {"datetime": (), "date": ('"D"',), "time": ('"T"',)}
_FOLDERS = {"CatalogRef": "Catalogs", "EnumRef": "Enums", "DocumentRef": "Documents"}
_OWNERS = {"Catalog": "Catalogs", "Document": "Documents"}
VALUE_TABLE_UUID = "acf6192e-81ca-46ef-93a6-5a6968b78663"


@dataclass(frozen=True)
class ValueType:
    kind: str
    qualifiers: tuple[int | str, ...] = ()
    reference: str = ""

    def atom(self) -> list:
        if self.kind == "valueTable":
            return ['"#"', VALUE_TABLE_UUID]
        return [quoted(_TYPES[self.kind]), *self.qualifiers]


Domain = tuple[ValueType, ...]


def wire_pattern(domain: Domain) -> list:
    return ['"Pattern"', *(item.atom() for item in domain)]


def _metadata_object(root: Path, folder: str, name: str) -> ElementTree.Element:
    path = root / folder / f"{name}.xml"
    element = next(iter(ElementTree.parse(path).getroot()), None)
    if element is None or element.findtext("./{*}Properties/{*}Name") != name:
        raise ValueError(f"{folder}/{name}.xml: unexpected metadata object")
    return element


def _named_path(value, folders: dict[str, str], path: str) -> tuple[str, str]:
    if not isinstance(value, str):
        raise TypeError(f"{path}: expected a qualified metadata name")
    category, dot, name = value.partition(".")
    if not dot or category not in folders or not name.isidentifier():
        raise ValueError(f"{path}: unsupported metadata name {value!r}")
    return folders[category], name


def _reference(name, root: Path | None, path: str) -> ValueType:
    folder, short_name = _named_path(name, _FOLDERS, path)
    if root is None:
        raise ValueError(f"{path}: reference {name!r} requires --metadata-root")
    obj = _metadata_object(root, folder, short_name)
    for entry in obj.findall("./{*}InternalInfo/{*}GeneratedType"):
        if entry.get("name") == name:
            uid = entry.findtext("{*}TypeId")
            if uid is not None:
                return ValueType("reference", (str(UUID(uid)),), name)
    raise ValueError(f"{path}: named reference {name!r} has no generated TypeId")


def _primitive(value, root: Path | None, path: str) -> ValueType:
    if isinstance(value, str):
        if value in ("string", "number", "date", "boolean", "valueTable"):
            return ValueType(value)
    elif isinstance(value, dict):
        kind = value.get("kind")
        if kind == "string" and value.keys() == {"kind", "length", "mode"}:
            length, mode = value["length"], value["mode"]
            if type(length) is int and length >= 0 and isinstance(mode, str) and mode in _LENGTH:
                return ValueType(kind, (length, _LENGTH[mode]))
        elif kind == "number" and value.keys() == {"kind", "digits", "fraction", "sign"}:
            digits, fraction, sign = value["digits"], value["fraction"], value["sign"]
            if (
                type(digits) is int and type(fraction) is int and 0 <= fraction <= digits
                and digits > 0 and isinstance(sign, str) and sign in _SIGN
            ):
                return ValueType(kind, (digits, fraction, _SIGN[sign]))
        elif kind == "date" and value.keys() == {"kind", "parts"}:
            parts = value["parts"]
            if isinstance(parts, str) and parts in _DATE:
                return ValueType(kind, _DATE[parts])
        elif kind == "reference" and value.keys() == {"kind", "name"}:
            return _reference(value["name"], root, path)
    raise ValueError(f"{path}: unsupported type or qualifiers {value!r}")


def parse_domain(value, root: Path | None, path: str) -> Domain:
    variants = value if isinstance(value, list) else [value]
    types = tuple(_primitive(item, root, path) for item in variants)
    if not types:
        raise ValueError(f"{path}: at least one type is required")
    identities = {(item.kind, item.reference) for item in types}
    if len(identities) != len(types):
        raise ValueError(f"{path}: repeated type alternative")
    if len(types) > 1 and any(item.kind == "valueTable" for item in types):
        raise ValueError(f"{path}: valueTable cannot be part of a union")
    return types


def _xml_type(element: ElementTree.Element, name: str, root: Path, path: str) -> ValueType:
    if name.startswith("cfg:"):
        return _reference(name.removeprefix("cfg:"), root, path)
    if name == "xs:boolean":
        return ValueType("boolean")
    if name == "xs:string":
        node = element.find("{*}StringQualifiers")
        if node is None:
            return ValueType("string")
        mode = {"Fixed": "fixed", "Variable": "variable"}[node.findtext("{*}AllowedLength", "")]
        return ValueType("string", (int(node.findtext("{*}Length", "")), _LENGTH[mode]))
    if name == "xs:decimal":
        node = element.find("{*}NumberQualifiers")
        if node is None:
            return ValueType("number")
        sign = {"Any": "any", "Nonnegative": "nonnegative"}[node.findtext("{*}AllowedSign", "")]
        digits = int(node.findtext("{*}Digits", ""))
        fraction = int(node.findtext("{*}FractionDigits", ""))
        return ValueType("number", (digits, fraction, _SIGN[sign]))
    if name == "xs:dateTime":
        parts = element.findtext("{*}DateQualifiers/{*}DateFractions", "DateTime").lower()
        return ValueType("date", _DATE[parts])
    raise ValueError(f"{path}: unsupported metadata type {name!r}")


def owner_domain(owner, attribute, root: Path | None, path: str) -> Domain:
    folder, owner_name = _named_path(owner, _OWNERS, path)
    if root is None:
        raise ValueError(f"{path}: owner bindings require --metadata-root")
    if not isinstance(attribute, str) or not all(part.isidentifier() for part in attribute.split(".")):
        raise ValueError(f"{path}: expected an attribute name or TablePart.Attribute")
    names = attribute.split(".")
    if len(names) > 2:
        raise ValueError(f"{path}: expected an attribute name or TablePart.Attribute")
    obj = _metadata_object(root, folder, owner_name)
    if len(names) == 2:
        section = next(
            (
                part for part in obj.findall("./{*}ChildObjects/{*}TabularSection")
                if part.findtext("./{*}Properties/{*}Name") == names[0]
            ),
            None,
        )
        if section is None:
            raise ValueError(f"{path}: unknown tabular section {names[0]!r}")
        obj = section
    for entry in obj.findall("./{*}ChildObjects/{*}Attribute/{*}Properties"):
        if entry.findtext("{*}Name") != names[-1]:
            continue
        atom = entry.find("{*}Type")
        if atom is None:
            break
        values = [tag.text for tag in atom.findall("{*}Type") if tag.text]
        if values:
            try:
                return tuple(_xml_type(atom, value, root, path) for value in values)
            except KeyError as error:
                raise ValueError(f"{path}: unsupported metadata qualifier {error}") from error
    raise ValueError(f"{path}: no type for metadata attribute {attribute!r}")
