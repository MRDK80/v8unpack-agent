"""Preserve a page's absent localized caption when packing and re-packing an EPF."""

import json
from pathlib import Path

import pytest
from v8unpack.v8unpack import build, extract

from examples.ordinary_form_generator.generate import generate

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "ordinary_form_generator"


def _source(folder: Path, title) -> Path:
    document = json.loads((EXAMPLE / "contract.json").read_text(encoding="utf-8"))
    document["pages"][0]["title"] = title
    panel = document["pages"][0]["controls"][1]
    panel["pages"][1]["title"] = title
    (folder / "contract.bsl").write_bytes((EXAMPLE / "contract.bsl").read_bytes())
    source = folder / "form.json"
    source.write_text(json.dumps(document), encoding="utf-8")
    return source


def test_absent_root_and_nested_page_captions_round_trip(tmp_path: Path):
    artifact = generate(_source(tmp_path, ""), tmp_path / "first")
    repeat = artifact.parent / "repeat"
    rebuilt = tmp_path / "rebuilt.epf"
    build(str(repeat), str(rebuilt), processes=1, options={"auto_include": False})
    second = tmp_path / "second"
    extract(str(rebuilt), str(second), processes=1, options={"auto_include": False})
    for recovered in (repeat, second):
        elements = json.loads((recovered / "Form/MainForm/Form.elem.json").read_text(encoding="utf-8-sig"))
        data = elements["data"]
        assert data["Card"]["raw"][1] == ["1", "0"]
        panel = "Card/ContractDetails"
        assert data[f"{panel}/-pages-"] == ["Details", "Notes"]
        assert data[f"{panel}/Notes"]["raw"][1] == ["1", "0"]
        assert data[f"{panel}/Notes"]["raw"][6] == '"Notes"'
        assert data[f"{panel}/Details"]["raw"][1] == [
            "1", "2", ['"en"', '"Details"'], ['"ru"', '"Details"'],
        ]
        note = data[f"{panel}/Notes/NotesLabel"]
        assert note["page"] == f"{panel}/Notes"
        assert note["raw"][-3][-5] == "1"
        assert data[f"{panel}/Details/NumberField"]["raw"][-3][-5] == "0"


@pytest.mark.parametrize("title", [None, False, 0, "   ", "a\0b"])
def test_invalid_page_caption_fails_before_build(tmp_path: Path, title):
    output = tmp_path / "build"
    with pytest.raises(ValueError, match=r"description\.pages\[0\]\.title: expected a non-empty string"):
        generate(_source(tmp_path, title), output)
    assert not output.exists()
