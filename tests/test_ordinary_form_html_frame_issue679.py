"""Verify ordinary HTML fields preserve their declared frame after packing."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _description(tmp_path, settings, *, kind="fieldHtml"):
    controls = []
    for index, frame in enumerate(settings):
        control = {"kind": kind, "name": f"Part{index}", "rect": [10, 10 + index * 36, 140, 38 + index * 36]}
        if frame is not None:
            control["frame"] = frame
        controls.append(control)
    path = tmp_path / "description.json"
    path.write_text(json.dumps({
        "version": 1, "title": "Frames", "size": [180, 240], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return path


def test_html_frame_round_trip(tmp_path):
    source = _description(tmp_path, [
        None,
        {"type": "standard"},
        {"type": "none", "thickness": 1},
        {"type": "single", "thickness": 3},
        {"type": "topLine", "thickness": 1},
    ])
    artifact = generate(source, tmp_path / "out")
    rows = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    configs = [rows[f"Main/Part{index}"]["raw"][2] for index in range(5)]
    default = configs[0][4]
    assert default == ["3", "1", ["-18"], "0", "0", "0"]
    assert configs[1] == configs[0]
    pen = "48312c09-257f-4b29-b280-284dd89efc1e"
    for config, (kind, thickness) in zip(configs[2:], [("0", "1"), ("1", "3"), ("7", "1")], strict=True):
        assert config[4] == ["3", "0", ["0"], kind, thickness, "0", pen]
        assert config[:4] + config[5:] == configs[0][:4] + configs[0][5:]


@pytest.mark.parametrize(("frame", "error"), [
    ({"type": "missing"}, "expected standard, none, single or topLine"),
    ({"type": "single"}, "expected a positive 32-bit integer"),
    ({"type": "single", "thickness": True}, "expected a positive 32-bit integer"),
    ({"type": "none", "thickness": 0}, "expected a positive 32-bit integer"),
    ({"type": "standard", "thickness": 1}, "standard frame uses the platform thickness"),
])
def test_invalid_html_frame_fails_before_writing(tmp_path, frame, error):
    description = _description(tmp_path, [frame])
    with pytest.raises(ValueError, match=error):
        generate(description, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_html_frame_does_not_change_table_document_frames(tmp_path):
    description = _description(tmp_path, [{"type": "none", "thickness": 1}], kind="tableField")
    with pytest.raises(ValueError, match="unsupported keys: frame"):
        generate(description, tmp_path / "out")
