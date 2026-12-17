"""Preserve an ordinary table's row composition setting through the EPF."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


@pytest.mark.parametrize("typed", [False, True])
@pytest.mark.parametrize(("setting", "expected"), [
    ({"changeRowComposition": False}, "0"),
    ({"changeRowComposition": True}, "1"),
    ({}, "1"),
])
def test_row_composition_round_trips(tmp_path, typed, setting, expected):
    source = _source(tmp_path, typed, setting)
    artifact = generate(source, tmp_path / "out")
    form = artifact.parent / "repeat/Form/MainForm"
    raw = json.loads((form / "Form.elem.json").read_bytes())["data"]["Main/Grid"]["raw"]
    assert raw[2][2][1][22] == expected
    bsl = (form / "Form.obj.bsl").read_text(encoding="utf-8-sig")
    if typed:
        value = "Ложь" if expected == "0" else "Истина"
        assert f"ТаблицаФормы.ИзменятьСоставСтрок = {value};" in bsl
        assert "ТаблицаФормы.ТолькоПросмотр = Ложь;" in bsl


@pytest.mark.parametrize("bad", [None, 0, 1, "false", []])
def test_row_composition_requires_boolean(tmp_path, bad):
    source = _source(tmp_path, False, {"changeRowComposition": bad})
    with pytest.raises(ValueError, match=r"changeRowComposition: expected a boolean"):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def _source(folder, typed, setting):
    table = {"kind": "table", "name": "Grid", "attribute": "Rows", "rect": [10, 10, 380, 150],
             **setting}
    if typed:
        table["columns"] = [{"name": "Key", "title": "Key", "type": "string"}]
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Row composition", "size": [400, 170], "module": "module.bsl",
        "attributes": [{"name": "Rows", "type": "valueTable"}],
        "pages": [{"name": "Main", "title": "", "controls": [table]}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text(
        "// @DeclaredTables\nInitializeDeclaredTables();\n" if typed else "", encoding="utf-8",
    )
    return source
