"""Restore the initial order of a metadata list in an external ordinary form."""

import re
from dataclasses import replace

from .description import Description, walk_controls
from .generated_types import MetadataExport

_DEFAULT_FIELDS = {
    "DocumentList": "Дата",
    "TaskList": "Дата",
    "BusinessProcessList": "Дата",
    "DocumentJournalList": "Дата",
    "AccumulationRegisterList": "Период",
}
_PRESENTATION_OWNERS = {"CatalogList": "Catalog", "ExchangePlanList": "ExchangePlan"}
_HIERARCHICAL_CHART_LIST = "ChartOfCharacteristicTypesList"
_HANDLER = "ВосстановитьНачальныйПорядокСпискаПередОткрытием"
_ROUTINE = re.compile(r"^[ \t]*(?:Процедура|Функция|Procedure|Function)\s+", re.MULTILINE | re.IGNORECASE)


def _default_order(reference: str, export: MetadataExport | None) -> tuple[str, str] | None:
    if export is None:
        return None
    family, dot, name = reference.partition(".")
    if not dot or not name.isidentifier():
        return None
    if family in _DEFAULT_FIELDS:
        return _DEFAULT_FIELDS[family], "ascending"
    if family == _HIERARCHICAL_CHART_LIST:
        owner = export.owner_object(
            f"ChartOfCharacteristicTypes.{name}", "description.mainAttribute",
        )
        properties = owner.find("./{*}Properties")
        if properties is not None and (
            properties.findtext("./{*}Hierarchical") == "true"
            and properties.findtext("./{*}FoldersOnTop") == "true"
            and properties.findtext("./{*}DefaultPresentation") == "AsDescription"
        ):
            return "ЭтоГруппа, Наименование", "ascending"
        return None
    owner_family = _PRESENTATION_OWNERS.get(family)
    if owner_family is None:
        return None
    owner = export.owner_object(f"{owner_family}.{name}", "description.mainAttribute")
    presentation = owner.findtext("./{*}Properties/{*}DefaultPresentation")
    # AsCode and other variants need separate native evidence before inferring
    # their initial sort field.
    return ("Наименование", "ascending") if presentation == "AsDescription" else None


def with_list_order(
    description: Description, module: str, export: MetadataExport | None,
) -> tuple[Description, str]:
    """Set an empty list order at BeforeOpen, preserving the existing handler."""
    primary = description.main_attribute
    domain = description.attributes.get(primary) if primary is not None else None
    if domain is None or len(domain) != 1 or domain[0].kind != "reference":
        if description.initial_list_order_explicit and description.initial_list_order is not None:
            raise ValueError("description.initialListOrder: requires a metadata list main attribute")
        return description, module
    reference = domain[0].reference
    if not reference.partition(".")[0].endswith("List"):
        if description.initial_list_order_explicit and description.initial_list_order is not None:
            raise ValueError("description.initialListOrder: requires a metadata list main attribute")
        return description, module
    if not any(control.kind == "table" and control.attribute == primary
               for page in description.pages for control in walk_controls(page.controls)):
        if description.initial_list_order_explicit and description.initial_list_order is not None:
            raise ValueError("description.initialListOrder: requires a table bound to the main attribute")
        return description, module

    order = (description.initial_list_order if description.initial_list_order_explicit
             else _default_order(reference, export))
    if order is None:
        return description, module
    field, direction = order
    before_open = next((name for event, name in description.events if event == "onBeforeOpen"), None)
    occupied = {word.casefold() for word in re.findall(r"\w+", module)}
    occupied.update(name.casefold() for _, name in description.events)
    handler = _HANDLER
    suffix = 2
    while handler.casefold() in occupied:
        handler = f"{_HANDLER}{suffix}"
        suffix += 1
    lines = [f"Процедура {handler}(Отказ, СтандартнаяОбработка)"]
    if before_open is not None:
        signature = re.search(
            rf"^[ \t]*(?:Процедура|Procedure)\s+{re.escape(before_open)}\s*\(([^)]*)\)",
            module, re.MULTILINE | re.IGNORECASE,
        )
        parameters = 2 if signature is None else len([part for part in signature.group(1).split(",") if part.strip()])
        if parameters > 2:
            raise ValueError(f"description.events.onBeforeOpen: unsupported signature of {before_open}")
        arguments = ", ".join(("Отказ", "СтандартнаяОбработка")[:parameters])
        lines.append(f"    {before_open}({arguments});")
    order_text = field + (" Убыв" if direction == "descending" else "")
    lines.extend((
        f"    Если {primary}.Порядок.Количество() = 0 Тогда",
        f'        {primary}.Порядок.Установить("{order_text}");',
        "    КонецЕсли;",
        "КонецПроцедуры",
    ))
    newline = "\r\n" if "\r\n" in module else "\n"
    declaration = newline.join(lines) + newline + newline
    first_routine = _ROUTINE.search(module)
    offset = first_routine.start() if first_routine is not None else 0
    module = module[:offset] + declaration + module[offset:]
    events = tuple((event, handler if event == "onBeforeOpen" else name)
                   for event, name in description.events)
    if before_open is None:
        events += (("onBeforeOpen", handler),)
    return replace(description, events=events), module
