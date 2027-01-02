"""Emit initialization for ordinary tables backed by typed value tables."""

import re
from collections import Counter

from examples.ordinary_form_hello.create_from_scratch import quoted
from v8unpack_agent.platform_reference_types import PLATFORM_REFERENCE_TYPES

from .description import Control, Description, walk_controls
from .type_patterns import CONSTANTS_SET_UUID, SORT_DIRECTION_UUID, Domain

_PRIMITIVES = {"number": "Число", "string": "Строка", "date": "Дата", "boolean": "Булево"}
_PLATFORM_BSL = {
    CONSTANTS_SET_UUID: "КонстантыНабор",
    SORT_DIRECTION_UUID: "НаправлениеСортировки",
    "0dda99d9-ae9f-43d2-b7ac-44f3fb0d4059": "ПостроительОтчета",
    "v8:UUID": "УникальныйИдентификатор", "v8:StandardPeriod": "СтандартныйПериод",
    "v8:ValueStorage": "ХранилищеЗначения", "cfg:AnyIBRef": "ЛюбаяСсылка",
    "cfg:CatalogRef": "СправочникСсылка", "cfg:DocumentRef": "ДокументСсылка",
    "cfg:EnumRef": "ПеречислениеСсылка", "cfg:ExchangePlanRef": "ПланОбменаСсылка",
    "dcsset:SettingsComposer": "КомпоновщикНастроекКомпоновкиДанных",
    "enterprise:ComparisonType": "ПостроительОтчетаАнализаДанныхВидСравнения",
}
_REFERENCE_NAMES = {
    "CatalogRef": "СправочникСсылка",
    "EnumRef": "ПеречислениеСсылка",
    "DocumentRef": "ДокументСсылка",
}
_INITIALIZER = "InitializeDeclaredTables"
_MARKER = "// @DeclaredTables"


def _type_description(domain: Domain) -> str:
    names: list[str] = []
    qualifiers = ["", "", ""]
    for item in domain:
        kind = item.kind
        if kind == "reference":
            category, dot, name = item.reference.partition(".")
            names.append(f"{_REFERENCE_NAMES.get(category, category)}{dot}{name}")
        elif kind == "platform":
            uid = str(item.qualifiers[0])
            names.append(_PLATFORM_BSL[PLATFORM_REFERENCE_TYPES.get(uid, uid)])
        elif kind in ("valueList", "valueTree"):
            names.append("СписокЗначений" if kind == "valueList" else "ДеревоЗначений")
        else:
            names.append(_PRIMITIVES[kind])

        if kind == "number" and item.qualifiers:
            digits, fraction, sign = item.qualifiers
            bsl_sign = "Неотрицательный" if sign else "Любой"
            qualifiers[0] = f"Новый КвалификаторыЧисла({digits}, {fraction}, ДопустимыйЗнак.{bsl_sign})"
        elif kind == "string" and item.qualifiers:
            length, mode = item.qualifiers
            bsl_mode = "Переменная" if mode else "Фиксированная"
            qualifiers[1] = f"Новый КвалификаторыСтроки({length}, ДопустимаяДлина.{bsl_mode})"
        elif kind == "date" and item.qualifiers:
            parts = "Дата" if item.qualifiers == ('"D"',) else "Время"
            qualifiers[2] = f"Новый КвалификаторыДаты(ЧастиДаты.{parts})"

    while qualifiers and not qualifiers[-1]:
        qualifiers.pop()
    return "Новый ОписаниеТипов(" + ", ".join([quoted(",".join(names)), *qualifiers]) + ")"


def _change_action(column: str, handler: str) -> str:
    return (
        f'    {column}.ЭлементУправления.УстановитьДействие("ПриИзменении", '
        f"Новый Действие({quoted(handler)}));"
    )


def _screen_settings(control: Control, *, by_binding: bool) -> list[str]:
    if by_binding:
        name = quoted(control.name)
        binding = quoted(control.attribute)
        error = quoted(f"Table control {control.name} bound to {control.attribute} was not found")
        lines = [
            "    ТаблицаФормы = Неопределено;",
            "    Для Каждого КандидатТаблицы Из ЭлементыФормы Цикл",
            f"        Если НРег(КандидатТаблицы.Имя) = НРег({name})",
            '            И ТипЗнч(КандидатТаблицы) = Тип("ТабличноеПоле")',
            f"            И НРег(КандидатТаблицы.Данные) = НРег({binding}) Тогда",
            "            ТаблицаФормы = КандидатТаблицы;",
            "            Прервать;",
            "        КонецЕсли;",
            "    КонецЦикла;",
            "    Если ТаблицаФормы = Неопределено Тогда",
            f"        ВызватьИсключение {error};",
            "    КонецЕсли;",
        ]
    else:
        lines = [f"    ТаблицаФормы = ЭлементыФормы[{quoted(control.name)}];"]
    if control.read_only is None:
        lines.append("    ТаблицаФормы.ТолькоПросмотр = Ложь;")
    composition = "Ложь" if control.change_row_composition is False else "Истина"
    lines.append(f"    ТаблицаФормы.ИзменятьСоставСтрок = {composition};")
    if control.static_columns is not None:
        handlers = {col.name.casefold(): col.on_change for col in control.columns if col.on_change}
        for screen in control.static_columns:
            data = screen.selectors[0]
            if isinstance(data, str) and screen.editor_type is not None and not screen.read_only:
                handler = handlers.get(data.casefold())
                if handler and all(event != "onChange" for event, _ in screen.editor_events):
                    lines.append(_change_action(f"ТаблицаФормы.Колонки[{quoted(screen.name)}]", handler))
        return lines

    lines.append("    ТаблицаФормы.СоздатьКолонки();")
    if any(column.on_change or column.read_only for column in control.columns):
        # Before the ordinary form opens, CreateColumns can leave the collection empty.
        lines.extend([
            f"    Для Каждого КолонкаДанных Из {control.attribute}.Колонки Цикл",
            "        Если ТаблицаФормы.Колонки.Найти(КолонкаДанных.Имя) = Неопределено Тогда",
            "            ЭкраннаяКолонка = ТаблицаФормы.Колонки.Добавить(КолонкаДанных.Имя);",
            "            ЭкраннаяКолонка.Данные = КолонкаДанных.Имя;",
            "            ЭкраннаяКолонка.ТекстШапки = КолонкаДанных.Заголовок;",
            "            ЭкраннаяКолонка.ЭлементУправления.ТипЗначения = КолонкаДанных.ТипЗначения;",
            "        КонецЕсли;",
            "    КонецЦикла;",
        ])
    for col in control.columns:
        code = f"ТаблицаФормы.Колонки.{col.name}"
        if col.read_only:
            lines.append(f"    {code}.ТолькоПросмотр = Истина;")
        if col.on_change:
            lines.append(_change_action(code, col.on_change))
    return lines


def module_with_tables(description: Description) -> str:
    """Expand the initializer at the module position declared by its author."""
    controls = list(walk_controls(control for page in description.pages for control in page.controls))
    tables = [control for control in controls if control.columns]
    if not tables:
        return description.module
    names = Counter(control.name.casefold() for control in controls)
    direct_tables = Counter(
        (control.name.casefold(), control.attribute)
        for control in controls
        if control.kind == "table" and control.binding and not control.binding.segments
    )
    if re.search(rf"\b(?:Процедура|Procedure|Функция|Function)\s+{_INITIALIZER}\s*\(",
                 description.module, re.IGNORECASE):
        raise ValueError(f"description.module: {_INITIALIZER} is reserved for declared columns")

    if description.module.splitlines().count(_MARKER) != 1:
        raise ValueError(f"description.module: expected a standalone {_MARKER!r} marker")
    lines = [f"Процедура {_INITIALIZER}()"]
    initialized = set()
    for control in tables:
        if control.attribute in initialized:
            raise ValueError(f"Declared columns can initialize attribute {control.attribute!r} only once")
        initialized.add(control.attribute)
        attribute = control.attribute
        lines.extend([
            f'    Если ТипЗнч({attribute}) <> Тип("ТаблицаЗначений") Тогда',
            f"        {attribute} = Новый ТаблицаЗначений;",
            "    КонецЕсли;",
        ])
        for col in control.columns:
            args = [quoted(col.name), _type_description(col.type), quoted(col.title)]
            lines.extend([
                f"    Если {attribute}.Колонки.Найти({args[0]}) = Неопределено Тогда",
                f"        {attribute}.Колонки.Добавить({', '.join(args)});",
                "    КонецЕсли;",
            ])
        name = control.name.casefold()
        if direct_tables[name, attribute] > 1:
            raise ValueError(f"{control.identifier}.columns: repeated tables need distinct data attributes")
        lines.extend(_screen_settings(control, by_binding=names[name] > 1))
    initializer = "\n".join([*lines, "КонецПроцедуры"])
    return re.sub(rf"^{re.escape(_MARKER)}$", lambda _: initializer, description.module, flags=re.MULTILINE)
