"""Preserve ordinary tab orders independently of IDs, geometry and spreadsheet placement."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

MODULE = """Процедура PressPush(Кнопка)
КонецПроцедуры
"""


def _source(folder, controls):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1,
        "title": "Порядок обхода",
        "size": [250, 180],
        "module": "form.bsl",
        "attributes": [{"name": "First", "type": "string"}, {"name": "Second", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }, ensure_ascii=False), encoding="utf-8")
    (folder / "form.bsl").write_text(MODULE, encoding="utf-8")
    return source


def _recover(epf):
    folder = epf.parent / "repeat/Form/MainForm"
    elements = json.loads((folder / "Form.elem.json").read_bytes())
    layout = json.loads((folder / "Form.json").read_bytes())["form"][0][0]
    assert (folder / "Form.obj.bsl").read_text(encoding="utf-8-sig") == MODULE
    return elements, layout[2][3]


def test_tab_order_changes_only_v8_placement_slot(tmp_path):
    controls = [
        {"kind": "field", "name": "A", "attribute": "First", "rect": [10, 50, 180, 77],
         "anchors": {"bottom": {"control": "B", "edge": "top", "offset": -8}}},
        {"kind": "field", "name": "B", "attribute": "Second", "rect": [10, 90, 180, 117]},
        {"kind": "button", "name": "Push", "title": "Push", "rect": [10, 9, 180, 35],
         "events": {"onClick": "PressPush"}},
        {"kind": "label", "name": "Caption", "title": "Legacy", "rect": [10, 125, 180, 154]},
    ]
    baseline, old_bindings = _recover(generate(_source(tmp_path, controls), tmp_path / "baseline"))
    for control, order in zip(controls[:3], (40, -2147483648, 40), strict=True):
        control["tabOrder"] = order
    rebuilt, bindings = _recover(generate(_source(tmp_path, controls), tmp_path / "ordered"))
    assert [element["name"] for element in rebuilt["tree"]] == ["A", "B", "Push", "Caption"]
    assert old_bindings == bindings
    assert [rebuilt["data"][f"Main/{control['name']}"]["raw"][-3][-3] for control in controls] == [
        "40", "-2147483648", "40", "3",
    ]
    for control in controls:
        placement = rebuilt["data"][f"Main/{control['name']}"]["raw"][-3]
        placement[-3] = "3"
    assert rebuilt["data"] == baseline["data"]
    assert rebuilt["tree"] == baseline["tree"]


@pytest.mark.parametrize("extra_page", [False, True])
def test_initial_focus_uses_current_control_id_without_changing_tab_order(tmp_path, extra_page):
    controls = [
        {"kind": "field", "name": "Text", "attribute": "First", "rect": [10, 10, 170, 35], "tabOrder": 1},
        {"kind": "field", "name": "Selected", "attribute": "Second", "rect": [10, 50, 170, 75], "tabOrder": 2},
    ]
    source = _source(tmp_path, controls)
    document = json.loads(source.read_text(encoding="utf-8"))
    if extra_page:
        document["pages"].append({"name": "Extra", "title": "Extra", "controls": []})
    source.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    baseline = generate(source, tmp_path / "baseline")
    document["initialFocus"] = "selected"
    source.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    rebuilt = generate(source, tmp_path / "focused")

    def layout(epf):
        file = epf.parent / "repeat/Form/MainForm/Form.json"
        return json.loads(file.read_bytes())["form"][0][0]

    before, after = layout(baseline), layout(rebuilt)
    target_elements, bindings = _recover(rebuilt)
    panel = after[1][2][1][1]
    assert panel[-10:-7] == [target_elements["data"]["Main/Selected"]["id"], "5", "64"]
    assert before[1][2][1][1][-10] == "4294967295"
    panel[-10] = "4294967295"
    assert before == after
    baseline_elements, baseline_bindings = _recover(baseline)
    # Each external processing has its own generated object type ID.
    baseline_elements["props"][0]["raw"][5][1][1] = target_elements["props"][0]["raw"][5][1][1]
    assert baseline_elements == target_elements
    assert baseline_bindings == bindings


def test_initial_focus_requires_a_declared_control(tmp_path):
    source = _source(tmp_path, [])
    document = json.loads(source.read_text(encoding="utf-8"))
    document["initialFocus"] = "Absent"
    source.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(ValueError, match=r"initialFocus: expected a declared control"):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def _sheet():
    panel = {
        "kind": "panel", "name": "Panel", "pageSize": [90, 40],
        "placement": {"start": [0, 0, 2, 4], "end": [1, 1, 3, 5], "parameters": [1, 0, 2, 8]},
        "pages": [{"name": "Inside", "title": "", "controls": [
            {"kind": "field", "name": "Inner", "attribute": "First", "rect": [4, 4, 70, 30],
             "tabOrder": 2147483647},
        ]}],
    }
    return {"kind": "tableField", "name": "Sheet", "rect": [0, 0, 210, 150],
            "tabOrder": -1, "controls": [panel]}


def test_sheet_v3_panel_keeps_placement_and_its_v8_child_has_order(tmp_path):
    elements, bindings = _recover(generate(_source(tmp_path, [_sheet()]), tmp_path / "ordered"))
    raw = elements["data"]["Main/Sheet"]["raw"]
    assert raw[-3][0] == "8" and raw[-3][-3] == "-1"
    count, panel = raw[-1]
    assert count == "1"
    assert panel[-3] == ["3", "0", "0", "2", "4", "1", "1", "3", "5", "0", "1", "1", "0", "2", "8"]
    count, inner = panel[-1]
    assert count == "1"
    assert inner[-3][0] == "8" and inner[-3][-3] == "2147483647"
    assert [inner[1], ["1", ["2"]]] in bindings


def test_rejects_tab_order_on_sheet_placement(tmp_path):
    sheet = _sheet()
    sheet["controls"][0]["tabOrder"] = 6
    with pytest.raises(ValueError, match=r"controls\[0\]: unsupported keys: tabOrder"):
        generate(_source(tmp_path, [sheet]), tmp_path / "ordered")
    assert not (tmp_path / "ordered").exists()


@pytest.mark.parametrize("value", [None, False, True, 0, 1.0, "2", "auto", -2147483649, 2147483648])
def test_rejects_noncanonical_order_before_build(tmp_path, value):
    label = {"kind": "label", "name": "Caption", "title": "Text", "rect": [10, 10, 100, 25], "tabOrder": value}
    with pytest.raises(ValueError, match=r"tabOrder: expected a nonzero signed 32-bit integer"):
        generate(_source(tmp_path, [label]), tmp_path / "ordered")
    assert not (tmp_path / "ordered").exists()
