"""Ordinary table data providers for value tables and named metadata collections."""

from dataclasses import dataclass
from typing import Literal

from .report_builder import REPORT_BUILDER_PROVIDERS
from .settings_composer import SETTINGS_COMPOSER_ROW_PROVIDERS
from .type_patterns import SETTINGS_COMPOSER_STRUCTURE_UUID, Domain, wire_pattern

_DOCUMENT_LIST = ["8d9c2111-ed81-11d5-b9b6-0050bae0a95d", [2, [0], [3, 1, [0, 1]]]]
_CHART_TREE_LINK = "1fd7d9d4-0172-40e8-a7c6-b17e872d8c75"
EDIT_MODES = {"list": 0, "dialog": 1}
EDIT_MODE_SLOTS = {"InformationRegisterList": 1, "CatalogList": 2}
DIALOG_EDIT_COMMAND_SLOTS = {"InformationRegisterList": 3, "CatalogList": 7}
_PROVIDERS = {
    "valueList": ["1a8e49a1-4dad-4421-8145-6b379f9935c7", [2, ['"Pattern"'], 1]],
    "valueTree": ["9ab3fa70-d2e0-4e44-baac-730682272ed2", [4, 1, 1, [0]]],
    "valueTable": ["342cf854-134c-42bb-8af9-a2103d5d9723", [5, 0, 0, 1]],
    "AccumulationRegisterList": ["9b4b78c0-21ff-11d6-a3c7-0050bae0a776", [3, [1, 0], [3, 1, [0, 1]]]],
    "BusinessProcessList": ["109b0a45-5431-4266-be4a-5c8730d37331", [1, 1, 1, [0], [3, 1, [0, 1]]]],
    "CatalogList": ["99f52caa-7b96-4bd4-a649-aedbd230a555", [10, 0, 0, 1, 1, 2, 1, 0, [0], [1, 0]]],
    "ChartOfCharacteristicTypesList": [
        "1685b1cc-4969-4b26-a18f-606e51619e38", [1, 1, 0, 1, 1, 1, 1, 0, [0], [1, 0]],
    ],
    "ChartOfAccountsList": [
        "29740085-e60d-473b-9547-7cce00f1a9be", [2, 0, 1, 0, 1, 1, 0, [0], [3, 1]],
    ],
    "ChartOfCalculationTypesList": [
        "c6f12194-16b7-44bd-b89f-b20cbf809622", [2, 1, 0, [0], [1, 0], [3, 1]],
    ],
    "AccountingRegisterList": [
        "3d98de7a-e9b4-4676-b7b0-78bf54cea449", [1, [1, 0], [3, 1, [0, 1]]],
    ],
    "DocumentJournalList": _DOCUMENT_LIST,
    "DocumentList": _DOCUMENT_LIST,
    "EnumList": ["700565fa-6005-499e-864c-7fd1cbfb38db", [4, [1, 0], 0, [0, 0], [0, 1]]],
    "ExchangePlanList": ["ed6303ae-cf75-43a2-a6c9-eba5e30352a7", [1, 1, 0, [0], [1, 0], [3, 1]]],
    "FilterCriterionList": ["f3e3cfa1-1ae3-11d6-a3c7-0050bae0a776", [2, [1, 0]]],
    "InformationRegisterList": ["4b4bf134-a7d5-4277-bb6b-8b3a07fc1527", [5, 0, 0, 0, [1, 0]]],
    "AccountingRegisterRecordSet": ["63a08578-32d4-41fc-ae5b-89b36c2d1302", [2, 0, 1, [0, 1]]],
    "AccumulationRegisterRecordSet": ["ab2ec9e3-2af6-11d6-a3c7-0050bae0a776", [6, 0, 1, [0, 1]]],
    "InformationRegisterRecordSet": ["889101b1-b195-4125-88a8-4c7d6ed6d12b", [7, 0, 1, [0, 1]]],
    "TaskList": ["6438f3ff-436d-4690-a134-d62bf247035b", [3, 1, 1, [0], 0, [3, 1, [0, 1]], 0]],
    SETTINGS_COMPOSER_STRUCTURE_UUID: ["64bbd0e1-5ca6-4df7-aeb6-7a8e825ea9d1", [3, 1, 0]],
    **REPORT_BUILDER_PROVIDERS,
    **SETTINGS_COMPOSER_ROW_PROVIDERS,
}


@dataclass(frozen=True)
class CatalogTreeLink:
    control: str | None
    selector: int | None = None
    path: tuple[tuple[int, ...], ...] = ()

    def wire(self, identifiers: dict[str, str]) -> list:
        if self.selector is not None:
            assert self.control is not None
            target_id = int(identifiers[self.control.casefold()])
            return [1, "1fd7d9d4-0172-40e8-a7c6-b17e872d8c75", [1, target_id, self.selector]]
        return [0, "c866d8e7-76ff-4334-9d02-144f1efe5e1d", [2, len(self.path), *map(list, self.path)]]


def table_provider_family(domain: Domain) -> str:
    if len(domain) != 1:
        return ""
    item = domain[0]
    if item.kind == "platform":
        return str(item.qualifiers[0])
    return item.reference.partition(".")[0] if item.kind == "reference" else item.kind


def table_provider(domain: Domain, *, standalone: bool = False) -> list | None:
    family = table_provider_family(domain)
    if standalone and family == "AccountingRegisterList":
        return [_PROVIDERS[family][0], [1, [1, 0], [3, 1, [0, 0]]]]
    if family.endswith("TabularSection") or family == "ChartOfAccountsExtDimensionTypes":
        return ["51d1e122-c0f3-496f-901e-806df8206ba9", [2, 1, [0, 1]]]
    return _PROVIDERS.get(family)


def set_value_list_editor_type(raw: list, domain: Domain) -> None:
    """Set the editor pattern of the value list's standard Value column."""
    raw[2][3][1][1] = wire_pattern(domain)


def catalog_list(domain: Domain) -> bool:
    """Whether the table is bound to a catalog list."""
    return table_provider_family(domain) == "CatalogList"


def extend_catalog_list_provider(raw: list) -> None:
    """Use the verified format 12 record of a CatalogList provider."""
    body = raw[2][3][1]
    body[0] = 12
    body.extend(([3, 1], 0))


def set_catalog_hierarchical_view(raw: list, value: bool) -> None:
    """Set the stored HierarchicalView flag on a CatalogList provider."""
    raw[2][3][1][3] = int(value)


def supports_reorder_rows(domain: Domain) -> bool:
    return table_provider_family(domain) in {"valueList", "valueTree"}


def set_reorder_rows(raw: list, value: bool) -> None:
    """Set ChangeRowOrder for a value list or value tree table provider."""
    raw[2][3][1][2] = int(value)


def set_list_edit_mode(raw: list, family: str, value: int) -> None:
    """Set the editing method in the corresponding list provider slot."""
    raw[2][3][1][EDIT_MODE_SLOTS[family]] = value


def set_dialog_edit_command(raw: list, family: str, enabled: bool) -> None:
    """Allow the alternative edit command in an auto-filled command panel."""
    raw[2][3][1][DIALOG_EDIT_COMMAND_SLOTS[family]] = int(enabled)


def set_catalog_tree(raw: list, value: bool) -> None:
    """Set the Tree flag on a CatalogList table provider."""
    raw[2][3][1][1] = int(value)


def set_chart_tree(raw: list) -> None:
    """Use the verified characteristic-plan tree provider record."""
    raw[2][3][1] = [3, 1, 0, 1, 1, 1, 1, 0, [0], [1, 0], [3, 1], 0]


def set_chart_standalone_list(raw: list) -> None:
    """Use the verified standalone list record of a hierarchical characteristic plan."""
    raw[2][3][1] = [3, 0, 0, 1, 1, 2, 1, 0, [0], [1, 0], [3, 1], 1]


def set_chart_list_with_tree(raw: list, target_id: int, selector: int) -> None:
    """Link the main characteristic-plan list to its tree by control ID."""
    link = [0, _CHART_TREE_LINK, [1, target_id, selector]]
    if selector == 35:
        # Match the provider record of the questionnaire list and choice forms.
        raw[2][3][1] = [3, 0, 1, 1, 1, 2, 1, 0, [0], [1, 1, link], [3, 1], 0]
    else:
        raw[2][3][1] = [3, 0, 0, 1, 1, 2, 1, 0, [0], [1, 1, link], [3, 1], 1]


ColumnProvider = Literal["named", "valueList", "section", "list"]


def column_provider(domain: Domain) -> ColumnProvider:
    """Select the column record format for an already validated table provider."""
    family = table_provider_family(domain)
    if family in {"valueTable", "valueTree"}:
        return "named"
    if family == "valueList":
        return "valueList"
    if family == "InformationRegisterRecordSet" or family.endswith("TabularSection"):
        return "section"
    return "list"
