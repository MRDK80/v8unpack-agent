"""The primary object is available before the original ordinary-form action."""

import json
from pathlib import Path
from uuid import UUID

import pytest

from examples.ordinary_form_generator.generate import generate

CASES = (
    ("document", "Document", "DocumentObject.Demo", "Документы.Demo.СоздатьДокумент()", "Документ не выбран"),
    ("catalogElement", "Catalog", "CatalogObject.Demo", "Справочники.Demo.СоздатьЭлемент()", "Элемент не выбран"),
    ("catalogGroup", "Catalog", "CatalogObject.Demo", "Справочники.Demo.СоздатьГруппу()", "Элемент не выбран"),
    ("exchangePlanNode", "ExchangePlan", "ExchangePlanObject.Demo", "ПланыОбмена.Demo.СоздатьУзел()",
     "Объект не выбран"),
    ("task", "Task", "TaskObject.Demo", "Задачи.Demo.СоздатьЗадачу()", "Задача не выбрана"),
)


def _source(folder: Path, creation: str | None, owner: str, object_type: str, before_open: bool) -> Path:
    metadata = folder / f"{owner}s"
    metadata.mkdir()
    (metadata / "Demo.xml").write_text(
        f"<MetaDataObject><{owner}><Properties><Name>Demo</Name></Properties>"
        f'<InternalInfo><GeneratedType name="{object_type}">'
        f"<TypeId>{UUID(int=752)}</TypeId></GeneratedType></InternalInfo>"
        f"</{owner}></MetaDataObject>", encoding="utf-8",
    )
    spec = {
        "version": 1, "title": "Object", "size": [180, 90],
        "attributes": [{"name": "Object", "type": {"kind": "reference", "name": object_type}}],
        "mainAttribute": "Object", "module": "form.bsl",
        "pages": [{"name": "Main", "title": "", "controls": []}],
        "events": {"onOpen": "OriginalOpen"},
    }
    if creation is not None:
        spec["mainObjectCreation"] = creation
    if before_open:
        spec["events"]["onBeforeOpen"] = "OriginalBeforeOpen"
    source = folder / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (folder / "form.bsl").write_text(
        "Перем Marker;\n"
        "Процедура OriginalBeforeOpen(Отказ, СтандартнаяОбработка)\n"
        "КонецПроцедуры\n"
        "Процедура OriginalOpen()\nКонецПроцедуры\n", encoding="utf-8",
    )
    return source


@pytest.mark.parametrize("creation,owner,object_type,factory,missing_context", CASES)
@pytest.mark.parametrize("before_open", [False, True])
def test_context_is_built_before_original_action(
    tmp_path, creation, owner, object_type, factory, missing_context, before_open,
):
    source = _source(tmp_path, creation, owner, object_type, before_open)
    artifact = generate(source, tmp_path / "out", tmp_path)
    folder = artifact.parent / "repeat/Form/MainForm"
    module = (folder / "Form.obj.bsl").read_text(encoding="utf-8-sig")
    object_module = (artifact.parent / "repeat/ExternalDataProcessor.obj.bsl").read_text(encoding="utf-8-sig")
    actions = json.loads((folder / "Form.json").read_text(encoding="utf-8-sig"))["form"][0][0][4]
    assert 'Если ТипЗнч(Object) = Тип("Неопределено") Тогда' in module
    assert "Object = ОбработкаОбъект.СоздатьОсновнойОбъектДляФормы();" in module
    assert f"Возврат {factory};" in object_module
    assert "ИначеЕсли Не ЗначениеЗаполнено(Object.Ссылка) Тогда" in module
    assert "КонтекстНовогоОбъекта = ЭтоНовый();" in module
    assert f'Найти(ОписаниеОшибки(), "{missing_context}") = 0' in module
    assert module.index("Перем Marker;") < module.index("Процедура ИнициализироватьОсновной")
    assert module.index("Процедура ИнициализироватьОсновной") < module.index("Процедура OriginalBeforeOpen")
    assert actions[1][0] == "70001"  # Existing declaration order is retained.
    assert actions[1][2][1] == '"OriginalOpen"'
    assert actions[2][0] == "70000"
    assert actions[2][2][1] == '"ИнициализироватьОсновнойОбъектПриОткрытии"'
    if before_open:
        assert "OriginalBeforeOpen(Отказ, СтандартнаяОбработка);" in module
        assert module.index("Object = ОбработкаОбъект.СоздатьОсновнойОбъектДляФормы();") < module.index(
            "OriginalBeforeOpen(Отказ, СтандартнаяОбработка);"
        )
    else:
        assert "OriginalBeforeOpen(Отказ, СтандартнаяОбработка);" not in module


def test_without_creation_configuration_keeps_module_and_events(tmp_path):
    source = _source(tmp_path, None, "Document", "DocumentObject.Demo", True)
    artifact = generate(source, tmp_path / "out", tmp_path)
    folder = artifact.parent / "repeat/Form/MainForm"
    assert (folder / "Form.obj.bsl").read_text(encoding="utf-8-sig") == (
        source.with_name("form.bsl").read_text(encoding="utf-8")
    )
    assert not (artifact.parent / "repeat/ExternalDataProcessor.obj.bsl").exists()
    actions = json.loads((folder / "Form.json").read_text(encoding="utf-8-sig"))["form"][0][0][4]
    assert [action[2][1] for action in actions[1:]] == ['"OriginalOpen"', '"OriginalBeforeOpen"']


def test_catalog_element_context_error_can_create_object_without_checking_error_text_issue715(tmp_path):
    source = _source(tmp_path, "catalogElement", "Catalog", "CatalogObject.Demo", True)
    spec = json.loads(source.read_text(encoding="utf-8"))
    spec["mainObjectCreationOnContextError"] = True
    source.write_text(json.dumps(spec), encoding="utf-8")
    artifact = generate(source, tmp_path / "out", tmp_path)
    module = (artifact.parent / "repeat/Form/MainForm/Form.obj.bsl").read_text(encoding="utf-8-sig")
    assert (
        "    ИначеЕсли Не ЗначениеЗаполнено(Object.Ссылка) Тогда\n"
        "        Попытка\n"
        "            КонтекстНовогоОбъекта = ЭтоНовый();\n"
        "        Исключение\n"
        "            Object = ОбработкаОбъект.СоздатьОсновнойОбъектДляФормы();\n"
        "        КонецПопытки;\n"
        "    КонецЕсли;\n"
        "    OriginalBeforeOpen(Отказ, СтандартнаяОбработка);"
    ) in module


@pytest.mark.parametrize(("creation", "enabled", "error"), [
    ("catalogGroup", True, "requires mainObjectCreation catalogElement"),
    ("catalogElement", "true", "expected true or false"),
])
def test_context_error_creation_requires_catalog_element_and_boolean_issue715(tmp_path, creation, enabled, error):
    source = _source(tmp_path, creation, "Catalog", "CatalogObject.Demo", True)
    spec = json.loads(source.read_text(encoding="utf-8"))
    spec["mainObjectCreationOnContextError"] = enabled
    source.write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(ValueError, match=f"mainObjectCreationOnContextError: {error}"):
        generate(source, tmp_path / "out", tmp_path)


@pytest.mark.parametrize("creation", ["catalogGroup", "exchangePlanNode", "task"])
def test_creation_kind_must_match_main_attribute(tmp_path, creation):
    source = _source(tmp_path, creation, "Document", "DocumentObject.Demo", True)
    with pytest.raises(ValueError, match="mainObjectCreation: mainAttribute must have the matching object type"):
        generate(source, tmp_path / "out", tmp_path)


def test_original_before_open_without_parameters_is_called_without_parameters(tmp_path):
    source = _source(tmp_path, "document", "Document", "DocumentObject.Demo", True)
    module_source = source.with_name("form.bsl")
    module_source.write_text(
        module_source.read_text(encoding="utf-8").replace(
            "OriginalBeforeOpen(Отказ, СтандартнаяОбработка)", "OriginalBeforeOpen()"
        ), encoding="utf-8",
    )
    artifact = generate(source, tmp_path / "out", tmp_path)
    module = (artifact.parent / "repeat/Form/MainForm/Form.obj.bsl").read_text(encoding="utf-8-sig")
    assert "    OriginalBeforeOpen();" in module
    assert "    OriginalBeforeOpen(Отказ, СтандартнаяОбработка);" not in module
