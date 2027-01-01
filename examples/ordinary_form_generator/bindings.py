"""Resolve nested ordinary-form data paths without depending on control or property IDs."""

from dataclasses import dataclass
from typing import Any
from uuid import UUID
from xml.etree import ElementTree

from .generated_types import MetadataExport, UnknownGeneratedType
from .report_builder import (
    REPORT_BUILDER_FILTER_UUID,
    REPORT_BUILDER_PROPERTIES,
    REPORT_BUILDER_UUID,
)
from .settings_composer import (
    REPORT_COMPOSER_MEMBER,
    REPORT_FILTER_PATH,
    REPORT_SETTINGS_TYPES,
    SETTINGS_COMPOSER_DIRECT_PATHS,
    SETTINGS_COMPOSER_ROW_PATHS,
)
from .type_patterns import (
    CONSTANTS_SET_UUID,
    SETTINGS_COMPOSER_STRUCTURE_UUID,
    SETTINGS_COMPOSER_UUID,
    Domain,
    UnsupportedMetadataType,
    ValueType,
    parse_domain,
    xml_type,
)

_SELECTION_ITEM_UUID = "3bffcd36-90c6-4cac-958f-ee9b65288c98"


@dataclass(frozen=True)
class Binding:
    root: str | None
    current_row: str | None
    segments: tuple[tuple[str, ...], ...]
    domain: Domain | None
    parents: tuple[tuple[str, ...], ...]
    report_filter: bool = False

    def wire(self, attributes: dict[str, str], tables: dict[str, str]) -> list:
        if self.current_row is not None:
            prefix = [["-2"], [tables[self.current_row.casefold()]], ["0"]]
        else:
            assert self.root is not None
            prefix = [[attributes[self.root]]]
        parts = prefix + [list(segment) for segment in self.segments]
        return [len(parts), *parts]


def _uuid(value, path: str) -> str:
    if isinstance(value, str):
        try:
            return str(UUID(value))
        except ValueError:
            pass
    raise ValueError(f"{path}: expected a metadata UUID")


def _member_type(node: ElementTree.Element, export: MetadataExport, path: str) -> Domain | None:
    if node.tag.split("}")[-1] == "TabularSection":
        for decl in node.findall("./{*}InternalInfo/{*}GeneratedType"):
            if decl.get("category") == "TabularSection":
                return parse_domain({"kind": "reference", "name": decl.get("name")}, export, path)
    type_node = node.find("./{*}Properties/{*}Type")
    if type_node is None:
        return None
    if len(type_node) == 0 and not (type_node.text or "").strip():
        return ()
    names = export.type_names(type_node)
    if not names:
        raise ValueError(f"{path}: unsupported metadata type description")
    try:
        return tuple(xml_type(type_node, name, export, path) for name in names)
    except (UnknownGeneratedType, UnsupportedMetadataType):
        return None
    except KeyError as error:
        raise ValueError(f"{path}: unsupported metadata qualifier {error}") from error


def _member(node: ElementTree.Element, member: str, path: str) -> ElementTree.Element:
    for name in member.split("."):
        found = [child for child in node.findall("./{*}ChildObjects/*")
                 if child.findtext("./{*}Properties/{*}Name", "").casefold() == name.casefold()]
        if len(found) != 1:
            raise ValueError(f"{path}: unknown or ambiguous metadata member {member!r}")
        node = found[0]
    return node


# Selectors below are scoped to a metadata class. Other standard properties
# can use their native integer selector and an explicit terminal domain.
_STANDARD = {
    "CatalogObject": {"Code": -2, "Description": -3, "Parent": -4},
    "DocumentObject": {"Number": -2, "Date": -3},
    "BusinessProcessObject": {"Number": -2, "Date": -3},
    "InformationRegisterRecordManager": {"Period": -2},
}


def _standard_domain(name: str, node: ElementTree.Element, owner: str, export: MetadataExport, path: str):
    props = node.find("{*}Properties")
    if props is None:
        return None
    if name == "Parent":
        return parse_domain({"kind": "reference", "name": "CatalogRef." + owner.split(".", 1)[1]}, export, path)
    if name in {"Date", "Period"}:
        return (ValueType("date"),)
    length = props.findtext("{*}" + name + "Length")
    if length is None:
        return None
    size = int(length)
    if name == "Description":
        return (ValueType("string", (size, 1)) if size else ValueType("string"),)
    category = props.findtext("{*}" + name + "Type")
    if category == "Number":
        return (ValueType("number", (size, 0, 1)),)
    if category == "String":
        variable = props.findtext("{*}" + name + "AllowedLength") == "Variable"
        return (ValueType("string", (size, int(variable))) if size else ValueType("string"),)
    return None


def _step(step, domain: Domain | None, export: MetadataExport | None, path: str):
    if type(step) is int:
        if step == 0 and domain == (ValueType("platform", (SETTINGS_COMPOSER_UUID,)),):
            return ("0",), (ValueType("platform", (SETTINGS_COMPOSER_STRUCTURE_UUID,)),)
        return (str(step),), None
    if domain == (ValueType("platform", (CONSTANTS_SET_UUID,)),):
        if isinstance(step, str) and step.isidentifier():
            if export is None:
                raise ValueError(f"{path}: a named constant requires --metadata-root")
            constant = export.constant(step, path)
            if constant is None:
                raise ValueError(f"{path}: unknown constant {step!r}")
            return ("0", _uuid(constant.get("uuid"), path)), _member_type(constant, export, path)
        if isinstance(step, dict) and step.keys() == {"uuid"}:
            uid = _uuid(step["uuid"], path)
            constant = export.constant(uid, path) if export is not None else None
            return ("0", uid), _member_type(constant, export, path) if constant is not None and export is not None else None
        raise ValueError(f"{path}: expected a constant name or UUID")
    if isinstance(step, str) and domain == (ValueType("platform", (REPORT_BUILDER_UUID,)),):
        collection = REPORT_BUILDER_PROPERTIES.get(step.casefold())
        if collection is None:
            raise ValueError(f"{path}: unknown report builder collection {step!r}")
        selector, type_id = collection
        return (str(selector),), (ValueType("platform", (type_id,)),)
    owner = None
    type_name = ""
    if domain and len(domain) == 1 and domain[0].reference and export:
        type_name = domain[0].reference
        owner = export.type_owner(type_name, str(domain[0].qualifiers[0]))
    type_parts = type_name.split(".")
    section = None
    if len(type_parts) == 3 and type_parts[0].endswith(("TabularSection", "TabularSectionRow")):
        section = type_parts[2]
    if isinstance(step, dict) and step.keys() == {"uuid"}:
        uid = _uuid(step["uuid"], path)
        if type_name.startswith("ReportObject.") and uid == REPORT_COMPOSER_MEMBER:
            return ("0", uid), (ValueType("platform", (SETTINGS_COMPOSER_UUID,)),)
        if owner and export:
            container = export.owner_object(owner, path)
            if section:
                container = _member(container, section, path)
            for child in container.findall("./{*}ChildObjects/*"):
                if child.get("uuid", "").lower() == uid:
                    return ("0", uid), _member_type(child, export, path)
        return ("0", uid), None
    if isinstance(step, str):
        member = step
        if not owner:
            raise ValueError(f"{path}: a named member needs an unambiguous owner and --metadata-root")
        if section:
            member = section + "." + member
    elif isinstance(step, dict) and step.keys() == {"owner", "member"}:
        if owner and step["owner"] != owner:
            raise ValueError(f"{path}: member owner does not match {owner!r}")
        owner, member = step["owner"], step["member"]
        if type_name and export and domain and export.type_id(type_name, owner, path) != domain[0].qualifiers[0]:
            raise ValueError(f"{path}: member owner does not declare the property context")
        if section and isinstance(member, str):
            if "." not in member:
                member = section + "." + member
            elif member.partition(".")[0].casefold() != section.casefold():
                raise ValueError(f"{path}: member does not belong to tabular section {section!r}")
    else:
        raise ValueError(f"{path}: expected a metadata member, UUID or integer selector")
    if not isinstance(member, str) or not all(n.isidentifier() for n in member.split(".")):
        raise ValueError(f"{path}: invalid metadata member")
    if not export:
        raise ValueError(f"{path}: a named member requires --metadata-root")
    node = export.owner_object(owner, path)
    for standard, selector in _STANDARD.get(type_parts[0], {}).items():
        if standard.casefold() == member.casefold():
            return (str(selector),), _standard_domain(standard, node, owner, export, path)
    child = _member(node, member, path)
    return ("0", _uuid(child.get("uuid"), path)), _member_type(child, export, path)


ACCOUNTING_SUBCONTO_SELECTORS = {
    "debit": "1ab44b24-3315-40a9-b495-f1f1227ac205",
    "credit": "f77758c9-9fcd-490f-9bbd-1e446541f536",
}


def _accounting_subconto(index, side: str, register: ElementTree.Element,
                        export: MetadataExport, path: str) -> tuple[str, str]:
    if type(index) is not int or index not in (1, 2, 3):
        raise ValueError(f"{path}.subconto: expected a supported index 1, 2 or 3")
    chart_name = register.findtext("./{*}Properties/{*}ChartOfAccounts")
    if not chart_name or not chart_name.startswith("ChartOfAccounts."):
        raise ValueError(f"{path}.subconto: requires a chart of accounts")
    chart = export.owner_object(chart_name, path)
    maximum = chart.findtext("./{*}Properties/{*}MaxExtDimensionCount", "")
    if (not maximum.isdecimal() or index > int(maximum)
            or not chart.findtext("./{*}Properties/{*}ExtDimensionTypes")):
        raise ValueError(f"{path}.subconto: the chart does not declare this position")
    return str(index - 1), ACCOUNTING_SUBCONTO_SELECTORS[side]


def resolve_column_member(value, domain: Domain, export: MetadataExport | None,
                          path: str) -> tuple[tuple[str, ...], Domain | None]:
    """Resolve a single member of the table's row type or an explicit selector."""
    if not isinstance(value, dict) or value.keys() not in ({"member", "side"}, {"subconto", "side"}):
        return _step(value, domain, export, path)
    side = value["side"]
    if not isinstance(side, str) or side not in ("debit", "credit"):
        raise ValueError(f"{path}.side: expected debit or credit")
    if len(domain) != 1 or not domain[0].reference.startswith("AccountingRegisterList.") or export is None:
        raise ValueError(f"{path}: an accounting side requires AccountingRegisterList and --metadata-root")
    row_type = domain[0]
    owner = export.type_owner(row_type.reference, str(row_type.qualifiers[0]))
    if owner is None:
        raise ValueError(f"{path}: the accounting register owner is ambiguous")
    register = export.owner_object(owner, path)
    if register.findtext("./{*}Properties/{*}Correspondence") != "true":
        raise ValueError(f"{path}: the accounting register must support correspondence")
    if "subconto" in value:
        return _accounting_subconto(value["subconto"], side, register, export, path), None
    member = value["member"]
    if not isinstance(member, str) or not member.isidentifier():
        raise ValueError(f"{path}.member: expected a dimension or resource name")
    field = _member(register, member, path)
    if (field.tag.split("}")[-1] not in {"Dimension", "Resource"}
            or field.findtext("./{*}Properties/{*}Balance") != "false"):
        raise ValueError(f"{path}.member: expected a non-balance dimension or resource")
    return ("2" if side == "debit" else "3", _uuid(field.get("uuid"), path)), _member_type(field, export, path)


class BindingResolver:
    def __init__(self, attributes: dict[str, Domain], export: MetadataExport | None, pages):
        self.attributes = attributes
        self.export = export
        self.tables: dict[str, tuple[object, str, str]] = {}
        self._index_tables(pages, "description.pages")

    def _index_tables(self, pages, path: str):
        # Only index references here. The ordinary schema validator checks every page and control.
        if not isinstance(pages, list):
            return
        for i, page in enumerate(pages):
            if not isinstance(page, dict) or not isinstance(page.get("controls"), list):
                continue
            self._index_controls(page["controls"], f"{path}[{i}].controls")

    def _index_controls(self, controls: list, path: str):
        for j, control in enumerate(controls):
            if not isinstance(control, dict):
                continue
            location = f"{path}[{j}]"
            identifier = control.get("key", control.get("name"))
            if control.get("kind") == "table" and isinstance(identifier, str):
                source_key = next((key for key in ("provider", "providerType") if key in control), "attribute")
                self.tables[identifier.casefold()] = (
                    control.get(source_key), location + "." + source_key, source_key,
                )
            if control.get("kind") == "panel":
                self._index_tables(control.get("pages"), location + ".pages")
            if control.get("kind") == "tableField" and isinstance(control.get("controls"), list):
                self._index_controls(control["controls"], location + ".controls")

    def standalone_provider(self, value, path: str) -> Domain:
        if value == "settingsComposerStructure":
            return (ValueType("platform", (SETTINGS_COMPOSER_STRUCTURE_UUID,)),)
        if value in ("valueTable", "valueTree"):
            return parse_domain(value, self.export, path)
        if not isinstance(value, str) or not value.startswith(("CatalogList.", "AccountingRegisterList.")):
            raise ValueError(
                f"{path}: expected CatalogList.<Name>, valueTable, valueTree, "
                "settingsComposerStructure or AccountingRegisterList.<Name>"
            )
        return parse_domain({"kind": "reference", "name": value}, self.export, path)

    def resolve(self, value, path: str) -> Binding:
        return self._resolve(value, path, set())

    def transfer_native_widget(
        self, kind: str, root: str, root_id: str, wire: list, path: str,
    ) -> dict[str, Any] | None:
        """Recover confirmed nested bindings from ordinary-form wire records.

        The caller supplies the name and ID from the native root property.
        For an unrecognized path return None so the transfer can report its loss.
        """
        if self.export is None or kind not in {"checkBox", "listField"}:
            return None
        if len(wire) < 3 or wire[:2] != [str(len(wire) - 1), [root_id]]:
            return None
        domain = self.attributes.get(root, ())
        if len(domain) != 1:
            return None
        reference = domain[0].reference
        if kind == "checkBox":
            # CatalogList.Отбор.Владелец.Использование.
            if not reference.startswith("CatalogList.") or wire[2:] != [["-60001"], ["-5"], ["-3"]]:
                return None
            owner = self.export.type_owner(reference, str(domain[0].qualifiers[0]))
            if owner is None or not self.export.owner_object(owner, path).findall("./{*}Properties/{*}Owners/*"):
                return None
            return {
                "root": root, "path": [-60001, -5, -3], "type": "boolean",
                "parentTypeIds": [None, REPORT_BUILDER_FILTER_UUID, _SELECTION_ITEM_UUID],
            }
        if not reference.startswith("ReportObject.") or len(wire) != 3:
            return None
        member = wire[2]
        if not isinstance(member, list) or len(member) != 2 or member[0] != "0":
            return None
        declaration = {"root": root, "path": [{"uuid": member[1]}]}
        return declaration if self.resolve(declaration, path).domain is not None else None

    def _resolve(self, value, path: str, active: set[str]) -> Binding:
        if isinstance(value, str):
            name, *members = value.split(".")
            value = {"root": name, "path": members}
        if not isinstance(value, dict) or set(value) - {"root", "currentRow", "path", "type", "parentTypeIds"}:
            raise ValueError(f"{path}: invalid data binding")
        if ("root" in value) == ("currentRow" in value):
            raise ValueError(f"{path}: expected exactly one of root and currentRow")
        root = None
        current_row = None
        domain = None
        source_binding = None
        if "root" in value:
            raw = value["root"]
            if not isinstance(raw, str) or not raw.isidentifier():
                raise ValueError(f"{path}: expected an identifier")
            root = next((name for name in self.attributes if name.casefold() == raw.casefold()), None)
            if root is None:
                raise ValueError(f"{path}: undeclared attribute {raw!r}")
            domain = self.attributes[root]
        else:
            current_row = value["currentRow"]
            if not isinstance(current_row, str) or not current_row.isidentifier():
                raise ValueError(f"{path}.currentRow: expected a table control name")
            key = current_row.casefold()
            if key not in self.tables or key in active:
                raise ValueError(f"{path}.currentRow: expected a declared table control without a binding cycle")
            source, location, source_key = self.tables[key]
            if source_key == "provider":
                domain = self.standalone_provider(source, location)
            elif source_key == "providerType":
                domain = parse_domain(source, self.export, location)
            else:
                source_binding = self._resolve(source, location, active | {key})
                domain = source_binding.domain
        report_root = root is not None and domain is not None and len(domain) == 1 and (
            domain[0].reference.startswith("ReportObject.")
        )
        segments = value.get("path")
        if not isinstance(segments, list) or not segments and (current_row or "type" in value):
            raise ValueError(f"{path}.path: expected a nonempty member path")
        known_types: tuple[str, ...] = ()
        if (
            source_binding is not None
            and source_binding.root is not None
            and source_binding.segments == (("0",),)
            and source_binding.parents == ((SETTINGS_COMPOSER_UUID,),)
            and domain == (ValueType("platform", (SETTINGS_COMPOSER_STRUCTURE_UUID,)),)
            and all(type(step) is int for step in segments)
        ):
            known_types = SETTINGS_COMPOSER_ROW_PATHS.get(tuple(segments), ())
        elif (
            root is not None
            and domain == (ValueType("platform", (SETTINGS_COMPOSER_UUID,)),)
            and all(type(step) is int for step in segments)
        ):
            known_types = SETTINGS_COMPOSER_DIRECT_PATHS.get(tuple(segments), ())
        supplied = value.get("parentTypeIds", [None] * len(segments))
        if not isinstance(supplied, list) or len(supplied) != len(segments):
            raise ValueError(f"{path}.parentTypeIds: expected one entry per path segment")
        parents = []
        resolved: list[tuple[str, ...]] = []
        for index, step in enumerate(segments):
            context = tuple(str(atom[1]) for item in (domain or ()) if (atom := item.atom())[0] == '"#"')
            if supplied[index] is not None:
                uid = _uuid(supplied[index], f"{path}.parentTypeIds[{index}]")
                if domain and uid not in context:
                    raise ValueError(f"{path}.parentTypeIds[{index}]: does not match the property context")
                context = (uid,)
            if not context:
                raise ValueError(f"{path}.parentTypeIds[{index}]: specify the property's parent TypeId")
            parents.append(context)
            if len(context) == 1 and domain:
                domain = tuple(item for item in domain if item.atom()[1:2] == [context[0]])
            elif context == (CONSTANTS_SET_UUID,):
                domain = (ValueType("platform", (CONSTANTS_SET_UUID,)),)
            elif context == (REPORT_BUILDER_UUID,):
                domain = (ValueType("platform", (REPORT_BUILDER_UUID,)),)
            if known_types:
                selector = (str(step),)
                domain = (ValueType("platform", (known_types[index],)),)
            elif (report_root and tuple(resolved) == REPORT_FILTER_PATH[:2]
                  and type(step) is int and step in REPORT_SETTINGS_TYPES
                  and domain == (ValueType("platform", (SETTINGS_COMPOSER_STRUCTURE_UUID,)),)):
                selector = (str(step),)
                domain = (ValueType("platform", (REPORT_SETTINGS_TYPES[step],)),)
            else:
                selector, domain = _step(step, domain, self.export, f"{path}.path[{index}]")
            resolved.append(selector)
        if "type" in value:
            declared = parse_domain(value["type"], self.export, path + ".type")
            if domain is not None and set(domain) != set(declared):
                raise ValueError(f"{path}.type: does not match terminal metadata member")
            domain = declared
        resolved_path = tuple(resolved)
        report_filter = (
            (report_root and resolved_path == REPORT_FILTER_PATH)
            or (root is not None and bool(known_types) and resolved_path == REPORT_FILTER_PATH[1:])
        )
        return Binding(root, current_row, resolved_path, domain, tuple(parents), report_filter=report_filter)
