"""Initialize an ordinary CatalogList's owner selection when its object changes."""

import re

from examples.ordinary_form_hello.create_from_scratch import quoted

from .description import Description, walk_controls

_MARKER = "// @OwnerFilters"
_HANDLER = "ApplyDeclaredOwnerFilters"
_OBJECT_TYPES = {
    "CatalogObject": "СправочникОбъект",
    "ChartOfCharacteristicTypesObject": "ПланВидовХарактеристикОбъект",
}


def module_with_owner_filters(description: Description, module: str) -> str:
    """Place the handler before module statements and subscriptions after them."""
    controls = walk_controls(control for page in description.pages for control in page.controls)
    tables = [control for control in controls if control.owner_filter]
    if not tables:
        return module
    if module.splitlines().count(_MARKER) != 1:
        raise ValueError(f"description.module: expected a standalone {_MARKER!r} marker")
    if re.search(rf"\b(?:Процедура|Procedure|Функция|Function)\s+{_HANDLER}\s*\(",
                 module, re.IGNORECASE):
        raise ValueError(f"description.module: {_HANDLER} is reserved for owner filters")

    lines = [f"Процедура {_HANDLER}(Путь)"]
    sources: dict[str, str] = {}
    for table in tables:
        owner = next(name for name in description.attributes if name.casefold() == table.owner_filter.casefold())
        source = f"{owner}.Ссылка"
        sources[source.casefold()] = source
        kind, _, name = description.attributes[owner][0].reference.partition(".")
        bsl_type = f"{_OBJECT_TYPES[kind]}.{name}"
        lines.extend([
            f"    Если ТипЗнч({owner}) = Тип({quoted(bsl_type)}) Тогда",
            f"        ЭлементыФормы[{quoted(table.name)}].Значение.Отбор.Владелец.Установить({source});",
            "    КонецЕсли;",
        ])
    lines.append("КонецПроцедуры")
    procedure = "\n".join(lines)
    module = re.sub(rf"^{re.escape(_MARKER)}$", lambda _: procedure, module, flags=re.MULTILINE)
    if module and not module.endswith("\n"):
        module += "\n"
    for source in sources.values():
        module += f"ПодключитьОбработчикИзмененияДанных({quoted(source)}, {quoted(_HANDLER)}, Ложь);\n"
    return module
