"""Preserve frame colors independently of action records."""

import json
from base64 import b64decode

import pytest

from examples.ordinary_form_generator.generate import generate


def _description(tmp_path, colors, kinds=("button", "image")):
    controls = []
    for index, (kind, color) in enumerate(zip(kinds, colors, strict=True)):
        control = {
            "kind": kind, "name": f"Part{index}",
            "rect": [10, 10 + index * 36, 140, 38 + index * 36],
        }
        if kind in {"button", "label"}:
            control["title"] = "Example"
        if kind == "button":
            control["events"] = {"onClick": "Press"}
        control.update(color)
        controls.append(control)
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Colors", "size": [180, 130], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("Процедура Press(Элемент)\nКонецПроцедуры\n", encoding="utf-8")
    return source


def _records(tmp_path, colors, variant):
    artifact = generate(_description(tmp_path, colors), tmp_path / variant)
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    return [data[f"Main/Part{index}"]["raw"] for index in range(2)]


def test_border_color_changes_only_its_slot(tmp_path):
    omitted = _records(tmp_path, [{}, {}], "omitted")
    assert _records(tmp_path, [{"borderColor": "auto"}] * 2, "auto") == omitted
    rgb = {"borderColor": {"rgb": [29, 114, 236]}}
    style = {"borderColor": {"styleItem": -22}}
    for index, colors in enumerate(([rgb, style], [style, rgb])):
        actual = _records(tmp_path, colors, f"colors{index}")
        for control, color in zip(actual, colors, strict=True):
            appearance = control[2][1][0]
            expected = ["3", "0", ["15495709"]] if color == rgb else ["3", "3", ["-22"]]
            assert appearance[6] == expected
            appearance[6] = ["3", "4", ["0"]]
        assert actual == omitted


def test_border_color_keeps_pictures_and_button_action(tmp_path):
    image = b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg==")
    (tmp_path / "asset.png").write_bytes(image)
    source = _description(tmp_path, [{}, {}])
    document = json.loads(source.read_text())
    button, picture = document["pages"][0]["controls"]
    button["picture"] = {"standardId": -9}
    picture["picture"] = {"file": "asset.png"}

    def records(variant, colors):
        button["borderColor"], picture["borderColor"] = colors
        source.write_text(json.dumps(document), encoding="utf-8")
        artifact = generate(source, tmp_path / variant)
        data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
        return [data[f"Main/Part{index}"]["raw"] for index in range(2)]

    default = records("default-with-pictures", ["auto", "auto"])
    colored = records("colored-with-pictures", [{"rgb": [29, 114, 236]}, {"styleItem": -22}])
    assert default[0][2][1][8][:3] == ["4", "1", ["-9"]]
    assert colored[0][2][1][8] == default[0][2][1][8]
    assert b64decode(colored[1][2][1][4][7][0][0].removeprefix("#base64:")) == image
    assert colored[1][2][1][4] == default[1][2][1][4]
    for record in colored:
        record[2][1][0][6] = ["3", "4", ["0"]]
    assert colored == default


@pytest.mark.parametrize(("color", "error"), [
    ({}, "expected auto, rgb or styleItem"),
    ({"rgb": [1, 2]}, "expected 3 nonnegative integers"),
    ({"rgb": [1, 2, True]}, "expected 3 nonnegative integers"),
    ({"rgb": [1, 2, 256]}, "expected three integers from 0 to 255"),
    ({"styleItem": 0}, "expected a negative built-in style identifier"),
    ({"styleItem": True}, "expected a negative built-in style identifier"),
])
def test_bad_border_color_fails_before_writing(tmp_path, color, error):
    source = _description(tmp_path, [{"borderColor": color}, {}])
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "invalid")
    assert not (tmp_path / "invalid").exists()


def test_border_color_is_specific_to_button_and_image(tmp_path):
    source = _description(tmp_path, [{"borderColor": "auto"}], kinds=("label",))
    with pytest.raises(ValueError, match="unsupported keys: borderColor"):
        generate(source, tmp_path / "invalid")
