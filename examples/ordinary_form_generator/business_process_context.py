"""Initialize an ordinary business-process form before its open lifecycle."""

import re
from dataclasses import replace

from .description import Description

_PREFIX = "BusinessProcessObject."
_HANDLER = "ИнициализироватьОсновнойБизнесПроцессПриОткрытии"
_ROUTINE = re.compile(r"^[ \t]*(?:Процедура|Функция|Procedure|Function)\s+", re.MULTILINE | re.IGNORECASE)


def with_business_process_context(description: Description, module: str) -> tuple[Description, str]:
    """Seed a missing primary object, keeping a supplied one and the original action."""
    primary = description.main_attribute
    domain = description.attributes.get(primary) if primary is not None else None
    if domain is None or len(domain) != 1:
        return description, module
    value_type = domain[0]
    if value_type.kind != "reference" or not value_type.reference.startswith(_PREFIX):
        return description, module

    owner = value_type.reference.removeprefix(_PREFIX)
    if not owner.isidentifier():
        raise ValueError("description.mainAttribute: invalid business-process object type")
    before_open = next((name for event, name in description.events if event == "onBeforeOpen"), None)
    occupied = {word.casefold() for word in re.findall(r"\w+", module)}
    occupied.update(name.casefold() for _, name in description.events)
    handler = _HANDLER
    suffix = 2
    while handler.casefold() in occupied:
        handler = f"{_HANDLER}{suffix}"
        suffix += 1

    newline = "\r\n" if "\r\n" in module else "\n"
    lines = [
        f"Процедура {handler}(Отказ, СтандартнаяОбработка)",
        f"    Если ТипЗнч({primary}) = Тип(\"Неопределено\") Тогда",
        f"        {primary} = БизнесПроцессы.{owner}.СоздатьБизнесПроцесс();",
        f"    ИначеЕсли Не ЗначениеЗаполнено({primary}.Ссылка) Тогда",
        "        Попытка",
        "            КонтекстНовогоОбъекта = ЭтоНовый();",
        "        Исключение",
        '            Если Найти(ОписаниеОшибки(), "Бизнес-процесс не выбран") = 0 Тогда',
        "                ВызватьИсключение;",
        "            КонецЕсли;",
        f"            {primary} = БизнесПроцессы.{owner}.СоздатьБизнесПроцесс();",
        "        КонецПопытки;",
        "    КонецЕсли;",
    ]
    if before_open is not None:
        lines.append(f"    {before_open}(Отказ, СтандартнаяОбработка);")
    lines.append("КонецПроцедуры")
    declaration = newline.join(lines) + newline + newline
    first_routine = _ROUTINE.search(module)
    if first_routine is None:
        module = declaration + module
    else:
        offset = first_routine.start()
        module = module[:offset] + declaration + module[offset:]
    events = tuple((event, handler if event == "onBeforeOpen" else name)
                   for event, name in description.events)
    if before_open is None:
        events += (("onBeforeOpen", handler),)
    return replace(description, events=events), module
