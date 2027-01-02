"""Preserve original control boundaries before anchors and BSL run."""

import json

import pytest
from v8unpack import helper
from v8unpack.v8unpack import extract

from examples.ordinary_form_generator.generate import generate


@pytest.mark.parametrize("panel_rect", [[0, 0, 0, 12], [0, 0, 9, 0], [0, 0, 0, 0]])
def test_collapsed_panels_keep_inverted_child_and_anchors(tmp_path, panel_rect):
    field = {
        "name": "Entry", "kind": "field", "attribute": "Text", "rect": [4, 49, 144, 0],
        "events": {"onChange": "Track"}, "anchors": {"bottom": {"edge": "bottom", "offset": -7}},
    }
    label = {"name": "Hint", "kind": "label", "title": "Hint", "rect": [12, 6, 3, 3]}
    panel = {
        "name": "Folded", "kind": "panel", "rect": panel_rect,
        "pages": [{"name": "Inside", "title": "", "controls": [field, label]}],
    }
    spec = {
        "version": 1, "title": "Sample", "size": [200, 120],
        "attributes": [{"name": "Text", "type": "string"}], "module": "demo.bsl",
        "pages": [{"name": "Main", "title": "", "controls": [panel]}],
    }
    source = tmp_path / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "demo.bsl").write_text("Процедура Track(Элемент)\nКонецПроцедуры\n", encoding="utf-8")
    epf = generate(source, tmp_path / "build")
    output = tmp_path / "unpacked"
    scratch = tmp_path / "scratch"
    extract(str(epf), str(output), temp_dir=str(scratch), processes=1, options={"auto_include": False})
    form = output / "Form/MainForm"
    uid = json.loads((form / "Form.id.json").read_text(encoding="utf-8-sig"))["uuid"]
    root, = helper.brace_file_read(str(scratch / "decode_stage_1" / "0" / f"{uid}.0"), "form")
    folded = root[1][2][2][1]
    entry, hint = folded[-1][1:]
    for raw, rect in [(folded, panel_rect), (entry, field["rect"]), (hint, label["rect"])]:
        assert [int(coord) for coord in raw[-3][1:5]] == rect
    assert entry[-3][7][1] == ["2", "0", "1", "-7"]
    assert entry[2][4][1][2][1] == '"Track"'
    data = json.loads((form / "Form.elem.json").read_text(encoding="utf-8-sig"))["data"]
    assert data["Main/Folded/Inside/Entry"]["prop"] == "Text"
    assert folded[2][1][2:7] == ["0", "1", ["0", entry[1], "1"], "0", "0"]


def test_sheet_children_grid_pages_bindings_and_file_round_trip(tmp_path):
    module = "Процедура Press(Элемент)\nКонецПроцедуры\n"
    (tmp_path / "demo.bsl").write_text(module, encoding="utf-8")
    grid = {
        "columnWidths": [10, None, 20], "rowHeights": [None, 18, None, None, 30],
        "cells": [{"row": 0, "column": 0, "text": "Первая"},
                  {"row": 3, "column": 2, "text": 'B"C'}],
    }
    place = {"start": [0, 0, 9, 6], "end": [2, 2, 15, 12], "visible": False,
             "embeddedInCell": True, "parameters": [0, 1, 0, 17]}
    panel = {"kind": "panel", "name": "Inside", "pageSize": [85, 100], "placement": place,
             "pages": [{"name": "", "title": "", "controls": []},
                       {"name": "", "title": "Items", "controls": [
                           {"kind": "field", "name": "Entry", "attribute": "Text", "rect": [3, 5, 65, 20],
                            "events": {"onBeginChoice": "Press"}}]}]}
    group = {"kind": "group", "name": "Border", "title": "", "placement": {**place, "embeddedInCell": False}}
    commands = {"kind": "commandPanel", "name": "Menu", "commands": [],
                "placement": {"start": [2, 5, 0, -3], "end": [3, 5, 10, 20]}}
    sheet = {"name": "Sheet", "kind": "tableField", "rect": [0, 0, 300, 180],
             "document": {"grid": grid}, "controls": [panel, group, commands]}
    spec = {"version": 1, "title": "", "size": [400, 250], "module": "demo.bsl",
            "attributes": [{"name": "Text", "type": "string"}],
            "pages": [{"name": "Main", "title": "", "controls": [sheet]}]}
    source = tmp_path / "form.json"

    def round_trip(folder):
        source.write_text(json.dumps(spec), encoding="utf-8")
        epf = generate(source, tmp_path / folder)
        form = epf.parent / "repeat/Form/MainForm"
        elements = json.loads((form / "Form.elem.json").read_bytes())
        return elements["data"]["Main/Sheet"]["raw"], json.loads((form / "Form.json").read_bytes())["form"][0][0]

    raw, layout = round_trip("grid")
    document = raw[2][11]
    assert document[3][:2] == ['"ru"', '"ru"']
    assert document[15:20] == ["4", "0", "0", "1", "0"]
    assert document[20] == ["16", "0", ["1", "1", ['"ru"', '"Первая"']], "0"]
    assert ["128", "160"] in document and ["64", "120"] in document
    assert raw[3][0] == "8"
    count, inside, border, menu = raw[-1]
    assert count == "3" and inside[3] == list(map(str, [3, 0, 0, 9, 6, 2, 2, 15, 12, 1, 0, 0, 1, 0, 17]))
    assert border[2][1][2] == ["1", "0"] and border[3][9] == "0"
    assert menu[2][1][7][4] == "0" and menu[3][4] == "-3"
    page_style = inside[2][1]
    from v8unpack.MetaDataObject.Form.FormElements27.Panel import Panel

    pos = Panel.pages_offset(page_style)
    assert page_style[pos][1] == "2"
    assert [page[6] for page in page_style[pos][2:4]] == ['""', '""']
    assert [v[1] for v in page_style[pos + 5:pos + 9]] == ["0", "0", "85", "100"]
    n, entry = inside[-1]
    assert n == "1" and entry[3][0] == "8" and entry[3][-5] == "1"
    assert entry[2][4][1][2][1] == '"Press"'
    assert layout[2][3][1] == [entry[1], ["1", ["2"]]]
    assert len({inside[1], border[1], entry[1], menu[1], raw[1]}) == 5

    helper.brace_file_write([['"#"', "e603103e-a318-4edc-a014-b1c6cf94d49f", document]], str(tmp_path), "sheet.txt")
    sheet["document"] = {"file": "sheet.txt"}
    again, _ = round_trip("standalone")
    assert again[2][11] == document


@pytest.mark.parametrize(("change", "error"), [
    ({"rect": [0, 0, 1, 1]}, "use placement"),
    ({"placement": {"start": [0, 1], "end": [1, 1, 0, 0]}}, "four integers"),
    ({"placement": {"start": [-1, 0, 0, 0], "end": [1, 1, 0, 0]}}, "nonnegative"),
    ({"placement": {"start": [0, 0, 0, 0], "end": [1, 1, 0, 0], "visible": 1}}, "boolean"),
])
def test_bad_document_placements_are_rejected(tmp_path, change, error):
    from examples.ordinary_form_generator.description import load_description

    child = {"name": "Edge", "kind": "label", "title": "Edge",
             "placement": {"start": [0, 0, 0, 0], "end": [2, 2, 0, 0]}, **change}
    sheet = {"name": "Sheet", "kind": "tableField", "rect": [0, 0, 100, 50], "controls": [child]}
    source = tmp_path / "test.json"
    source.write_text(json.dumps({"version": 1, "title": "", "size": [100, 50], "module": "demo.bsl",
                                 "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [sheet]}]}),
                      encoding="utf-8")
    (tmp_path / "demo.bsl").write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        load_description(source)


def test_invalid_spreadsheet_sources(tmp_path):
    from examples.ordinary_form_generator.spreadsheet import read_document

    (tmp_path / "not-a-sheet.txt").write_text('{"S","sample"}', encoding="utf-8")
    with pytest.raises(ValueError, match="standalone SpreadsheetDocument"):
        read_document({"file": "not-a-sheet.txt"}, tmp_path, "document")
    with pytest.raises(ValueError, match="alongside"):
        read_document({"file": "../elsewhere.txt"}, tmp_path, "document")
    with pytest.raises(ValueError, match="increments"):
        read_document({"grid": {"rowHeights": [3.1]}}, tmp_path, "document")
    cell = {"column": 1, "row": 0, "text": "duplicate"}
    with pytest.raises(ValueError, match="duplicate cell"):
        read_document({"grid": {"cells": [cell, cell]}}, tmp_path, "document")
