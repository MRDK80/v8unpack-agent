"""Restore the default primary string without changing the attribute binding."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_MODULE = "// Application initialization\n"


def _build(folder, name, domain, *, primary=True, reserved=False, module=_MODULE):
    attrs = [{"name": name, "type": domain}]
    if reserved:
        attrs.append({"name": "СлужебныйОбъектEPF", "type": "boolean"})
    doc = {
        "version": 1, "title": "String", "size": [120, 80], "module": "module.bsl",
        "attributes": attrs, "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "field", "name": "Probe", "attribute": name, "rect": [4, 4, 110, 24]},
        ]}],
    }
    if primary:
        doc["mainAttribute"] = name
    source = folder / "form.json"
    source.write_text(json.dumps(doc), encoding="utf-8")
    (folder / "module.bsl").write_text(module, encoding="utf-8")
    return generate(source, folder / "out").parent / "repeat/Form/MainForm"


@pytest.mark.parametrize(("name", "domain", "reserved", "service", "condition"), [
    ("TextValue", "string", False, "ОбработкаОбъект", "TextValue = Строка(ОбработкаОбъект)"),
    ("ОбработкаОбъект", "string", True, "СлужебныйОбъектEPF2", "ОбработкаОбъект = Строка(СлужебныйОбъектEPF2)"),
    ("TextValue", {"kind": "string", "length": 9, "mode": "variable"}, False, "ОбработкаОбъект",
     "TextValue = Лев(Строка(ОбработкаОбъект), 9)"),
    ("TextValue", {"kind": "string", "length": 64, "mode": "fixed"}, False, "ОбработкаОбъект",
     "СокрП(TextValue) = Лев(Строка(ОбработкаОбъект), 64)"),
])
def test_primary_string_remains_bound_and_uses_the_service_property(tmp_path, name, domain, reserved, service, condition):
    form = _build(tmp_path, name, domain, reserved=reserved)
    elements = json.loads((form / "Form.elem.json").read_bytes())
    properties = {row["name"]: row for row in elements["props"]}
    assert service in properties
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    assert layout[2][0] == [properties[name]["id"]]
    assert elements["data"]["Main/Probe"]["prop"] == name
    bsl = (form / "Form.obj.bsl").read_text(encoding="utf-8-sig")
    assert bsl == _MODULE + f'\nЕсли {condition} Тогда\n    {name} = "";\nКонецЕсли;\n'


@pytest.mark.parametrize(("domain", "primary"), [("number", True), ("string", False), (["string", "number"], True)])
def test_other_primary_types_and_ordinary_strings_keep_existing_module(tmp_path, domain, primary):
    form = _build(tmp_path, "Value", domain, primary=primary)
    assert (form / "Form.obj.bsl").read_text(encoding="utf-8-sig") == _MODULE


def test_reset_precedes_author_initialization_without_entering_a_procedure(tmp_path):
    header = """Перем Saved;

Процедура SomeAction()
#Если Клиент Тогда
    Текст = "КонецПроцедуры";
#Иначе
    Текст = "Проверка";
#КонецЕсли
КонецПроцедуры

"""
    initialization = "Saved = TextValue;\nTextValue = Строка(ОбработкаОбъект);\n"
    form = _build(tmp_path, "TextValue", "string", module=header + initialization)
    bsl = (form / "Form.obj.bsl").read_text(encoding="utf-8-sig")
    assert bsl == header + (
        'Если TextValue = Строка(ОбработкаОбъект) Тогда\n    TextValue = "";\nКонецЕсли;\n' + initialization
    )


def test_reset_precedes_conditional_application_statements(tmp_path):
    module = "#Если Клиент Тогда\nTextValue = Строка(ОбработкаОбъект);\n#КонецЕсли\n"
    form = _build(tmp_path, "TextValue", "string", module=module)
    bsl = (form / "Form.obj.bsl").read_text(encoding="utf-8-sig")
    assert bsl.index('TextValue = "";') < bsl.index("#Если Клиент Тогда")
    assert bsl.endswith(module)


def test_unknown_initialization_boundary_does_not_replace_authored_value(tmp_path):
    module = ("#Если Клиент Тогда\nTextValue = Строка(ОбработкаОбъект);\n"
              "#Иначе\nПерем ServerState;\n#КонецЕсли\n")
    form = _build(tmp_path, "TextValue", "string", module=module)
    assert (form / "Form.obj.bsl").read_text(encoding="utf-8-sig") == module
