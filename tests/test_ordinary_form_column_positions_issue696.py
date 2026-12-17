"""Verify compound column position is independent from column order."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _description(tmp_path, settings):
    source = tmp_path / "description.json"
    columns = [
        {"name": f"Column{index}", "title": f"Column {index}", "width": 12, **fields}
        for index, fields in enumerate(settings)
    ]
    source.write_text(json.dumps({
        "version": 1, "title": "Column positions", "size": [180, 90], "module": "module.bsl",
        "attributes": [{"name": "Rows", "type": "valueTable"}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "Grid", "attribute": "Rows", "rect": [4, 4, 150, 80],
             "staticColumns": columns},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def _headers(tmp_path, settings, variant):
    artifact = generate(_description(tmp_path, settings), tmp_path / variant)
    form = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    rows = json.loads(form.read_bytes())["data"]
    block = rows["Main/Grid"]["raw"][2][2][1][23]
    return [record[1][1][1] for record in block[1:]]


def test_static_column_positions_change_only_the_position_slot(tmp_path):
    baseline = _headers(tmp_path, [{}] * 4, "baseline")
    headers = _headers(tmp_path, [{"position": value} for value in ("newColumn", "nextRow", "sameColumn")] + [{}], "actual")
    assert [header[5] for header in headers] == ["0", "1", "2", "3"]
    assert [header[26] for header in headers] == ["0", "1", "2", "0"]
    for header in headers:
        header[26] = "0"
    assert headers == baseline


def test_invalid_column_position_fails_before_writing(tmp_path):
    source = _description(tmp_path, [{"position": 1}])
    with pytest.raises(ValueError, match=r"position: expected newColumn, nextRow or sameColumn"):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()
