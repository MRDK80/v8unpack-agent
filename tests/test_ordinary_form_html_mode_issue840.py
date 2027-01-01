"""Preserve the ordinary HTML field mode through EPF packing."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _description(tmp_path, controls):
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "HTML mode", "size": [180, 160], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def test_html_mode_round_trip(tmp_path):
    source = _description(tmp_path, [
        {"kind": "fieldHtml", "name": "Default", "rect": [10, 10, 140, 38]},
        {"kind": "fieldHtml", "name": "Editor", "rect": [10, 46, 140, 74], "htmlMode": "edit"},
        {"kind": "fieldHtml", "name": "Browser", "rect": [10, 82, 140, 110], "htmlMode": "view"},
    ])
    artifact = generate(source, tmp_path / "out")
    rows = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    default, editor, browser = (rows[f"Main/{name}"]["raw"][2] for name in ("Default", "Editor", "Browser"))
    assert editor == default
    assert default[5] == "2"
    assert browser[5] == "1"
    assert browser[:5] + browser[6:] == default[:5] + default[6:]


def test_html_tail_token_roundtrips_independently_of_html_mode(tmp_path):
    source = _description(tmp_path, [
        {"kind": "fieldHtml", "name": "Default", "rect": [10, 10, 140, 38], "htmlMode": "view"},
        {"kind": "fieldHtml", "name": "Explicit", "rect": [10, 46, 140, 74],
         "htmlMode": "view", "htmlTailToken": "1"},
    ])
    artifact = generate(source, tmp_path / "out")
    rows = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    default = rows["Main/Default"]["raw"][2]
    explicit = rows["Main/Explicit"]["raw"][2]
    assert default[:6] == explicit[:6]
    assert default[5:] == ["1", "0"]
    assert explicit[5:] == ["1", "1"]


@pytest.mark.parametrize("token", [1, True, None, "2", "01"])
def test_html_tail_token_rejects_unverified_values(tmp_path, token):
    source = _description(tmp_path, [
        {"kind": "fieldHtml", "name": "Part", "rect": [10, 10, 140, 38], "htmlTailToken": token},
    ])
    with pytest.raises(ValueError, match="htmlTailToken: expected"):
        generate(source, tmp_path / "out")


@pytest.mark.parametrize(("kind", "mode", "error"), [
    ("fieldHtml", True, "expected view or edit"),
    ("fieldHtml", None, "expected view or edit"),
    ("fieldHtml", "browse", "expected view or edit"),
    ("textDocumentField", "view", "unsupported keys: htmlMode"),
])
def test_html_mode_rejects_unsupported_values_and_controls(tmp_path, kind, mode, error):
    source = _description(tmp_path, [
        {"kind": kind, "name": "Part", "rect": [10, 10, 140, 38], "htmlMode": mode},
    ])
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()
