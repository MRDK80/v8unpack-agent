"""Re-extract sibling anchors, their reverse indices and original control IDs."""

import json

import pytest
from v8unpack import helper
from v8unpack.v8unpack import extract

from examples.ordinary_form_generator.generate import generate


def _label(name, left):
    return {"name": name, "kind": "label", "title": name, "rect": [left, 10, left + 10, 20]}


def _source(folder):
    source = _label("Source", 25)
    source["anchors"] = {
        "left": {"control": "TARGET", "edge": "right", "offset": 5},
        "right": [{"edge": "right", "offset": -65}, {"control": "Target", "edge": "right", "offset": 15}],
        "top": {"control": "Source", "edge": "bottom", "offset": -10},
    }
    last = _label("Last", 29)
    last["anchors"] = {"left": [None, {"control": "Source", "edge": "left", "offset": 4}]}
    panel = {
        "name": "Tabs", "kind": "panel", "rect": [0, 0, 20, 20],
        "pages": [{"name": "Inner", "title": "Inner", "controls": [_label("Inside", 2)]}],
    }
    spec = {
        "version": 1, "title": "Test", "size": [100, 60], "attributes": [], "module": "demo.bsl",
        "pages": [
            {"name": "Main", "title": "Main", "controls": [panel, source, _label("Target", 10)]},
            {"name": "More", "title": "More", "controls": [last]},
        ],
    }
    path = folder / "form.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    (folder / "demo.bsl").write_text("// Synthetic anchors\n", encoding="utf-8")
    return spec, path


def test_sibling_links_keep_both_slots_and_reverse_edges(tmp_path):
    _, path = _source(tmp_path)
    epf = generate(path, tmp_path / "build")
    output = tmp_path / "unpacked"
    scratch = tmp_path / "scratch"
    extract(str(epf), str(output), temp_dir=str(scratch), processes=1, options={"auto_include": False})
    uid = json.loads((output / "Form/MainForm/Form.id.json").read_text(encoding="utf-8-sig"))["uuid"]
    root, = helper.brace_file_read(str(scratch / "decode_stage_1" / "0" / f"{uid}.0"), "form")
    panel = root[1][2]
    tabs, source, target, last = panel[-1][1:]
    inside = tabs[-1][1]
    assert [raw[1] for raw in (tabs, inside, source, target, last)] == ["2", "3", "4", "5", "6"]
    assert source[-3][1:5] == ["25", "10", "35", "20"]
    assert source[-3][6][1] == ["2", "4", "1", "-10"]
    assert source[-3][8][1] == ["2", "5", "3", "5"]
    assert source[-3][9] == ["0", ["2", "0", "3", "-65"], ["2", "5", "3", "15"]]
    assert last[-3][8] == ["0", ["2", "-1", "6", "0"], ["2", "4", "2", "4"]]
    assert target[-3][12:18] == ["0", "0", "0", "2", ["0", "4", "2"], ["0", "4", "3"]]
    assert source[-3][12:18] == ["0", "1", ["0", "4", "0"], "1", ["0", "6", "2"], "0"]
    assert panel[1][1][2:7] == ["0", "0", "0", "1", ["0", "4", "3"]]
    assert last[-3][-5] == "1"


@pytest.mark.parametrize("target", ["Missing", "Inside"])
def test_unknown_or_nested_target_fails_before_build(tmp_path, target):
    spec, path = _source(tmp_path)
    spec["pages"][0]["controls"][1]["anchors"]["left"]["control"] = target
    path.write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown control .* in this panel"):
        generate(path, tmp_path / "build")
    assert not (tmp_path / "build").exists()


@pytest.mark.parametrize(("edge", "other", "distance"), [
    ("left", "right", 10), ("right", "left", -10), ("top", "bottom", 10), ("bottom", "top", -10),
])
def test_one_sibling_anchor_moves_the_opposite_edge_at_fixed_extent(tmp_path, edge, other, distance):
    spec, path = _source(tmp_path)
    source = spec["pages"][0]["controls"][1]
    source["anchors"] = {edge: {"control": "Target", "edge": edge, "offset": 5}}
    path.write_text(json.dumps(spec), encoding="utf-8")
    epf = generate(path, tmp_path / "build")
    form = epf.parent / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(form.read_text(encoding="utf-8-sig"))["data"]
    raw = data["Main/Source"]["raw"]
    codes = ["top", "bottom", "left", "right"]
    assert raw[-3][6 + codes.index(other)][1] == ["2", raw[1], str(codes.index(edge)), str(distance)]


def test_literal_slots_preserve_free_edge_and_one_reverse_entry(tmp_path):
    spec, path = _source(tmp_path)
    source = spec["pages"][0]["controls"][1]
    link = {"control": "Target", "edge": "right", "offset": 5}
    source["anchors"] = {"left": [link, link], "top": [dict(link, edge="top"), None]}
    path.write_text(json.dumps(spec), encoding="utf-8")
    epf = generate(path, tmp_path / "build")
    form = epf.parent / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(form.read_text(encoding="utf-8-sig"))["data"]
    source_raw = data["Main/Source"]["raw"]
    target_raw = data["Main/Target"]["raw"]
    free = ["0", ["2", "-1", "6", "0"], ["2", "-1", "6", "0"]]
    assert source_raw[-3][7] == source_raw[-3][9] == free
    assert target_raw[-3][12:18] == [
        "1", ["0", source_raw[1], "0"], "0", "0", "1", ["0", source_raw[1], "2"],
    ]
