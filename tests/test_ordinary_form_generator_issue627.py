"""Preserve root tabs, their controls and bindings in packed ordinary forms."""

import json
from pathlib import Path

import pytest
from v8unpack import helper
from v8unpack.MetaDataObject.Form.FormElements27.Panel import Panel
from v8unpack.v8unpack import build, extract

from examples.ordinary_form_generator.generate import generate

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "ordinary_form_generator"


def _source(folder):
    spec = json.loads((EXAMPLE / "layout_contract.json").read_text(encoding="utf-8"))
    commands, details = spec["pages"][0]["controls"]
    number = details["pages"][0]["controls"][2]
    number["events"] = {"onChange": "Track"}
    table = details["pages"][1]["controls"][0]
    table["columns"] = [{"name": "Term", "title": "Term", "type": "string", "readOnly": True}]
    spec["pages"] = [
        {"name": "", "title": "First", "controls": [commands]},
        {"name": "Empty", "title": "", "controls": []},
        {"name": "", "title": "Last", "controls": [details]},
    ]
    module = (
        "// @DeclaredTables\nПроцедура Track(Элемент)\nКонецПроцедуры\n"
        "Процедура ShowContract(Кнопка)\nКонецПроцедуры\nInitializeDeclaredTables();\n"
    )
    (folder / spec["module"]).write_text(module, encoding="utf-8")
    source = folder / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    return source, spec


def _check_packed(epf, folder):
    output = folder / "unpacked"
    scratch = folder / "scratch"
    extract(str(epf), str(output), temp_dir=str(scratch), processes=1, options={"auto_include": False})
    uid = json.loads((output / "Form/MainForm/Form.id.json").read_text(encoding="utf-8-sig"))["uuid"]
    root, = helper.brace_file_read(str(scratch / "decode_stage_1" / "0" / f"{uid}.0"), "form")
    panel = root[1][2]
    style = panel[1][1]
    pages = style[Panel.pages_offset(style)]
    assert pages[1] == "3"
    assert [page[6] for page in pages[2:5]] == ['""', '"Empty"', '""']
    assert [page[1] for page in pages[2:5]] == [
        ["1", "2", ['"en"', '"First"'], ['"ru"', '"First"']],
        ["1", "0"],
        ["1", "2", ['"en"', '"Last"'], ['"ru"', '"Last"']],
    ]
    assert [(raw[-2][1], raw[-3][-5]) for raw in panel[2][1:]] == [
        ('"Actions"', "0"), ('"ContractDetails"', "2"),
    ]
    details = panel[2][2]
    inner = details[2][1]
    assert [p[6] for p in inner[Panel.pages_offset(inner)][2:5]] == [
        '"General"', '"TermsPage"', '"Additional"',
    ]
    children = {raw[-2][1]: raw for raw in details[-1][1:]}
    field = children['"NumberField"']
    assert field[-3][-5] == "0"
    assert field[2][4][1][2][1] == '"Track"'
    assert children['"TermsTable"'][-3][-5] == "1"
    assert children['"Tax"'][-3][-5] == "2"


def test_multiple_root_pages_round_trip(tmp_path):
    source, _ = _source(tmp_path)
    epf = generate(source, tmp_path / "build")
    _check_packed(epf, tmp_path / "first")
    repeat = epf.parent / "repeat"
    form = repeat / "Form/MainForm"
    data = json.loads((form / "Form.elem.json").read_text(encoding="utf-8-sig"))["data"]
    assert data["-pages-"] == ["@0", "Empty", "@2"]
    assert data["@2/ContractDetails/TermsPage/TermsTable"]["prop"] == "Terms"
    module = (form / "Form.obj.bsl").read_text(encoding="utf-8-sig")
    assert 'Terms.Колонки.Добавить("Term", Новый ОписаниеТипов("Строка"), "Term");' in module
    assert "Колонки.Term.ТолькоПросмотр = Истина;" in module
    rebuilt = tmp_path / "rebuilt.epf"
    build(str(repeat), str(rebuilt), processes=1, options={"auto_include": False})
    _check_packed(rebuilt, tmp_path / "second")


def test_two_root_pages_cannot_declare_columns_for_same_attribute(tmp_path):
    source, spec = _source(tmp_path)
    details = spec["pages"][2]["controls"][0]
    table = details["pages"][1]["controls"][0]
    spec["pages"][0]["controls"].append({**table, "name": "SecondTable"})
    source.write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="only once"):
        generate(source, tmp_path / "build")
    assert not (tmp_path / "build").exists()


def test_three_empty_root_pages(tmp_path):
    source, spec = _source(tmp_path)
    for page in spec["pages"]:
        page["controls"] = []
    spec["attributes"] = []
    source.write_text(json.dumps(spec), encoding="utf-8")
    epf = generate(source, tmp_path / "build")
    form = epf.parent / "repeat/Form/MainForm/Form.elem.json"
    elements = json.loads(form.read_text(encoding="utf-8-sig"))
    assert elements["tree"] == []
    assert elements["data"]["-pages-"] == ["@0", "Empty", "@2"]
