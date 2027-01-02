"""Round-trip the keyboard traversal flag of an ordinary image field."""

import json

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate


def _write_form(folder, controls):
    source = folder / "form.json"
    (folder / "form.bsl").write_text("", encoding="utf-8")
    source.write_text(json.dumps({
        "version": 1,
        "title": "Image traversal",
        "size": [240, 150],
        "module": "form.bsl",
        "attributes": [],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    return source


def test_image_tab_stop_changes_only_the_image_focus_flag(tmp_path):
    image = {"kind": "image", "name": "Illustration", "rect": [10, 10, 40, 40], "tabOrder": 4}
    label = {"kind": "label", "name": "Caption", "title": "Illustration", "rect": [50, 10, 150, 40]}

    def elements(variant, control):
        source = _write_form(tmp_path, [control, label])
        artifact = generate(source, tmp_path / variant)
        path = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
        return json.loads(path.read_bytes())["data"]

    default = elements("default", image)
    included = elements("included", {**image, "tabStop": True})
    skipped = elements("skipped", {**image, "tabStop": False})
    assert included == default
    expected = default["Main/Illustration"]["raw"][2][1]
    actual = skipped["Main/Illustration"]["raw"][2][1]
    assert (expected[6], actual[6]) == ("1", "0")
    actual[6] = expected[6]
    assert skipped == default


@pytest.mark.parametrize(("extra", "error"), [
    ({"tabStop": 0}, r"\.tabStop: expected true or false"),
    ({"kind": "label", "title": "Label", "tabStop": False}, "unsupported keys: tabStop"),
])
def test_image_tab_stop_rejects_an_invalid_value_or_kind(tmp_path, extra, error):
    source = _write_form(tmp_path, [{"kind": "image", "name": "Item", "rect": [0, 0, 20, 20], **extra}])
    with pytest.raises(ValueError, match=error):
        load_description(source)
