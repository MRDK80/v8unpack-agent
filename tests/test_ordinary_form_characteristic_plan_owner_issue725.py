"""A characteristic-plan owner receives the manager's initial type description."""

import json
from dataclasses import replace

import pytest

from examples.ordinary_form_generator.characteristic_plan_context import (
    with_characteristic_plan_context,
)
from examples.ordinary_form_generator.description import Description
from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.type_patterns import ValueType


def _description(reference: str, *, primary: str | None = "Item") -> Description:
    return Description(
        "Test", 180, 90, {"Item": (ValueType("reference", ("123",), reference),)}, (),
        "", primary, "Processor",
    )


def test_initializer_uses_manager_only_for_unbound_empty_plan_owner():
    source = ("Перем Marker;\n#Область Procedures\nПроцедура Existing()\nКонецПроцедуры\n"
              "#КонецОбласти\nMarker = 1;\n")
    description, module, factory = with_characteristic_plan_context(
        _description("ChartOfCharacteristicTypesObject.Demo"), source,
    )
    assert factory is not None
    assert "ПланыВидовХарактеристик.Demo.СоздатьЭлемент()" in factory
    assert module.index("#КонецОбласти") < module.index("Если Item.ТипЗначения") < module.index("Marker = 1;")
    assert "НовыйОсновнойЭлементПланаДляФормы = Processor.СоздатьОсновнойЭлементПланаДляФормы();" in module
    assert "Если НовыйОсновнойЭлементПланаДляФормы.ТипЗначения.Типы().Количество() > 0 Тогда" in module
    assert "Item = НовыйОсновнойЭлементПланаДляФормы;" in module
    assert 'Найти(ОписаниеОшибки(), "Элемент не выбран")' in module
    assert module.startswith("Перем Marker;\n#Область Procedures\n")
    assert "Процедура Existing()\nКонецПроцедуры\n" in module
    assert module.endswith("Marker = 1;\n")
    assert ("onBeforeOpen", "СвязатьОсновнойЭлементПланаПередОткрытием") in description.events
    assert "ЭтаФорма.Item = Item;" in module


def test_other_main_attributes_do_not_get_an_initializer():
    for description in (
        _description("CatalogObject.Demo"),
        _description("ChartOfCharacteristicTypesObject.Demo", primary=None),
        _description("ChartOfCharacteristicTypesObject.Demo", primary="Processor"),
    ):
        assert with_characteristic_plan_context(description, "// original\n") == (
            description, "// original\n", None,
        )


@pytest.mark.parametrize("parameters, call", [
    ("", "ПередОткрытием();"),
    ("Отказ", "ПередОткрытием(Отказ);"),
    ("Отказ, СтандартнаяОбработка", "ПередОткрытием(Отказ, СтандартнаяОбработка);"),
])
def test_before_open_binds_owner_then_calls_original_handler(parameters, call):
    description = replace(
        _description("ChartOfCharacteristicTypesObject.Demo"),
        events=(("onBeforeOpen", "ПередОткрытием"),),
    )
    source = f"Процедура ПередОткрытием({parameters})\n    Marker = 1;\nКонецПроцедуры\n"
    updated, module, _ = with_characteristic_plan_context(description, source)
    handler = dict(updated.events)["onBeforeOpen"]
    assert handler != "ПередОткрытием"
    assert module.index("ЭтаФорма.Item = Item;") < module.index(call)
    assert source in module


def test_before_open_name_collision_uses_a_new_handler():
    source = "Процедура СвязатьОсновнойЭлементПланаПередОткрытием()\nКонецПроцедуры\n"
    description, module, _ = with_characteristic_plan_context(
        _description("ChartOfCharacteristicTypesObject.Demo"), source,
    )
    assert dict(description.events)["onBeforeOpen"] == "СвязатьОсновнойЭлементПланаПередОткрытием2"
    assert source in module


def test_generated_form_keeps_owner_and_factory_after_reextract(tmp_path):
    metadata = tmp_path / "metadata"
    metadata.mkdir()
    (metadata / "Demo.xml").write_text(
        '<MetaDataObject><ChartOfCharacteristicTypes><Properties><Name>Demo</Name></Properties>'
        '<InternalInfo><GeneratedType name="ChartOfCharacteristicTypesObject.Demo">'
        '<TypeId>00000000-0000-4000-8000-000000000725</TypeId>'
        '</GeneratedType></InternalInfo></ChartOfCharacteristicTypes></MetaDataObject>',
        encoding="utf-8",
    )
    spec = {
        "version": 1,
        "title": "Plan",
        "size": [180, 90],
        "attributes": [{"name": "Item", "type": {
            "kind": "reference", "name": "ChartOfCharacteristicTypesObject.Demo",
        }}],
        "mainAttribute": "Item",
        "pages": [{"name": "Main", "title": "", "controls": []}],
        "module": "form.bsl",
    }
    source = tmp_path / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("// original\n", encoding="utf-8")
    artifact = generate(source, tmp_path / "out", metadata)
    folder = artifact.parent
    for stage in ("source", "repeat"):
        module = (folder / stage / "Form/MainForm/Form.obj.bsl").read_text(encoding="utf-8-sig")
        factory = (folder / stage / "ExternalDataProcessor.obj.bsl").read_text(encoding="utf-8-sig")
        assert "Если Item.ТипЗначения.Типы().Количество() = 0 Тогда" in module
        assert "НовыйОсновнойЭлементПланаДляФормы = ОбработкаОбъект.СоздатьОсновнойЭлементПланаДляФормы();" in module
        assert "ПланыВидовХарактеристик.Demo.СоздатьЭлемент()" in factory
        assert "ЭтаФорма.Item = Item;" in module
