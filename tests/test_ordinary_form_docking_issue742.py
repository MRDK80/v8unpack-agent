"""Preserve ordinary form docking permission independently of its module."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


@pytest.mark.parametrize(("options", "encoded"), [({}, "4"), ({"allowDocking": False}, "4"), ({"allowDocking": True}, "2")])
def test_form_layout_preserves_docking_permission(tmp_path, options, encoded):
    source = tmp_path / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Docking", "size": [150, 75], "module": "form.bsl", "attributes": [],
        "pages": [{"name": "Main", "title": "", "controls": []}], **options,
    }), encoding="utf-8")
    module = "СоединяемоеОкно = Истина;\n"
    (tmp_path / "form.bsl").write_text(module, encoding="utf-8")
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm"
    form = json.loads((repeat / "Form.json").read_bytes())["form"][0][0]
    assert form[6] == encoded
    assert (repeat / "Form.obj.bsl").read_text(encoding="utf-8-sig") == module


@pytest.mark.parametrize("value", [None, 0, 1, "true", [], {}])
def test_form_docking_permission_requires_boolean(tmp_path, value):
    source = tmp_path / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Docking", "size": [150, 75], "module": "form.bsl", "attributes": [],
        "pages": [{"name": "Main", "title": "", "controls": []}], "allowDocking": value,
    }), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("", encoding="utf-8")
    with pytest.raises(ValueError, match="description.allowDocking: expected a boolean"):
        generate(source, tmp_path / "out")
