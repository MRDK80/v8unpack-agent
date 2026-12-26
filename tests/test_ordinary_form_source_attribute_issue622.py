"""Preserve a declared ОбработкаОбъект, its main-property ID and BSL bindings."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

NAME = "ОбработкаОбъект"
SERVICE = "СлужебныйОбъектEPF"
MODULE = "Перем СлужебныйОбъектEPF2;\nФункция ReadValue()\n    Возврат ОбработкаОбъект;\nКонецФункции\n"
OBJECT_ID = "c85e95ca-de45-4f4b-8743-98554c051eac"


def _source(folder, type_spec, options):
    attrs = [
        {"name": SERVICE.lower(), "type": "boolean"}, {"name": NAME, "type": type_spec},
        {"name": "Other", "type": "string"},
    ]
    spec = {
        "version": 1, "title": "Sample", "size": [180, 90], "attributes": attrs, "module": "demo.bsl",
        "pages": [{"name": "Page", "title": "", "controls": [
            {"name": "Display", "kind": "label", "title": "Value", "attribute": NAME.upper(), "rect": [1, 1, 60, 16]},
        ]}], **options,
    }
    source = folder / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (folder / "demo.bsl").write_text(MODULE, encoding="utf-8")
    return spec, source


@pytest.mark.parametrize(("options", "expected"), [
    ({}, "1"), ({"mainAttribute": NAME.lower()}, "3"),
    ({"mainAttribute": "Other"}, "4"), ({"mainAttribute": None}, "-1"),
])
def test_service_and_source_have_distinct_ids_and_correct_bindings(tmp_path, options, expected):
    folder = tmp_path / "DataProcessors"
    folder.mkdir()
    (folder / "Demo.xml").write_text(
        '<MetaDataObject><DataProcessor><Properties><Name>Demo</Name></Properties><InternalInfo>'
        f'<GeneratedType name="DataProcessorObject.Demo"><TypeId>{OBJECT_ID}</TypeId></GeneratedType>'
        '</InternalInfo></DataProcessor></MetaDataObject>', encoding="utf-8",
    )
    _, source = _source(tmp_path, {"kind": "reference", "name": "DataProcessorObject.Demo"}, options)
    epf = generate(source, tmp_path / "build", tmp_path)
    form = epf.parent / "repeat/Form/MainForm"
    elems = json.loads((form / "Form.elem.json").read_text(encoding="utf-8-sig"))
    props = {p["name"]: p for p in elems["props"]}
    service = props[SERVICE + "3"]
    declared = props[NAME]
    assert service["raw"][0] == ["1"]
    assert service["raw"][-2] == '"' + SERVICE + '3"'
    assert service["raw"][-1] != declared["raw"][-1]
    assert declared["raw"][0] == ["3"]
    assert declared["raw"][-1] == ['"Pattern"', ['"#"', OBJECT_ID]]
    field = elems["data"]["Page/Display"]
    layout = json.loads((form / "Form.json").read_text(encoding="utf-8-sig"))["form"][0][0]
    assert layout[2][0] == [expected]
    assert layout[2][3] == ["1", [field["id"], ["1", ["3"]]]]
    assert field["prop"] == NAME
    module = MODULE
    if options.get("mainAttribute") == "Other":
        module += f'\nЕсли Other = Строка({SERVICE}3) Тогда\n    Other = "";\nКонецЕсли;\n'
    assert (form / "Form.obj.bsl").read_text(encoding="utf-8-sig") == module


def test_source_string_and_case_insensitive_duplicate(tmp_path):
    spec, source = _source(tmp_path, "string", {})
    epf = generate(source, tmp_path / "ok")
    form = epf.parent / "repeat/Form/MainForm/Form.elem.json"
    props = json.loads(form.read_text(encoding="utf-8-sig"))["props"]
    assert next(p["raw"][-1] for p in props if p["name"] == NAME) == ['"Pattern"', ['"S"']]
    spec["attributes"].append({"name": NAME.upper(), "type": "boolean"})
    source.write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate name"):
        generate(source, tmp_path / "invalid")
    assert not (tmp_path / "invalid").exists()
