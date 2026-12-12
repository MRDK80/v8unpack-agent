"""Verify the ordinary spreadsheet field uses its own BSL action slot."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _description(tmp_path, handler, *, define_handler=True):
    child = {"kind": "tableField", "name": "Child", "pageSize": [80, 60], "placement": {
        "start": [0, 0, 0, 0], "end": [1, 1, 0, 0],
    }}
    sheet = {"kind": "tableField", "name": "Sheet", "rect": [10, 10, 160, 110], "controls": [child]}
    if handler:
        for control in (sheet, child):
            control["events"] = {"onDrillDown": handler}
    path = tmp_path / "description.json"
    path.write_text(json.dumps({
        "version": 1, "title": "Sheets", "size": [180, 130], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [sheet]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text(
        "Процедура LocalMarker(Элемент, Расшифровка, СтандартнаяОбработка)\nКонецПроцедуры\n"
        if define_handler else "", encoding="utf-8",
    )
    return path


def _record(tmp_path, handler, directory):
    epf = generate(_description(tmp_path, handler), tmp_path / directory)
    repeat = epf.parent / "repeat/Form/MainForm/Form.elem.json"
    return json.loads(repeat.read_bytes())["data"]["Main/Sheet"]["raw"]


def test_spreadsheet_drill_down_survives_round_trip_on_both_placements(tmp_path):
    assigned = _record(tmp_path, "LocalMarker", "assigned")
    omitted = _record(tmp_path, None, "omitted")
    for record in (assigned, assigned[-1][1]):
        events = record[2][17]
        assert events[0] == "1"
        assert events[1][0] == "1"
        assert events[1][2][:2] == ["3", '"LocalMarker"']
        record[2][17] = ["0"]
    assert assigned == omitted


def test_missing_drill_down_handler_fails_before_writing(tmp_path):
    path = _description(tmp_path, "LocalMarker", define_handler=False)
    with pytest.raises(ValueError, match=r"events\.onDrillDown: procedure 'LocalMarker' missing"):
        generate(path, tmp_path / "out")
    assert not (tmp_path / "out").exists()
