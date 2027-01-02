"""Preserve explicit blank captions and the existing label binding."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(folder, settings, on_sheet):
    label = {"kind": "label", "name": "Display", "title": "", **settings}
    if on_sheet:
        label["placement"] = {"start": [0, 0, 2, 2], "end": [1, 0, 8, 24]}
        controls = [{"kind": "tableField", "name": "Sheet", "rect": [0, 0, 300, 150], "controls": [label]}]
    else:
        label["rect"] = [5, 5, 270, 130]
        controls = [label]
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Label binding test", "size": [320, 180], "module": "module.bsl",
        "attributes": [{"name": "DisplayValue", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize("on_sheet", [False, True])
def test_bound_label_with_empty_caption_round_trips_with_original_binding(tmp_path, on_sheet):
    artifact = generate(_source(tmp_path, {"attribute": "DisplayValue"}, on_sheet), tmp_path / "out")
    form = artifact.parent / "repeat/Form/MainForm"
    elems = json.loads((form / "Form.elem.json").read_bytes())
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    attr = next(item for item in elems["props"] if item["name"] == "DisplayValue")
    if on_sheet:
        raw = elems["data"]["Main/Sheet"]["raw"][-1][1]
    else:
        entry = elems["data"]["Main/Display"]
        assert entry["prop"] == "DisplayValue"
        raw = entry["raw"]
    assert raw[2][1][2] == ["1", "0"]
    assert layout[2][3] == ["1", [raw[1], ["1", [attr["id"]]]]]


@pytest.mark.parametrize(("kind", "title", "stored"), [
    ("label", "", ["1", "0"]),
    ("label", " ", ["1", "2", ['"en"', '" "'], ['"ru"', '" "']]),
    ("group", "", ["1", "0"]),
])
def test_unbound_label_and_group_keep_explicit_blank_captions(tmp_path, kind, title, stored):
    artifact = generate(_source(tmp_path, {"kind": kind, "title": title}, False), tmp_path / "out")
    form = artifact.parent / "repeat/Form/MainForm"
    elems = json.loads((form / "Form.elem.json").read_bytes())
    entry = elems["data"]["Main/Display"]
    assert "prop" not in entry
    assert entry["raw"][2][1][2] == stored


@pytest.mark.parametrize("kind", ["label", "group"])
def test_label_and_group_require_the_title_key(tmp_path, kind):
    source = _source(tmp_path, {"kind": kind}, False)
    document = json.loads(source.read_bytes())
    del document["pages"][0]["controls"][0]["title"]
    source.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError, match="missing keys: title"):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("title", [None, "bad\0title"])
def test_invalid_blank_caption_is_rejected(tmp_path, title):
    source = _source(tmp_path, {"title": title}, False)
    with pytest.raises(ValueError, match="expected a string without NUL"):
        generate(source, tmp_path / "out")


def test_empty_group_inside_table_document_keeps_blank_caption(tmp_path):
    artifact = generate(_source(tmp_path, {"kind": "group", "title": ""}, True), tmp_path / "out")
    elems = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    raw = elems["data"]["Main/Sheet"]["raw"][-1][1]
    assert raw[2][1][2] == ["1", "0"]
