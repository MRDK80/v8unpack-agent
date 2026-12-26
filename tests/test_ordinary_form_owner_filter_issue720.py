"""Owner selection of an independent ordinary catalog list."""

from pathlib import Path

import pytest

from examples.ordinary_form_generator.description import Control, Description, Page
from examples.ordinary_form_generator.owner_filters import module_with_owner_filters
from examples.ordinary_form_generator.type_patterns import ValueType


def _description(module: str, owner_filter: str = "Объект") -> Description:
    table = Control("Ответы", "table", (0, 0, 100, 100), owner_filter=owner_filter)
    owner_type = ValueType("reference", reference="ChartOfCharacteristicTypesObject.Вопрос")
    return Description("Вопрос", 200, 200, {"Объект": (owner_type,)},
                       (Page("Основная", "Основная", (table,)),), module)


def test_owner_filter_handler_precedes_module_statements_and_subscribes_to_reference():
    source = "Перем Флаг;\n// @OwnerFilters\nПроцедура Другая()\nКонецПроцедуры\nФлаг = Истина;\n"
    module = module_with_owner_filters(_description(source), source)
    assert module.index("Процедура ApplyDeclaredOwnerFilters") < module.index("Флаг = Истина")
    assert 'Тип("ПланВидовХарактеристикОбъект.Вопрос")' in module
    assert 'ЭлементыФормы["Ответы"].Значение.Отбор.Владелец.Установить(Объект.Ссылка);' in module
    assert module.endswith(
        'ПодключитьОбработчикИзмененияДанных("Объект.Ссылка", "ApplyDeclaredOwnerFilters", Ложь);\n'
    )


def test_owner_filter_requires_module_position():
    source = "Процедура Другая()\nКонецПроцедуры\n"
    with pytest.raises(ValueError, match="@OwnerFilters"):
        module_with_owner_filters(_description(source), source)


def test_owner_filter_requires_catalog_list(tmp_path: Path):
    # A value table has no catalog owner selection.
    from examples.ordinary_form_generator.description import load_description

    description = tmp_path / "form.json"
    description.write_text('''{"version":1,"title":"Test","size":[200,100],
      "attributes":[{"name":"Rows","type":"valueTable"}],
      "pages":[{"name":"Page","title":"Page","controls":[
        {"kind":"table","name":"Table","rect":[0,0,100,80],
         "attribute":"Rows","ownerFilter":"Missing"}]}],"module":"form.bsl"}''')
    (tmp_path / "form.bsl").write_text("// @OwnerFilters\n")
    with pytest.raises(ValueError, match="ownerFilter: expected a CatalogList table"):
        load_description(description)
