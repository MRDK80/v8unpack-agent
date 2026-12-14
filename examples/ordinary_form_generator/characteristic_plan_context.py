"""Seed a new characteristic-plan owner during ordinary-form initialization."""

import re

from .description import Description

_PREFIX = "ChartOfCharacteristicTypesObject."
_FACTORY = "СоздатьОсновнойЭлементПланаДляФормы"
_ROUTINE_END = re.compile(
    r"^[ \t]*(?:КонецПроцедуры|КонецФункции|EndProcedure|EndFunction)\b[^\r\n]*(?:\r?\n|$)",
    re.MULTILINE | re.IGNORECASE,
)
_CLOSING_DIRECTIVES = re.compile(
    r"(?:(?:[ \t]*(?://[^\r\n]*)?\r?\n)*"
    r"[ \t]*#[ \t]*(?:КонецЕсли|КонецОбласти|EndIf|EndRegion)\b[^\r\n]*(?:\r?\n|$))*",
    re.IGNORECASE,
)


def with_characteristic_plan_context(description: Description, module: str) -> tuple[str, str | None]:
    """Use the metadata manager's default, preserving an already bound owner."""
    primary = description.main_attribute
    domain = description.attributes.get(primary) if primary is not None else None
    if domain is None or len(domain) != 1:
        return module, None
    value_type = domain[0]
    if value_type.kind != "reference" or not value_type.reference.startswith(_PREFIX):
        return module, None

    owner = value_type.reference.removeprefix(_PREFIX)
    if not owner.isidentifier():
        raise ValueError("description.mainAttribute: invalid characteristic-plan object type")
    occupied = {word.casefold() for word in re.findall(r"\w+", module)}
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
    factory = (
        f"Функция {_FACTORY}() Экспорт\n"
        f"    Возврат ПланыВидовХарактеристик.{owner}.СоздатьЭлемент();\n"
        "КонецФункции\n"
    )
    return module, factory
