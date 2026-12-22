"""Preserve the observed settings composer table selector and provider."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_COMPOSER = "cab0d12b-3c88-4993-8edc-8c3827cadc7d"
_STRUCTURE = "3c72ff56-7e04-4385-bc03-92d4bd6c351c"
_PROVIDER = "64bbd0e1-5ca6-4df7-aeb6-7a8e825ea9d1"


def _source(folder, binding):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Settings composer", "size": [240, 150],
        "module": "module.bsl",
        "attributes": [{"name": "Composer", "type": "dcsset:SettingsComposer"}],
        "pages": [{"name": "Main", "title": "", "controls": [{
            "kind": "table", "name": "Structure", "attribute": binding,
            "rect": [10, 10, 210, 135],
        }]}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize("terminal", [{}, {"type": {"typeId": _STRUCTURE}}])
def test_settings_composer_structure_round_trips(tmp_path, terminal):
    binding = {"root": "Composer", "path": [0], **terminal}
    artifact = generate(_source(tmp_path, binding), tmp_path / "out")
    repeat = artifact.parent / "repeat"
    form = repeat / "Form/MainForm"
    elements = json.loads((form / "Form.elem.json").read_bytes())
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    copyinfo = json.loads((repeat / "ExternalDataProcessor.json").read_bytes())["copyinfo"][0][3]
    composer = next(item for item in elements["props"] if item["name"] == "Composer")
    table = elements["data"]["Main/Structure"]
    assert composer["raw"][-1] == ['"Pattern"', ['"#"', _COMPOSER]]
    assert [table["id"], ["2", [composer["id"]], ["0"]]] in layout[2][3]
    assert table["raw"][2][1] == ['"Pattern"', ['"#"', _STRUCTURE]]
    assert table["raw"][2][3] == [_PROVIDER, ["3", "1", "0"]]
    assert [["0"], _COMPOSER, ["0"]] in copyinfo


@pytest.mark.parametrize(("binding", "error"), [
    ("Composer", r"attribute: no ordinary table provider"),
    ({"root": "Composer", "path": [1]}, r"attribute\.type: specify the terminal domain"),
    ({"root": "Composer", "path": [0], "type": "valueTable"},
     r"attribute\.type: does not match terminal metadata member"),
])
def test_settings_composer_requires_the_confirmed_selector_and_type(tmp_path, binding, error):
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, binding), tmp_path / "out")
    assert not (tmp_path / "out").exists()
