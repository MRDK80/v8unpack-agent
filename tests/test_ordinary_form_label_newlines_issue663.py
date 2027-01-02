"""Re-extraction accepts newline spelling in label text and preserves other differences."""

import json
from pathlib import Path

import pytest

from examples.ordinary_form_generator import generate

_CAPTION = "First\r\n\r\nSecond"


def _description(folder, on_sheet):
    label = {"kind": "label", "name": "Heading", "title": _CAPTION}
    if on_sheet:
        label["placement"] = {"start": [0, 0, 2, 2], "end": [1, 0, 8, 24]}
        controls = [{"kind": "tableField", "name": "Sheet", "rect": [0, 0, 300, 150], "controls": [label]}]
    else:
        label["rect"] = [5, 5, 270, 130]
        controls = [label]
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Label newline test", "size": [320, 180], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source


def _heading(elements, on_sheet):
    if on_sheet:
        return elements["data"]["Main/Sheet"]["raw"][-1][1]
    return elements["data"]["Main/Heading"]["raw"]


@pytest.mark.parametrize("on_sheet", [False, True])
def test_multiline_label_retains_two_line_breaks(tmp_path, on_sheet, monkeypatch):
    actual_extract = generate.extract

    def read_with_lf(*args, **kwargs):
        result = actual_extract(*args, **kwargs)
        path = Path(args[1]) / "Form/MainForm/Form.elem.json"
        data = json.loads(path.read_bytes())
        raw = _heading(data, on_sheet)
        for language in raw[2][1][2][2:]:
            language[1] = language[1].replace("\r\n", "\n")
        path.write_text(json.dumps(data), encoding="utf-8")
        return result

    monkeypatch.setattr(generate, "extract", read_with_lf)
    artifact = generate.generate(_description(tmp_path, on_sheet), tmp_path / "out")
    result = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    raw = _heading(result, on_sheet)
    assert [language[1] for language in raw[2][1][2][2:]] == ['"First\n\nSecond"'] * 2


@pytest.mark.parametrize("corruption", ["line-count", "lone-cr", "locale", "placement"])
def test_real_changes_still_fail_reextraction(tmp_path, monkeypatch, corruption):
    actual_extract = generate.extract

    def read_with_change(*args, **kwargs):
        result = actual_extract(*args, **kwargs)
        path = Path(args[1]) / "Form/MainForm/Form.elem.json"
        data = json.loads(path.read_bytes())
        raw = _heading(data, False)
        if corruption == "placement":
            raw[3][1] = "6"
        elif corruption == "locale":
            raw[2][1][2][2][0] = '"de"'
        else:
            raw[2][1][2][2][1] = {"line-count": '"First\nSecond"', "lone-cr": '"First\rSecond"'}[corruption]
        path.write_text(json.dumps(data), encoding="utf-8")
        return result

    monkeypatch.setattr(generate, "extract", read_with_change)
    with pytest.raises(ValueError, match=r"Re-extracted Form\.elem\.json differs"):
        generate.generate(_description(tmp_path, False), tmp_path / "out")
