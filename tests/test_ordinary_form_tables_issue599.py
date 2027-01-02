"""Declarative typed value-table initialization in the generated ordinary form."""

import json
from pathlib import Path

import pytest

from examples.ordinary_form_generator.generate import generate

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "ordinary_form_generator"


def _source(tmp_path):
    spec = json.loads((EXAMPLE / "layout_contract.json").read_text(encoding="utf-8"))
    terms = spec["pages"][0]["controls"][1]["pages"][1]["controls"][0]
    terms["columns"] = [
        {"name": "Term", "title": "Term", "type": ["boolean", "string"]},
        {
            "name": "Quantity", "title": "Quantity", "onChange": "Track",
            "type": {"kind": "number", "digits": 10, "fraction": 3, "sign": "nonnegative"},
        },
        {"name": "Amount", "title": "Total", "type": "number", "readOnly": True},
    ]
    source = tmp_path / "layout_contract.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "layout_contract.bsl").write_text(
        "Перем Служебное;\n"
        "// @DeclaredTables\n"
        "Процедура Track(Элемент)\nКонецПроцедуры\n"
        "Процедура ShowContract(Кнопка)\nКонецПроцедуры\n"
        "InitializeDeclaredTables();\n",
        encoding="utf-8",
    )
    return source, spec, terms


def test_compiled_column_types_and_change_handler_survive_re_extraction(tmp_path):
    source, _, _ = _source(tmp_path)
    output = tmp_path / "generated"
    generate(source, output)
    module = (
        output / "repeat" / "Form" / "MainForm" / "Form.obj.bsl"
    ).read_text(encoding="utf-8-sig")
    assert module.startswith("Перем Служебное;\nПроцедура InitializeDeclaredTables()\n")
    assert '// @DeclaredTables' not in module
    assert 'Колонки.Добавить("Term", Новый ОписаниеТипов("Булево,Строка"), "Term");' in module
    assert "КвалификаторыЧисла(10, 3, ДопустимыйЗнак.Неотрицательный)" in module
    assert 'Колонки.Quantity.ЭлементУправления.УстановитьДействие("ПриИзменении", ' in module
    assert "Колонки.Amount.ТолькоПросмотр = Истина;" in module
    assert module.endswith("InitializeDeclaredTables();\n")


def test_read_only_column_cannot_have_a_handler(tmp_path):
    source, spec, terms = _source(tmp_path)
    terms["columns"][1]["readOnly"] = True
    source.write_text(json.dumps(spec), encoding="utf-8")
    output = tmp_path / "generated"
    with pytest.raises(ValueError, match=r"columns\[1\]\.onChange"):
        generate(source, output)
    assert not output.exists()
