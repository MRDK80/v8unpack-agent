"""The standard Value column uses the value list table provider's pattern."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_MODULE = "// Generated value list controls\n"
_VALUE_LIST = "4772b3b4-f4a3-49c0-a1a5-8cb5961511a3"


def _source(folder, data_type, settings):
    attributes, controls = [], []
    for index, fields in enumerate(settings):
        name = f"Grid{index}"
        attribute = f"Rows{index}"
        attributes.append({"name": attribute, "type": data_type})
        controls.append({
            "kind": "table", "name": name, "attribute": attribute,
            "rect": [10, 10 + index * 64, 190, 65 + index * 64], **fields,
        })
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Rows", "size": [200, 320], "module": "module.bsl",
        "attributes": attributes, "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text(_MODULE, encoding="utf-8")
    return source


def test_standard_column_editor_pattern_is_independent_of_row_order_and_bound_domain(tmp_path):
    source = _source(tmp_path, "valueList", [
        {"editorType": "string"}, {},
        {"editorType": "valueList"}, {"editorType": []},
        {"editorType": [{"kind": "string", "length": 12, "mode": "variable"}, "valueList"]},
    ])
    artifact = generate(source, tmp_path / "out")
    files = artifact.parent / "repeat/Form/MainForm"
    assert (files / "Form.obj.bsl").read_text(encoding="utf-8-sig") == _MODULE
    elements = json.loads((files / "Form.elem.json").read_bytes())["data"]
    configs = [elements[f"Main/Grid{index}"]["raw"][2] for index in range(5)]
    assert all(config[1] == ['"Pattern"', ['"#"', _VALUE_LIST]] for config in configs)
    assert [config[3][1] for config in configs] == [
        ["2", ['"Pattern"', ['"S"']], "1"],
        ["2", ['"Pattern"'], "1"],
        ["2", ['"Pattern"', ['"#"', _VALUE_LIST]], "1"],
        ["2", ['"Pattern"'], "1"],
        ["2", ['"Pattern"', ['"S"', "12", "1"], ['"#"', _VALUE_LIST]], "1"],
    ]


@pytest.mark.parametrize(("domain", "editor", "error"), [
    ("valueTree", "string", r"\.editorType: requires a valueList table provider"),
    ("valueList", "unknown", r"\.editorType: unsupported type"),
    ("valueList", None, r"\.editorType: unsupported type"),
])
def test_bad_standard_column_type_fails_before_build(tmp_path, domain, editor, error):
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, domain, [{"editorType": editor}]), tmp_path / "out")
    assert not (tmp_path / "out").exists()
