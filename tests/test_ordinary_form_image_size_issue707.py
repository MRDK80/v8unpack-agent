"""Preserve the ordinary image's native picture sizing enum."""

import json
from base64 import b64decode

import pytest

from examples.ordinary_form_generator.generate import generate


def _description(tmp_path, controls):
    source = tmp_path / "description.json"
    doc = {
        "version": 1, "title": "Image sizing", "size": [340, 180], "module": "module.bsl", "attributes": [],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }
    source.write_text(json.dumps(doc), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def test_image_size_modes_preserve_the_native_record(tmp_path):
    modes = ("actual", "stretch", "proportional", "tile", "auto", "actualUnscaled", None)
    controls = []
    for index, mode in enumerate(modes):
        image = {"kind": "image", "name": f"Image{index}", "rect": [10, 10, 330, 170]}
        if mode is not None:
            image["imageSizeMode"] = mode
        controls.append(image)
    artifact = generate(_description(tmp_path, controls), tmp_path / "out")
    elements = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(elements.read_bytes())["data"]
    default = data["Main/Image6"]["raw"][2][1]
    for index, code in enumerate(("0", "1", "2", "3", "4", "5", "0")):
        raw = data[f"Main/Image{index}"]["raw"]
        assert raw[2][1] == [*default[:2], code, *default[3:]]
        assert list(map(int, raw[-3][1:5])) == [10, 10, 330, 170]


def test_size_mode_keeps_embedded_picture_and_border_color(tmp_path):
    png = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==")
    (tmp_path / "probe.png").write_bytes(png)
    control = {
        "kind": "image", "name": "ImageProbe", "rect": [10, 10, 330, 170],
        "picture": {"file": "probe.png"}, "borderColor": {"rgb": [29, 114, 236]},
    }
    source = _description(tmp_path, [control])

    def record(folder):
        artifact = generate(source, tmp_path / folder)
        data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
        return data["Main/ImageProbe"]["raw"]

    actual = record("actual")
    control["imageSizeMode"] = "stretch"
    _description(tmp_path, [control])
    stretch = record("stretch")
    assert actual[2][1][2] == "0"
    assert stretch[2][1][2] == "1"
    assert [*actual[2][1][:2], *actual[2][1][3:]] == [*stretch[2][1][:2], *stretch[2][1][3:]]
    assert b64decode(stretch[2][1][4][7][0][0].removeprefix("#base64:")) == png
    assert stretch[2][1][0][6] == ["3", "0", ["15495709"]]


@pytest.mark.parametrize(("kind", "mode", "message"), [
    ("image", "wide", "imageSizeMode: expected one of"),
    ("image", None, "imageSizeMode: expected one of"),
    ("button", "actual", "imageSizeMode"),
])
def test_image_size_mode_checks_values_and_control_kind(tmp_path, kind, mode, message):
    control = {"kind": kind, "name": "ImageProbe", "rect": [10, 10, 330, 170], "imageSizeMode": mode}
    with pytest.raises(ValueError, match=message):
        generate(_description(tmp_path, [control]), tmp_path / "out")
    assert not (tmp_path / "out").exists()
