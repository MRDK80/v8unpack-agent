"""Check 0-27 action slots for declarative control events."""

import json
from pathlib import Path

import pytest

from examples.ordinary_form_generator.generate import generate

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "ordinary_form_generator"


def _source(tmp_path):
    source = tmp_path / "events.json"
    spec = json.loads((EXAMPLE / "contract.json").read_text(encoding="utf-8"))
    field = spec["pages"][0]["controls"][1]["pages"][0]["controls"][1]
    field["events"] = {"onChange": "Change", "onBeginChoice": "Begin", "onClear": "Clear"}
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "contract.bsl").write_text(
        (EXAMPLE / "contract.bsl").read_text(encoding="utf-8")
        + "\nПроцедура Change(Элемент)\nКонецПроцедуры\n"
        + "Процедура Begin(Элемент, СтандартнаяОбработка)\nКонецПроцедуры\n"
        + "Процедура Clear(Элемент, СтандартнаяОбработка)\nКонецПроцедуры\n",
        encoding="utf-8",
    )
    return source, spec, field


def test_field_actions_survive_round_trip(tmp_path):
    source, _, _ = _source(tmp_path)
    output = tmp_path / "generated"
    generate(source, output)
    result = output / "repeat" / "Form" / "MainForm" / "Form.elem.json"
    elements = json.loads(result.read_text(encoding="utf-8-sig"))
    events = elements["data"]["Card/ContractDetails/Details/NumberField"]["raw"][2][4]
    assert events[0] == "3"
    assert [(event[0], event[2][1]) for event in events[1:]] == [
        ("2147483647", '"Change"'),
        ("2", '"Begin"'),
        ("3", '"Clear"'),
    ]


def test_missing_event_handler_rejected_before_build(tmp_path):
    source, spec, field = _source(tmp_path)
    field["events"]["onClear"] = "Missing"
    source.write_text(json.dumps(spec), encoding="utf-8")
    output = tmp_path / "generated"
    with pytest.raises(ValueError, match=r"events\.onClear: procedure 'Missing' missing"):
        generate(source, output)
    assert not output.exists()
