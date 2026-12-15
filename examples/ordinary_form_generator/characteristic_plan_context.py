"""Seed a new characteristic-plan owner during ordinary-form initialization."""

import re
from dataclasses import replace

from .description import Description

_PREFIX = "ChartOfCharacteristicTypesObject."
_FACTORY = "СоздатьОсновнойЭлементПланаДляФормы"
_BEFORE_OPEN = "СвязатьОсновнойЭлементПланаПередОткрытием"
_ROUTINE = re.compile(r"^[ \t]*(?:Процедура|Функция|Procedure|Function)\s+", re.MULTILINE | re.IGNORECASE)
_ROUTINE_END = re.compile(
    r"^[ \t]*(?:КонецПроцедуры|КонецФункции|EndProcedure|EndFunction)\b[^\r\n]*(?:\r?\n|$)",
    re.MULTILINE | re.IGNORECASE,
)
_CLOSING_DIRECTIVES = re.compile(
    r"(?:(?:[ \t]*(?://[^\r\n]*)?\r?\n)*"
    r"[ \t]*#[ \t]*(?:КонецЕсли|КонецОбласти|EndIf|EndRegion)\b[^\r\n]*(?:\r?\n|$))*",
    re.IGNORECASE,
)


def with_characteristic_plan_context(description: Description, module: str) -> tuple[Description, str, str | None]:
    """Use the metadata manager's default, preserving an already bound owner."""
    primary = description.main_attribute
    domain = description.attributes.get(primary) if primary is not None else None
    if domain is None or len(domain) != 1:
        return description, module, None
    value_type = domain[0]
    if value_type.kind != "reference" or not value_type.reference.startswith(_PREFIX):
        return description, module, None

    owner = value_type.reference.removeprefix(_PREFIX)
    if not owner.isidentifier():
        raise ValueError("description.mainAttribute: invalid characteristic-plan object type")
    occupied = {word.casefold() for word in re.findall(r"\w+", module)}
    occupied.update(name.casefold() for _, name in description.events)
    before_open = next((name for event, name in description.events if event == "onBeforeOpen"), None)
    handler = _BEFORE_OPEN
    suffix = 2
    while handler.casefold() in occupied:
        handler = f"{_BEFORE_OPEN}{suffix}"
        suffix += 1
    temporary = "КонтекстНовогоЭлементаПланаДляФормы"
    suffix = 2
    while temporary.casefold() in occupied:
        temporary = f"КонтекстНовогоЭлементаПланаДляФормы{suffix}"
        suffix += 1
    occupied.add(temporary.casefold())
    new_owner = "НовыйОсновнойЭлементПланаДляФормы"
    suffix = 2
    while new_owner.casefold() in occupied:
        new_owner = f"НовыйОсновнойЭлементПланаДляФормы{suffix}"
        suffix += 1

    newline = "\r\n" if "\r\n" in module else "\n"
    lines = [
        f"Если {primary}.ТипЗначения.Типы().Количество() = 0 Тогда",
        "    Попытка",
        f"        {temporary} = ЭтоНовый();",
        "    Исключение",
        '        Если Найти(ОписаниеОшибки(), "Элемент не выбран") = 0 Тогда',
        "            ВызватьИсключение;",
        "        КонецЕсли;",
        f"        {new_owner} = {description.service_attribute}.{_FACTORY}();",
        f"        Если {new_owner}.ТипЗначения.Типы().Количество() > 0 Тогда",
        f"            {primary} = {new_owner};",
        "        КонецЕсли;",
        "    КонецПопытки;",
        "КонецЕсли;",
    ]
    initializer = newline.join(lines) + newline
    last_routine_end = max((match.end() for match in _ROUTINE_END.finditer(module)), default=None)
    offset = len(module)
    if last_routine_end is not None:
        offset = last_routine_end
        closing_directives = _CLOSING_DIRECTIVES.match(module, offset)
        if closing_directives is not None:
            offset = closing_directives.end()
    if offset and not module[:offset].endswith(("\n", "\r")):
        initializer = newline + initializer
    module = module[:offset] + initializer + module[offset:]
    before_open_lines = [
        f"Процедура {handler}(Отказ, СтандартнаяОбработка)",
        f"    ЭтаФорма.{primary} = {primary};",
    ]
    if before_open is not None:
        signature = re.search(
            rf"^[ \t]*(?:Процедура|Procedure)\s+{re.escape(before_open)}\s*\(([^)]*)\)",
            module, re.MULTILINE | re.IGNORECASE,
        )
        parameters = 2 if signature is None else len([part for part in signature.group(1).split(",") if part.strip()])
        if parameters > 2:
            raise ValueError(f"description.events.onBeforeOpen: unsupported signature of {before_open}")
        arguments = ", ".join(("Отказ", "СтандартнаяОбработка")[:parameters])
        before_open_lines.append(f"    {before_open}({arguments});")
    before_open_lines.append("КонецПроцедуры")
    declaration = newline.join(before_open_lines) + newline + newline
    first_routine = _ROUTINE.search(module)
    offset = first_routine.start() if first_routine is not None else 0
    module = module[:offset] + declaration + module[offset:]
    events = tuple((event, handler if event == "onBeforeOpen" else name)
                   for event, name in description.events)
    if before_open is None:
        events += (("onBeforeOpen", handler),)
    description = replace(description, events=events)
    factory = (
        f"Функция {_FACTORY}() Экспорт\n"
        f"    Возврат ПланыВидовХарактеристик.{owner}.СоздатьЭлемент();\n"
        "КонецФункции\n"
    )
    return description, module, factory
