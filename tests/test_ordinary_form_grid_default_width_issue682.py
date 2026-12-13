"""Preserve the native automatic column width and explicit overrides."""

import json

import pytest
from v8unpack import helper

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.spreadsheet import read_document


def _build(tmp_path, document, variant):
    child = {"kind": "label", "name": "Marker", "title": "Marker",
             "placement": {"start": [2, 18, 102, 36], "end": [3, 20, 6, 21]}}
    sheet = {"kind": "tableField", "name": "Sheet", "rect": [4, 4, 392, 239],
             "document": document, "controls": [child]}
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Widths", "size": [400, 250], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [sheet]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    artifact = generate(source, tmp_path / variant)
    repeat = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    return json.loads(repeat.read_bytes())["data"]["Main/Sheet"]["raw"]


def test_auto_column_width_matches_standalone_document(tmp_path):
    cells = [{"row": 24, "column": 6, "text": ""}]
    baseline = _build(tmp_path, {"grid": {"cells": cells}}, "standard")
    assert baseline[2][11][4] == ["128", "72"]
    baseline[2][11][4] = ["0"]
    helper.brace_file_write([
        ['"#"', "e603103e-a318-4edc-a014-b1c6cf94d49f", baseline[2][11]],
    ], str(tmp_path), "standalone.txt")
    auto = _build(tmp_path, {"grid": {"cells": cells, "defaultColumnWidth": "auto"}}, "auto")
    assert auto == baseline == _build(tmp_path, {"file": "standalone.txt"}, "standalone")

    grid = {"columnWidths": [12, None, 0], "cells": cells}
    fixed = _build(tmp_path, {"grid": grid}, "explicit")
    fixed[2][11][4] = ["0"]
    assert ["128", "96"] in fixed[2][11] and ["128", "0"] in fixed[2][11]
    assert fixed == _build(tmp_path, {"grid": {**grid, "defaultColumnWidth": "auto"}}, "mixed")


def test_invalid_default_width_is_rejected(tmp_path):
    with pytest.raises(ValueError, match=r"defaultColumnWidth: expected auto"):
        read_document({"grid": {"defaultColumnWidth": 0}}, tmp_path, "document")
