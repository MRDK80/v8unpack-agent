"""Verify ordinary label action and hyperlink survive independently."""

import json
from base64 import b64decode

import pytest

from examples.ordinary_form_generator.generate import generate


def _description(tmp_path, settings, module="Процедура Follow(Элемент)\nКонецПроцедуры\n"):
    controls = [
        {"kind": "label", "name": f"Part{index}", "title": f"Label {index}",
         "rect": [10, 10 + index * 36, 140, 38 + index * 36], **fields}
        for index, fields in enumerate(settings)
    ]
    path = tmp_path / "description.json"
    path.write_text(json.dumps({
        "version": 1, "title": "Label actions", "size": [180, 240], "module": "module.bsl",
        "attributes": [{"name": "Text", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text(module, encoding="utf-8")
    return path


def test_label_click_and_hyperlink_round_trip(tmp_path):
    event = {"onClick": "Follow"}
    source = _description(tmp_path, [
        {},
        {"hyperlink": True},
        {"events": event},
        {"events": event, "hyperlink": False, "attribute": "Text"},
    ])
    artifact = generate(source, tmp_path / "out")
    rows = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    configs = [rows[f"Main/Part{index}"]["raw"][2] for index in range(4)]
    assert [control[1][5] for control in configs] == ["0", "1", "1", "0"]
    assert configs[0][2] == configs[1][2] == ["0"]
    assert configs[2][2] == configs[3][2]
    assert configs[2][2][0] == "1"
    assert configs[2][2][1][:2] == ["0", "e1692cc2-605b-4535-84dd-28440238746c"]
    assert configs[2][2][1][2][:2] == ["3", '"Follow"']


def test_label_picture_position_does_not_change_click_or_idle_label(tmp_path):
    png = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==")
    (tmp_path / "icon.png").write_bytes(png)
    source = _description(tmp_path, [
        {"picture": {"file": "icon.png"}, "events": {"onClick": "Follow"}, "picturePosition": position}
        for position in ("left", "top", "right")
    ] + [{"picture": {"file": "icon.png"}, "picturePosition": "right"}])
    artifact = generate(source, tmp_path / "out")
    rows = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    for index, position_code in enumerate(("1", "2", "3", "3")):
        raw = rows[f"Main/Part{index}"]["raw"]
        assert raw[2][1][11] == position_code
        assert raw[2][1][12][2][:3] == ["4", "3", ["0"]]
        assert raw[2][1][5] == ("1" if index < 3 else "0")
        assert raw[2][2][0] == ("1" if index < 3 else "0")
        if index < 3:
            assert raw[2][2][1][2][:2] == ["3", '"Follow"']


@pytest.mark.parametrize(("fields", "error"), [
    ({"events": {"onClick": "Missing"}}, r"\.onClick: procedure 'Missing' missing"),
    ({"hyperlink": 1}, r"\.hyperlink: expected true or false"),
])
def test_invalid_label_action_fails_before_writing(tmp_path, fields, error):
    path = _description(tmp_path, [fields])
    with pytest.raises(ValueError, match=error):
        generate(path, tmp_path / "out")
    assert not (tmp_path / "out").exists()
