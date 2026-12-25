"""Initialize the declared primary object before the ordinary form opens."""

import re
from dataclasses import replace

from .description import Description

_FACTORIES = {
    "document": ("DocumentObject.", "Документы", "СоздатьДокумент", "Документ не выбран"),
    "catalogElement": ("CatalogObject.", "Справочники", "СоздатьЭлемент", "Элемент не выбран"),
    "catalogGroup": ("CatalogObject.", "Справочники", "СоздатьГруппу", "Элемент не выбран"),
    "exchangePlanNode": ("ExchangePlanObject.", "ПланыОбмена", "СоздатьУзел", "Объект не выбран"),
    "task": ("TaskObject.", "Задачи", "СоздатьЗадачу", "Задача не выбрана"),
}
_HANDLER = "ИнициализироватьОсновнойОбъектПриОткрытии"
_FACTORY_HANDLER = "СоздатьОсновнойОбъектДляФормы"
_ROUTINE = re.compile(r"^[ \t]*(?:Процедура|Функция|Procedure|Function)\s+", re.MULTILINE | re.IGNORECASE)


def with_main_object_context(description: Description, module: str) -> tuple[Description, str]:
    """Seed a missing primary object, keeping a supplied one and the original action."""
    creation = description.main_object_creation
    if creation is None:
        return description, module

    primary = description.main_attribute
    assert primary is not None
    _, _, _, missing_context = _FACTORIES[creation]
    before_open = next((name for event, name in description.events if event == "onBeforeOpen"), None)
    occupied = {word.casefold() for word in re.findall(r"\w+", module)}
    occupied.update(name.casefold() for _, name in description.events)
    handler = _HANDLER
    suffix = 2
    while handler.casefold() in occupied:
        handler = f"{_HANDLER}{suffix}"
        suffix += 1

    newline = "\r\n" if "\r\n" in module else "\n"
    factory_call = f"{description.service_attribute}.{_FACTORY_HANDLER}()"
    lines = [
        f"Процедура {handler}(Отказ, СтандартнаяОбработка)",
        f"    Если ТипЗнч({primary}) = Тип(\"Неопределено\") Тогда",
        f"        {primary} = {factory_call};",
        f"    ИначеЕсли Не ЗначениеЗаполнено({primary}.Ссылка) Тогда",
        "        Попытка",
        "            КонтекстНовогоОбъекта = ЭтоНовый();",
        "        Исключение",
    ]
    # An opted-in form can report a failed context probe in any client language.
    # The factory and the original handler run outside the probe's try block.
    if not description.main_object_creation_on_context_error:
        lines += [
            f'            Если Найти(ОписаниеОшибки(), "{missing_context}") = 0 Тогда',
            "                ВызватьИсключение;",
            "            КонецЕсли;",
        ]
    lines += [
        f"            {primary} = {factory_call};",
        "        КонецПопытки;",
        "    КонецЕсли;",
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
        lines.append(f"    {before_open}({arguments});")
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


def factory_object_module(description: Description) -> str | None:
    """Place the manager call outside the form's merged owner scope."""
    creation = description.main_object_creation
    if creation is None:
        return None
    primary = description.main_attribute
    assert primary is not None
    prefix, manager, factory, _ = _FACTORIES[creation]
    owner = description.attributes[primary][0].reference.removeprefix(prefix)
    return (
        f"Функция {_FACTORY_HANDLER}() Экспорт\n"
        f"    Возврат {manager}.{owner}.{factory}();\n"
        "КонецФункции\n"
    )
