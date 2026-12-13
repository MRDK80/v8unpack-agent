"""Preserve the relative picture position on bound and unbound ordinary labels."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, controls):
    spec = {"version": 1, "title": "Label pictures", "size": [160, 90], "module": "module.bsl",
            "attributes": [{"name": "Text", "type": "string"}],
            "pages": [{"name": "Main", "title": "", "controls": controls}]}
    source = tmp_path / "description.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def test_label_picture_position_preserves_default_and_data_binding(tmp_path):
    controls = [
        {"kind": "label", "name": name, "title": "Label", "rect": [10, 4, 150, 70], **settings}
        for name, settings in (
            ("Default", {}), ("Left", {"picturePosition": "left"}),
            ("Top", {"picturePosition": "top"}),
            ("Right", {"picturePosition": "right"}),
            ("Bound", {"picturePosition": "top", "attribute": "Text"}),
        )
    ]
    artifact = generate(_source(tmp_path, controls), tmp_path / "out")
    file = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(file.read_bytes())["data"]
    default, left, top, right, bound = (
        data[f"Main/{name}"] for name in ("Default", "Left", "Top", "Right", "Bound")
    )
    style = default["raw"][2][1]
    assert style[11] == "1"
    assert left["raw"][2][1] == style
    assert top["raw"][2][1] == [*style[:11], "2", *style[12:]]
    assert right["raw"][2][1] == [*style[:11], "3", *style[12:]]
    assert bound["raw"][2][1][11] == "2"
    assert bound["prop"] == "Text"


@pytest.mark.parametrize(("kind", "position"), [("label", "diagonal"), ("label", 2), ("button", "top")])
def test_label_picture_position_rejects_invalid_values_and_wrong_kind(tmp_path, kind, position):
    input_ = _source(tmp_path, [{"name": "Sample", "kind": kind, "title": "Label", "rect": [10, 4, 150, 70],
                                 "picturePosition": position}])
    with pytest.raises(ValueError, match="picturePosition"):
        generate(input_, tmp_path / "out")
    assert not (tmp_path / "out").exists()
