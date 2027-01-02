"""Preserve the exact initial list-display code in ordinary table records."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, settings):
    controls = [
        {"kind": "table", "name": f"Grid{index}", "attribute": "Rows",
         "rect": [4, 25 * index, 158, 25 * index + 20], **options}
        for index, options in enumerate(settings)
    ]
    doc = {
        "version": 1, "title": "Sample", "size": [165, 140], "module": "module.bsl",
        "attributes": [{"name": "Rows", "type": "valueTable"}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }
    source = tmp_path / "description.json"
    source.write_text(json.dumps(doc), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def test_initial_list_display_preserves_native_codes(tmp_path):
    settings = [{"initialListDisplay": value} for value in (0, 1, 2, 4294967295)] + [{}]
    artifact = generate(_source(tmp_path, settings), tmp_path / "out")
    elements = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(elements.read_bytes())["data"]
    grids = [data[f"Main/Grid{index}"]["raw"][2] for index in range(len(settings))]
    assert [grid[2][1][20] for grid in grids] == ["0", "1", "2", "4294967295", "0"]
    for grid in grids:
        assert grid[2][1][22] == "1"
        assert grid[3] == grids[0][3]
        assert grid[4] == grids[0][4]


@pytest.mark.parametrize("value", [-1, 3, 4294967296, True, None, "start"])
def test_tabular_field_rejects_unknown_initial_list_display(tmp_path, value):
    with pytest.raises(ValueError, match="initialListDisplay: expected 0, 1, 2 or 4294967295"):
        generate(_source(tmp_path, [{"initialListDisplay": value}]), tmp_path / "out")
    assert not (tmp_path / "out").exists()
