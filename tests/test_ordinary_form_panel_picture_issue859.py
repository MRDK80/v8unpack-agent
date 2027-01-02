"""Preserve panel background pictures and transparent picture fields."""

import json
from base64 import b64decode

from v8unpack.MetaDataObject.Form.FormElements27.FormElements27 import FormElements27

from examples.ordinary_form_generator.generate import generate

_PNG = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==")


def test_panel_background_picture_survives_round_trip_with_anchors_and_two_pages(tmp_path):
    (tmp_path / "gradient.png").write_bytes(_PNG)
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    decorated = {
        "kind": "image",
        "name": "Overlay",
        "rect": [0, 0, 50, 50],
        "anchors": {"bottom": {"edge": "bottom", "offset": 0}},
        "transparentBackground": True,
        "tabStop": False,
    }
    source = tmp_path / "source.json"
    source.write_text(json.dumps({
        "version": 1,
        "title": "Wallpapers",
        "size": [180, 90],
        "module": "module.bsl",
        "attributes": [],
        "pages": [{
            "name": "Main", "title": "", "controls": [
                {
                    "kind": "panel", "name": "Decorated", "rect": [0, 0, 50, 50],
                    "backgroundPicture": {"file": "gradient.png"},
                    "backgroundPictureSizeMode": "stretch",
                    "backgroundColor": {"styleItem": -10},
                    "pages": [
                        {"name": "First", "title": "", "controls": [decorated]},
                        {"name": "Second", "title": "", "controls": []},
                    ],
                },
                {
                    "kind": "panel", "name": "Plain", "rect": [60, 0, 110, 50],
                    "pages": [{"name": "First", "title": "", "controls": [
                        {"kind": "image", "name": "PlainImage", "rect": [0, 0, 20, 20]},
                    ]}],
                },
            ],
        }],
    }), encoding="utf-8")

    artifact = generate(source, tmp_path / "result")
    recovered = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(recovered.read_bytes())["data"]
    panel = data["Main/Decorated"]["raw"][2][1]
    plain_panel = data["Main/Plain"]["raw"][2][1]
    position = FormElements27.Panel.pages_offset(panel) - 3
    plain_position = FormElements27.Panel.pages_offset(plain_panel) - 3
    assert position != plain_position
    mode, picture = panel[position][1:3]
    assert mode == "1"
    assert picture[:3] == ["4", "3", ["0"]]
    assert b64decode(picture[7][0][0].removeprefix("#base64:")) == _PNG
    assert panel[0][2] == ["3", "3", ["-10"]]
    assert plain_panel[plain_position][1] == "1"
    assert plain_panel[plain_position][2][:3] == ["4", "0", ["0"]]
    assert plain_panel[0][2] == ["3", "4", ["0"]]
    overlay = data["Main/Decorated/First/Overlay"]["raw"][2][1]
    plain_image = data["Main/Plain/First/PlainImage"]["raw"][2][1]
    assert (overlay[0][5], overlay[6]) == ("1", "0")
    assert (plain_image[0][5], plain_image[6]) == ("0", "1")
