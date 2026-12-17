"""Preserve images and picture references on three ordinary form controls."""

import json
from base64 import b64decode

import pytest

from examples.ordinary_form_generator.generate import generate

_PNG = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==")
_COMMON = "e415c6ef-e96d-4c48-b075-995ce909260d"
_TYPES = ("button", "image", "label")


def _source(folder, settings):
    form = folder / "form.json"
    controls = []
    for index, (kind, fields) in enumerate(zip(_TYPES, settings, strict=True)):
        control = {"kind": kind, "name": f"Part{index}", "rect": [10, 10 + index * 64, 190, 65 + index * 64]}
        if kind != "image":
            control["title"] = "Example"
        controls.append({**control, **fields})
    form.write_text(json.dumps({
        "version": 1, "title": "Pictures", "size": [200, 320], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return form


def _metadata(folder):
    objects = folder / "CommonPictures"
    objects.mkdir()
    (objects / "Icon.xml").write_text(
        f'<MetaDataObject><CommonPicture uuid="{_COMMON}"><Properties><Name>Icon</Name>'
        '</Properties></CommonPicture></MetaDataObject>', encoding="utf-8",
    )


def _images(folder, settings, variant):
    artifact = generate(_source(folder, settings), folder / variant, folder)
    form = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    rows = json.loads(form.read_bytes())["data"]
    button, image, label = (rows[f"Main/Part{i}"]["raw"] for i in range(3))
    return button[2][1][8], image[2][1][4], label[2][1][12][2]


def test_images_can_be_embedded_and_linked_independently(tmp_path):
    _metadata(tmp_path)
    (tmp_path / "asset.png").write_bytes(_PNG)
    button, image, label = _images(tmp_path, [
        {"picture": {"file": "asset.png"}},
        {"picture": {"commonPicture": "Icon"}},
        {"picture": {"standardId": -9}},
    ], "first")
    assert button[:3] == ["4", "3", ["0"]]
    assert b64decode(button[7][0][0].removeprefix("#base64:")) == _PNG
    assert image[:3] == ["4", "1", ["0", _COMMON]]
    assert label[:3] == ["4", "1", ["-9"]]

    button, image, label = _images(tmp_path, [
        {},
        {"picture": {"pictureId": _COMMON, "file": "asset.png", "transparentPixel": [0, -1]}},
        {"picture": {"file": "asset.png"}},
    ], "second")
    assert button[:3] == ["4", "0", ["0"]]
    assert image[:3] == ["4", "3", ["0", _COMMON]]
    assert image[4:7] == ["0", "-1", "1"]
    assert label[:3] == ["4", "3", ["0"]]
    for control in (image, label):
        assert b64decode(control[7][0][0].removeprefix("#base64:")) == _PNG


@pytest.mark.parametrize(("picture", "error"), [
    ({}, r"expected a picture file or reference"),
    ({"file": "../escape.png"}, r"expected a filename alongside the description"),
    ({"file": "bad.png"}, r"expected a BMP, GIF, ICO, JPEG or PNG picture"),
    ({"standardId": True}, r"expected a negative built-in picture ID"),
    ({"file": "bad.png", "transparentPixel": [0, -2]}, r"expected two coordinates"),
    ({"pictureId": "invalid"}, r"expected a picture UUID"),
    ({"pictureId": _COMMON, "standardId": -9}, r"expected a single picture reference"),
])
def test_bad_picture_is_rejected_before_writing(tmp_path, picture, error):
    (tmp_path / "bad.png").write_text("not a picture", encoding="utf-8")
    source = _source(tmp_path, [{"picture": picture}, {}, {}])
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_image_does_not_remove_a_label_binding(tmp_path):
    source = _source(tmp_path, [{}, {}, {"picture": {"standardId": -9}, "attribute": "Value"}])
    doc = json.loads(source.read_bytes())
    doc["attributes"] = [{"name": "Value", "type": "string"}]
    source.write_text(json.dumps(doc), encoding="utf-8")
    artifact = generate(source, tmp_path / "out")
    form = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    label = json.loads(form.read_bytes())["data"]["Main/Part2"]
    assert label["prop"] == "Value"
    assert label["raw"][2][1][12][2][:3] == ["4", "1", ["-9"]]
