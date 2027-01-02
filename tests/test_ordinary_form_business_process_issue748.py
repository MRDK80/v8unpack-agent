"""Primary business-process context is initialized before ordinary-form opening."""

import json
from pathlib import Path
from uuid import UUID

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(folder: Path, *, business_process: bool, before_open: bool) -> Path:
    metadata = folder / "BusinessProcesses"
    metadata.mkdir()
    (metadata / "Demo.xml").write_text(
        '<MetaDataObject><BusinessProcess><Properties><Name>Demo</Name></Properties>'
        '<InternalInfo><GeneratedType name="BusinessProcessObject.Demo">'
        f'<TypeId>{UUID(int=748)}</TypeId></GeneratedType></InternalInfo>'
        '</BusinessProcess></MetaDataObject>', encoding="utf-8",
    )
    attribute_type = {"kind": "reference", "name": "BusinessProcessObject.Demo"} if business_process else "string"
    spec = {
        "version": 1, "title": "Process", "size": [180, 90],
        "attributes": [{"name": "Process", "type": attribute_type}],
        "mainAttribute": "Process", "module": "form.bsl",
        "pages": [{"name": "Main", "title": "", "controls": []}],
    }
    if before_open:
        spec["events"] = {"onBeforeOpen": "OriginalBeforeOpen", "onOpen": "OriginalOpen"}
    source = folder / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (folder / "form.bsl").write_text(
        "Перем Marker;\n"
        "Процедура OriginalBeforeOpen(Отказ, СтандартнаяОбработка)\n"
        "КонецПроцедуры\n"
        "Процедура OriginalOpen()\nКонецПроцедуры\n"
        "Marker = 1;\n", encoding="utf-8",
    )
    return source


@pytest.mark.parametrize("before_open", [False, True])
def test_business_process_primary_is_seeded_and_original_action_retained(tmp_path: Path, before_open: bool) -> None:
    source = _source(tmp_path, business_process=True, before_open=before_open)
    artifact = generate(source, tmp_path / "out", tmp_path)
    folder = artifact.parent / "repeat/Form/MainForm"
    module = (folder / "Form.obj.bsl").read_text(encoding="utf-8-sig")
    actions = json.loads((folder / "Form.json").read_text(encoding="utf-8-sig"))["form"][0][0][4]
    assert 'Если ТипЗнч(Process) = Тип("Неопределено") Тогда' in module
    assert "ИначеЕсли Не ЗначениеЗаполнено(Process.Ссылка) Тогда" in module
    assert "КонтекстНовогоОбъекта = ЭтоНовый();" in module
    assert 'Найти(ОписаниеОшибки(), "Бизнес-процесс не выбран") = 0' in module
    assert "Process = БизнесПроцессы.Demo.СоздатьБизнесПроцесс();" in module
    assert module.index("Перем Marker;") < module.index("Процедура ИнициализироватьОсновной")
    assert module.index("Процедура ИнициализироватьОсновной") < module.index("Процедура OriginalBeforeOpen")
    assert actions[1][0] == "70000"
    assert actions[1][2][1] == '"ИнициализироватьОсновнойБизнесПроцессПриОткрытии"'
    if before_open:
        assert "OriginalBeforeOpen(Отказ, СтандартнаяОбработка);" in module
        assert actions[2][0] == "70001"
        assert actions[2][2][1] == '"OriginalOpen"'
    else:
        assert "OriginalBeforeOpen(Отказ, СтандартнаяОбработка);" not in module


def test_string_primary_keeps_original_events_and_initialization(tmp_path: Path) -> None:
    source = _source(tmp_path, business_process=False, before_open=True)
    artifact = generate(source, tmp_path / "out", tmp_path)
    folder = artifact.parent / "repeat/Form/MainForm"
    original = source.with_name("form.bsl").read_text(encoding="utf-8")
    reset = ('\nЕсли Process = Строка(ОбработкаОбъект) Тогда\n'
             '    Process = "";\nКонецЕсли;\n')
    expected = original.replace('Marker = 1;\n', reset + 'Marker = 1;\n')
    assert (folder / "Form.obj.bsl").read_text(encoding="utf-8-sig") == expected
    actions = json.loads((folder / "Form.json").read_text(encoding="utf-8-sig"))["form"][0][0][4]
    assert actions[1][2][1] == '"OriginalBeforeOpen"'
