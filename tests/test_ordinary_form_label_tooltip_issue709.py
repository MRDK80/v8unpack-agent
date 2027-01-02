"""Keep a label's own localized tooltip across EPF build and extraction."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.generate import (
    _element_wire_with_label_newlines,
    generate,
)


@pytest.mark.parametrize(("tooltip", "expected"), [
    ("Local label tooltip", ["1", "2", ['"en"', '"Local label tooltip"'], ['"ru"', '"Local label tooltip"']]),
    ({"ru": "Сведения", "en": "Details"}, ["1", "2", ['"ru"', '"Сведения"'], ['"en"', '"Details"']]),
    ("", ["1", "0"]),
    (None, ["1", "0"]),
])
@pytest.mark.parametrize("bound", [False, True])
def test_label_tooltip_round_trips_independently_of_caption(tmp_path, tooltip, expected, bound):
    fields = {} if tooltip is None else {"tooltip": tooltip}
    if bound:
        fields["attribute"] = "Text"
    source = _source(tmp_path, fields)
    artifact = generate(source, tmp_path / "out")
    raw = _label(artifact)
    assert raw[2][1][0][12] == expected
    assert raw[2][1][2] == ["1", "2", ['"en"', '"Title"'], ['"ru"', '"Title"']]


def test_multiline_label_tooltip_survives_saby_decoder_newlines(tmp_path):
    source = _source(tmp_path, {"tooltip": {"ru": "First\r\n\r\nSecond"}})
    artifact = generate(source, tmp_path / "out")
    original = json.loads((artifact.parent / "source/Form/MainForm/Form.elem.json").read_bytes())
    recovered = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    assert original["data"]["Main/Hint"]["raw"][2][1][0][12][2][1].count("\r\n") == 2
    assert _element_wire_with_label_newlines(original) == _element_wire_with_label_newlines(recovered)
    bad = deepcopy(recovered)
    bad["data"]["Main/Hint"]["raw"][2][1][0][12][2][0] = '"en"'
    assert _element_wire_with_label_newlines(original) != _element_wire_with_label_newlines(bad)


@pytest.mark.parametrize("bad", [7, ["ru"], {"ru": None}, "bad\0text"])
def test_invalid_label_tooltip_fails_before_build(tmp_path, bad):
    source = _source(tmp_path, {"tooltip": bad})
    with pytest.raises((TypeError, ValueError), match="tooltip"):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_label_and_command_tooltips_keep_their_own_slots_with_label_action(tmp_path):
    source = _source(tmp_path, {
        "tooltip": {"ru": "Label tip"}, "hyperlink": False, "events": {"onClick": "LabelHit"},
    })
    spec = json.loads(source.read_text(encoding="utf-8"))
    spec["pages"][0]["controls"].append({
        "kind": "commandPanel", "name": "Commands", "rect": [10, 40, 170, 65],
        "commands": [{"name": "Run", "title": "Run", "handler": "Handle", "tooltip": "Command tip"}],
    })
    source.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "module.bsl").write_text(
        "Процедура LabelHit(Элемент)\nКонецПроцедуры\n"
        "Процедура Handle(Команда)\nКонецПроцедуры\n", encoding="utf-8",
    )
    artifact = generate(source, tmp_path / "out")
    rows = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    label = rows["Main/Hint"]["raw"]
    command = rows["Main/Commands"]["raw"][2][1][7][5]
    assert label[2][1][0][12] == ["1", "1", ['"ru"', '"Label tip"']]
    assert label[2][1][2] == ["1", "2", ['"en"', '"Title"'], ['"ru"', '"Title"']]
    assert label[2][1][5] == "0"
    assert label[2][2][1][2][:2] == ["3", '"LabelHit"']
    assert command[6] == ["1", "2", ['"en"', '"Command tip"'], ['"ru"', '"Command tip"']]


def _source(folder, fields):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Tooltip", "size": [180, 90], "module": "module.bsl",
        "attributes": [{"name": "Text", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "label", "name": "Hint", "title": "Title", "rect": [10, 10, 170, 35], **fields},
        ]}],
    }, ensure_ascii=False), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source


def _label(artifact):
    path = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    return json.loads(path.read_bytes())["data"]["Main/Hint"]["raw"]
