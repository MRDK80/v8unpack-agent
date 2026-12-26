"""Round-trip explicit checkbox captions and their direct boolean bindings."""

import json
from pathlib import Path

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate


def _source(folder: Path, caption: dict[str, object]) -> Path:
    source = folder / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Checkbox caption", "size": [180, 90], "module": "module.bsl",
        "attributes": [{"name": "Checked", "type": "boolean"}],
        "pages": [{"name": "Main", "title": "", "controls": [{
            "kind": "checkBox", "name": "Flag", "attribute": "Checked", "rect": [4, 4, 172, 20],
            **caption,
        }]}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize(("title", "stored"), [
    ("", ["1", "0"]),
    ("Checkbox", ["1", "2", ['"en"', '"Checkbox"'], ['"ru"', '"Checkbox"']]),
])
def test_checkbox_caption_round_trips_with_direct_boolean_binding(tmp_path, title, stored):
    artifact = generate(_source(tmp_path, {"title": title}), tmp_path / "out")
    form = artifact.parent / "repeat/Form/MainForm"
    elements = json.loads((form / "Form.elem.json").read_bytes())
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    entry = elements["data"]["Main/Flag"]
    attribute = next(prop for prop in elements["props"] if prop["name"] == "Checked")
    assert entry["raw"][2][1][0][2] == stored
    assert entry["prop"] == attribute["name"]
    assert ['"Pattern"', ['"B"']] in attribute["raw"]
    assert layout[2][3] == ["1", [entry["id"], ["1", [attribute["id"]]]]]


@pytest.mark.parametrize(("caption", "error"), [
    ({}, "missing keys: title"),
    ({"title": None}, "title: expected a non-empty string"),
    ({"title": " "}, "title: expected a non-empty string"),
    ({"title": "bad\0caption"}, "title: expected a non-empty string"),
])
def test_checkbox_caption_validation(tmp_path, caption, error):
    with pytest.raises(ValueError, match=error):
        load_description(_source(tmp_path, caption))
