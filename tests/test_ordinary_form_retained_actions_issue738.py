"""Preserve explicit unresolved field and command actions on imported forms."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, field_handler, command_handler):
    source = tmp_path / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Actions", "size": [180, 90], "module": "module.bsl",
        "attributes": [{"name": "EditValue", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "field", "name": "Edit", "attribute": "EditValue", "rect": [4, 4, 130, 23],
             "events": {"onBeginChoice": field_handler}},
            {"kind": "commandPanel", "name": "Bar", "rect": [4, 26, 176, 65], "commands": [
                {"name": "Run", "title": "Run", "handler": command_handler},
            ]},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("// No corresponding procedures\n", encoding="utf-8")
    return source


def test_explicit_missing_handlers_survive_pack_and_extract(tmp_path):
    source = _source(tmp_path, {"unresolved": "OldChoice"}, {"unresolved": "OldCommand"})
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm"
    nodes = json.loads((repeat / "Form.elem.json").read_bytes())["data"]
    event = nodes["Main/Edit"]["raw"][2][4][1]
    assert event[0] == "2" and event[2][1] == '"OldChoice"'
    commands = nodes["Main/Bar"]["raw"][2][1][7]
    assert commands[5][4][1] == '"OldCommand"'
    assert (repeat / "Form.obj.bsl").read_text(encoding="utf-8-sig") == "// No corresponding procedures\n"


@pytest.mark.parametrize(("field_handler", "command_handler", "path"), [
    ("OldChoice", {"unresolved": "OldCommand"}, r"events\.onBeginChoice"),
    ({"unresolved": "OldChoice"}, "OldCommand", r"commands\[0\]\.handler"),
])
def test_string_names_still_require_a_procedure(tmp_path, field_handler, command_handler, path):
    source = _source(tmp_path, field_handler, command_handler)
    with pytest.raises(ValueError, match=path + r": procedure .* missing"):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("invalid", [{}, {"unresolved": ""}, {"unresolved": 1}, {"unresolved": "Run", "extra": 1}])
def test_unresolved_object_requires_one_valid_identifier(tmp_path, invalid):
    source = _source(tmp_path, invalid, {"unresolved": "OldCommand"})
    with pytest.raises(ValueError):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()
