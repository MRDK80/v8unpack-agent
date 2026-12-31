"""Type patterns for the ordinary-form compiler and the local 1C metadata export."""

from dataclasses import dataclass
from pathlib import Path
from uuid import UUID
from xml.etree import ElementTree

from examples.ordinary_form_hello.create_from_scratch import quoted
from v8unpack_agent.platform_reference_types import (
    PLATFORM_REFERENCE_TYPES,
    PLATFORM_TYPES_WITHOUT_XDTO_NAME,
)

from .generated_types import MetadataExport
from .report_builder import REPORT_BUILDER_PROVIDERS, REPORT_BUILDER_UUID

_TYPES = {"string": "S", "number": "N", "date": "D", "boolean": "B", "null": "L", "reference": "#"}
_LENGTH = {"fixed": 0, "variable": 1}
_SIGN = {"any": 0, "nonnegative": 1}
_DATE = {"datetime": (), "date": ('"D"',), "time": ('"T"',)}
SORT_DIRECTION_UUID = "8acd280e-c29c-4543-8be7-7f78cad52c06"
CONSTANTS_SET_UUID = "dcfc3784-a14f-4786-ac7b-c82db5ba275f"
_PLATFORM_IDS = {name: uid for uid, name in PLATFORM_REFERENCE_TYPES.items()}
_PLATFORM_IDS.update({
    "ent:SortDirection": SORT_DIRECTION_UUID,
    "sortDirection": SORT_DIRECTION_UUID,
    "cfg:ConstantsSet": CONSTANTS_SET_UUID,
    "cfg:ReportBuilder": REPORT_BUILDER_UUID,
    "cfg:BusinessProcessRoutePointRef": "11e5f865-1501-40c6-b4d4-022095a296a5",
})
_PLATFORM_IDS["v8:TypeDescription"] = "f5c65050-3bbb-11d5-b988-0050bae0a95d"
_PLATFORM_IDS["typeDescription"] = _PLATFORM_IDS["v8:TypeDescription"]
SETTINGS_COMPOSER_UUID = _PLATFORM_IDS["dcsset:SettingsComposer"]
SETTINGS_COMPOSER_STRUCTURE_UUID = "3c72ff56-7e04-4385-bc03-92d4bd6c351c"
SETTINGS_COMPOSER_OUTPUT_PARAMETERS_UUID = "3300f132-2b00-4f2d-a0bc-a1495d02d706"
SETTINGS_COMPOSER_AVAILABLE_FIELDS_UUID = "9d9f5b23-a154-4b09-8a43-d8f7cbcff42e"
ACCOUNT_TYPE_UUID = "872f7198-7083-4e3e-b57e-a2a9802c769e"
CHARACTERISTIC_PLAN_REF_UUID = "99892482-ed55-4fb5-a7f7-20888820a758"
_KNOWN_PLATFORM_IDS = {
    *_PLATFORM_IDS.values(), *REPORT_BUILDER_PROVIDERS, *PLATFORM_TYPES_WITHOUT_XDTO_NAME,
    SETTINGS_COMPOSER_STRUCTURE_UUID,
    SETTINGS_COMPOSER_OUTPUT_PARAMETERS_UUID,
    SETTINGS_COMPOSER_AVAILABLE_FIELDS_UUID,
    ACCOUNT_TYPE_UUID,  # Accounting account kind (ВидСчета).
    CHARACTERISTIC_PLAN_REF_UUID,  # All characteristic type plan references.
    "5878e725-50de-4998-b589-3c56ea63e735",  # Chart type (ТипДиаграммы).
    "9cd510c7-abfc-11d4-9434-004095e12fc7",  # Color (Цвет).
    "0387f3a2-7df5-4804-948b-4580a51e4a15",  # Standard beginning date (СтандартнаяДатаНачала).
}
_COLLECTION_NAMES = {"valueTable": "v8:ValueTable", "valueList": "v8:ValueListType", "valueTree": "v8:ValueTree"}
VALUE_TABLE_UUID = _PLATFORM_IDS["v8:ValueTable"]
_SCREEN_COLUMN_TYPES = {
    "typeDescription": "f5c65050-3bbb-11d5-b988-0050bae0a95d",
    "entext:ReportBuilderDimensionType": "90d4887a-f541-490b-b51b-c8a00bb332de",
    "accumulationMovementType": "5a49abd5-936d-4f46-8499-9cb204efe378",
    "horizontalAlign": "43f9c095-40e8-441a-8fad-20a45798c71b",
    "accountingMovementType": "741ae838-6e42-4ac0-b6a4-17e5604b0669",
    "accountType": ACCOUNT_TYPE_UUID,
}
_SCREEN_COLUMN_TYPE_IDS = frozenset({
    *_SCREEN_COLUMN_TYPES.values(),
    "11e5f865-1501-40c6-b4d4-022095a296a5",  # All business process route-point reference types.
    "4652c4ec-1d1d-4af4-b835-e33fcb43af8c",  # Отбор
    "287c6d39-f32c-4cc3-b973-8a57caadc645",  # Область оформления
    "2f82c87b-0ca7-456d-b853-51bed6f08f90",  # Настройка оформления
    "aad92bb0-9ded-4842-994d-df04e4a3daa9",  # Поле построителя отчета
    "b1b064f3-ae38-49bf-8c6d-390c65fd94af",  # ВидСравнения
})



@dataclass(frozen=True)
class ValueType:
    kind: str
    qualifiers: tuple[int | str, ...] = ()
    reference: str = ""

    def atom(self) -> list:
        if self.kind in _COLLECTION_NAMES:
            return ['"#"', _PLATFORM_IDS[_COLLECTION_NAMES[self.kind]]]
        if self.kind == "platform":
            return ['"#"', *self.qualifiers]
        return [quoted(_TYPES[self.kind]), *self.qualifiers]


Domain = tuple[ValueType, ...]


def wire_pattern(domain: Domain) -> list:
    return ['"Pattern"', *(item.atom() for item in domain)]


MetadataRoot = Path | MetadataExport | None


def _reference(name, root: MetadataRoot, path: str, owner=None) -> ValueType:
    if root is None:
        raise ValueError(f"{path}: reference {name!r} requires --metadata-root")
    export = MetadataExport(root) if isinstance(root, Path) else root
    uid = export.type_id(name, owner, path)
    return ValueType("reference", (uid,), name)


def _platform(uid: str) -> ValueType:
    name = PLATFORM_REFERENCE_TYPES.get(uid)
    for kind, collection_name in _COLLECTION_NAMES.items():
        if name == collection_name:
            return ValueType(kind)
    return ValueType("platform", (uid,))


def _primitive(
    value, root: MetadataRoot, path: str, *, screen_column: bool, bound_metadata_column: bool,
) -> ValueType:
    if isinstance(value, str):
        if screen_column:
            if value == "null":
                return ValueType("null")
            if value in _SCREEN_COLUMN_TYPES:
                return _platform(_SCREEN_COLUMN_TYPES[value])
        if value in _PLATFORM_IDS:
            return _platform(_PLATFORM_IDS[value])
        if value in ("string", "number", "date", "boolean") or value in _COLLECTION_NAMES:
            return ValueType(value)
    elif isinstance(value, dict):
        if value.keys() == {"historicalTypeId"}:
            if not bound_metadata_column:
                raise ValueError(f"{path}.historicalTypeId: requires a verified metadata column binding")
            uid = value["historicalTypeId"]
            if isinstance(uid, str):
                try:
                    return ValueType("platform", (str(UUID(uid)),))
                except ValueError:
                    pass
            raise ValueError(f"{path}.historicalTypeId: expected a UUID")
        if value.keys() == {"typeId"}:
            uid = value["typeId"]
            if isinstance(uid, str):
                normalized = uid.lower()
                if normalized in _KNOWN_PLATFORM_IDS or (screen_column and normalized in _SCREEN_COLUMN_TYPE_IDS):
                    return _platform(normalized)
            raise ValueError(f"{path}.typeId: unknown platform type UUID {uid!r}")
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
        elif kind == "reference" and value.keys() in ({"kind", "name"}, {"kind", "name", "owner"}):
            if "owner" in value and value["owner"] is None:
                raise ValueError(f"{path}.owner: expected a qualified metadata name")
            return _reference(value["name"], root, path, value.get("owner"))
    raise ValueError(f"{path}: unsupported type or qualifiers {value!r}")


def parse_domain(
    value, root: MetadataRoot, path: str, *, screen_column: bool = False, bound_metadata_column: bool = False,
) -> Domain:
    variants = value if isinstance(value, list) else [value]
    types = tuple(
        _primitive(item, root, path, screen_column=screen_column, bound_metadata_column=bound_metadata_column)
        for item in variants
    )
    identities = {(item.kind, item.qualifiers if item.reference or item.kind == "platform" else ()) for item in types}
    if len(identities) != len(types):
        raise ValueError(f"{path}: repeated type alternative")
    if len(types) > 1 and any(item.kind == "valueTable" for item in types):
        raise ValueError(f"{path}: valueTable cannot be part of a union")
    return types


class UnsupportedMetadataType(ValueError):
    """The XML member exists, but its declared type is outside the compiler dictionary."""


def xml_type(element: ElementTree.Element, name: str, root: MetadataRoot, path: str) -> ValueType:
    if name in _PLATFORM_IDS:
        return _platform(_PLATFORM_IDS[name])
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
    raise UnsupportedMetadataType(f"{path}: unsupported metadata type {name!r}")


def owner_domain(owner, attribute, root: MetadataRoot, path: str) -> Domain:
    if root is None:
        raise ValueError(f"{path}: owner bindings require --metadata-root")
    if not isinstance(attribute, str) or not all(part.isidentifier() for part in attribute.split(".")):
        raise ValueError(f"{path}: expected an attribute name or TablePart.Attribute")
    names = attribute.split(".")
    if len(names) > 2:
        raise ValueError(f"{path}: expected an attribute name or TablePart.Attribute")
    export = MetadataExport(root) if isinstance(root, Path) else root
    obj = export.owner_object(owner, path)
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
        if len(atom) == 0 and not (atom.text or "").strip():
            return ()
        values = export.type_names(atom)
        if values:
            try:
                return tuple(xml_type(atom, value, export, path) for value in values)
            except KeyError as error:
                raise ValueError(f"{path}: unsupported metadata qualifier {error}") from error
    raise ValueError(f"{path}: no type for metadata attribute {attribute!r}")
