"""Tab display is independent of page structure in the root and in panels."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate

MODES = (
    "hidden", "top", "bottom", "leftVertical", "rightVertical",
    "leftHorizontal", "rightHorizontal", "topScrollable", "topMultiline",
)


def _pages(prefix, total):
    return [{"name": f"{prefix}{index}", "title": f"Page {index}", "controls": []}
            for index in range(total)]


def _source(folder, total, root_mode, nested_mode, in_sheet):
    panel = {"kind": "panel", "name": "Nested", "pages": _pages("Inner", total)}
    if nested_mode is not None:
        panel["tabDisplay"] = nested_mode
    if in_sheet:
        panel["pageSize"] = [175, 75]
        panel["placement"] = {"start": [0, 0, 5, 5], "end": [1, 1, 40, 40]}
        control = {"kind": "tableField", "name": "Sheet", "rect": [4, 4, 185, 90], "controls": [panel]}
    else:
        panel["rect"] = [4, 4, 185, 90]
        control = panel
    pages = _pages("Outer", total)
    pages[0]["controls"] = [control]
    data = {"version": 1, "title": "Tab display", "size": [400, 200],
            "attributes": [], "pages": pages, "module": "form.bsl"}
    if root_mode is not None:
        data["tabDisplay"] = root_mode
    source = folder / "form.json"
    source.write_text(json.dumps(data), encoding="utf-8")
    (folder / "form.bsl").write_text("", encoding="utf-8")
    return source


def _styles(folder, variant, total, root_mode=None, nested_mode=None, in_sheet=False):
    artifact = generate(_source(folder, total, root_mode, nested_mode, in_sheet), folder / variant)
    output = artifact.parent / "repeat/Form/MainForm"
    layout = json.loads((output / "Form.json").read_bytes())["form"][0][0][1][2][1][1]
    records = json.loads((output / "Form.elem.json").read_bytes())["data"]
    if in_sheet:
        record = records["Outer0/Sheet"]["raw"][-1][1]
    else:
        record = records["Outer0/Nested"]["raw"]
    return layout, record[2][1]


@pytest.mark.parametrize("in_sheet", [False, True])
def test_tab_display_does_not_change_pages(tmp_path, in_sheet):
    baseline = _styles(tmp_path, "legacy", 2, in_sheet=in_sheet)
    assert [record[9] for record in baseline] == ["1", "1"]
    for index, mode in enumerate(MODES):
        nested = len(MODES) - index - 1
        actual = _styles(tmp_path, mode, 2, mode, MODES[nested], in_sheet=in_sheet)
        expected = deepcopy(baseline)
        expected[0][9] = str(index)
        expected[1][9] = str(nested)
        assert actual == expected


def test_single_page_is_hidden_by_default_and_can_explicitly_show_tabs(tmp_path):
    assert [style[9] for style in _styles(tmp_path, "legacy", 1)] == ["0", "0"]
    assert [style[9] for style in _styles(tmp_path, "top", 1, "top", "top")] == ["1", "1"]


@pytest.mark.parametrize(("root", "nested"), [(0, None), (None, True), ("unknown", None)])
def test_tab_display_requires_a_mode(tmp_path, root, nested):
    path = _source(tmp_path, 2, root, nested, in_sheet=False)
    with pytest.raises(ValueError, match=r"tabDisplay: expected one of"):
        load_description(path)
