"""Transfer repeated wire names, native IDs and cross-page order independently."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _label(name, key, title, rect):
    return {"kind": "label", "name": name, "key": key, "title": title, "rect": rect}


def _source(tmp_path):
    first = _label("Caption", "Cash", "Cash", [6, 6, 106, 38])
    second = _label("Caption", "Journals", "Journals", [6, 293, 298, 311])
    nested = _label("Caption", "Production", "Production", [3, 5, 116, 22])
    panel = {
        "kind": "panel", "name": "Body", "rect": [10, 25, 350, 390],
        "pages": [{"name": "Output", "title": "Output", "controls": [nested]}],
    }
    document = {
        "version": 1, "title": "Sample", "size": [400, 420], "attributes": [], "module": "module.bsl",
        "pages": [
            {"name": "", "title": "Header", "controls": [first, second]},
            {"name": "", "title": "Lines", "controls": []},
            {"name": "Details", "title": "Details", "controls": [panel]},
        ],
        "nativeControlIds": [
            {"key": "Cash", "id": 70}, {"key": "Body", "id": 85},
            {"key": "Production", "id": 1744}, {"key": "Journals", "id": 1677},
        ],
    }
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return document


def _write(tmp_path, document):
    source = tmp_path / "description.json"
    source.write_text(json.dumps(document), encoding="utf-8")
    return source


def test_preserve_native_control_identity_and_page_slots(tmp_path):
    artifact = generate(_write(tmp_path, _source(tmp_path)), tmp_path / "out")
    path = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    elements = json.loads(path.read_bytes())
    data = elements["data"]
    assert data["-pages-"] == ["@0", "@1", "Details"]
    assert [data[key]["raw"][1][2][1] for key in ("@0", "@1")] == ['"Header"', '"Lines"']
    assert data["@0"]["raw"][6] == data["@1"]["raw"][6] == '""'
    assert [(node["page"], node["name"]) for node in elements["tree"]] == [
        ("@0", "@70"), ("Details", "Body"), ("@0", "@1677"),
    ]
    child, = elements["tree"][1]["child"]
    assert (child["page"], child["name"]) == ("Output", "Caption")
    expected = [
        ("@0/@70", "70", "Cash", [6, 6, 106, 38], "0"),
        ("@0/@1677", "1677", "Journals", [6, 293, 298, 311], "0"),
        ("Details/Body/Output/Caption", "1744", "Production", [3, 5, 116, 22], "0"),
    ]
    for key, element_id, title, rect, slot in expected:
        entry = data[key]
        raw = entry["raw"]
        assert entry["id"] == raw[1] == element_id
        assert raw[-2][1] == '"Caption"'
        assert raw[2][1][2][2][1] == f'"{title}"'
        assert list(map(int, raw[-3][1:5])) == rect
        assert raw[-3][-5] == slot


@pytest.mark.parametrize(("replacement", "error"), [
    ({"key": "Journals", "id": 70}, "duplicate native control ID"),
    ({"key": "Journals", "id": True}, "expected a positive element ID"),
    ({"key": "Unknown", "id": 1677}, "unknown control key"),
    ({"key": "Cash", "id": 1677}, "duplicate name 'Cash'"),
])
def test_native_control_identity_rejects_ambiguous_mappings(tmp_path, replacement, error):
    document = _source(tmp_path)
    document["nativeControlIds"][-1] = replacement
    with pytest.raises(ValueError, match=error):
        generate(_write(tmp_path, document), tmp_path / "out")
    assert not (tmp_path / "out").exists()
