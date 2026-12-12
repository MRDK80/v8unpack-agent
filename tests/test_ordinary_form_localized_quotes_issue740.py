"""Native caption escaping is removed before an ordinary form is declared."""

import json
from pathlib import Path

import pytest

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.native_locales import (
    localized_text,
    serialized_text,
)


@pytest.mark.parametrize(
    ("wire", "expected"),
    [
        ('"Режим ""Проверка"""', 'Режим "Проверка"'),
        ('"Пара """" кавычек"', 'Пара "" кавычек'),
        ('"Обычный текст"', 'Обычный текст'),
        ('""""', '"'),
    ],
)
def test_serialized_caption_decodes_each_pair_once(wire: str, expected: str) -> None:
    assert serialized_text(wire) == expected


@pytest.mark.parametrize("wire", ['Режим ""Проверка""', '"Непарная " кавычка"'])
def test_serialized_caption_rejects_unquoted_or_unpaired_text(wire: str) -> None:
    with pytest.raises(ValueError):
        serialized_text(wire)


def test_localized_record_selects_requested_language() -> None:
    record = ["1", "2", ['"en"', '"Mode ""Test"""'], ['"ru"', '"Режим ""Проверка"""']]
    assert localized_text(record) == 'Режим "Проверка"'
    assert localized_text(record, "en") == 'Mode "Test"'


def _wire_captions(value: object) -> list[str]:
    result = []
    if isinstance(value, list):
        if len(value) >= 2 and str(value[0]) == "1" and str(value[1]).isdigit():
            try:
                result.append(localized_text(value))
            except (TypeError, ValueError):
                pass
        for child in value:
            result.extend(_wire_captions(child))
    return result


def test_decoded_captions_round_trip_through_form_build(tmp_path: Path) -> None:
    one = 'Режим "Проверка"'
    two = 'Пара "" кавычек'
    raw_one = ['"ru"', '"Режим ""Проверка"""']
    raw_two = ['"ru"', '"Пара """" кавычек"']
    source = tmp_path / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": serialized_text(raw_one[1]), "size": [320, 220],
        "attributes": [{"name": "Enabled", "type": "boolean"}], "module": "form.bsl",
        "pages": [{"name": "Main", "title": serialized_text(raw_two[1]), "controls": [
            {"name": "Caption", "kind": "label", "title": serialized_text(raw_one[1]),
             "rect": [10, 10, 300, 35]},
            {"name": "Check", "kind": "checkBox", "attribute": "Enabled",
             "title": serialized_text(raw_two[1]), "rect": [10, 45, 300, 70]},
            {"name": "Option", "kind": "radioBtn", "attribute": "Enabled", "value": True,
             "title": serialized_text(raw_one[1]), "rect": [10, 80, 300, 105]},
            {"name": "Frame", "kind": "group", "title": serialized_text(raw_two[1]),
             "rect": [10, 120, 300, 190]},
        ]}],
    }, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("", encoding="utf-8")

    artifact = generate(source, tmp_path / "build")
    folder = artifact.parent / "repeat" / "Form" / "MainForm"
    form = json.loads((folder / "Form.json").read_text(encoding="utf-8-sig"))
    elements = json.loads((folder / "Form.elem.json").read_text(encoding="utf-8-sig"))
    assert one in _wire_captions(form["form"])
    assert two in _wire_captions(elements["data"]["Main"]["raw"])
    for name, expected in (("Caption", one), ("Check", two), ("Option", one), ("Frame", two)):
        assert expected in _wire_captions(elements["data"][f"Main/{name}"]["raw"])
