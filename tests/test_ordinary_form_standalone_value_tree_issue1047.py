"""Preserve an unbound value tree whose data is supplied by the form module."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_MODULE = "ЭлементыФормы.Grid.Данные = Новый ДеревоЗначений;\n"
_PATTERN = ['"Pattern"', ['"#"', "e603c0f2-92fb-4d47-8f38-a44a381cf235"]]
_PROVIDER = "9ab3fa70-d2e0-4e44-baac-730682272ed2"


@pytest.mark.parametrize(("source_key", "reorder_rows", "expected_flag"), [
    ("provider", False, "0"),
    ("provider", None, "1"),
    ("attribute", False, "0"),
    ("attribute", None, "1"),
])
def test_value_tree_round_trips_with_the_declared_binding(tmp_path, source_key, reorder_rows, expected_flag):
    bound = source_key == "attribute"
    table = {
        "kind": "table", "name": "Grid", "rect": [10, 10, 190, 100],
        source_key: "Rows" if bound else "valueTree",
    }
    if reorder_rows is not None:
        table["reorderRows"] = reorder_rows
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Rows", "size": [200, 120], "module": "module.bsl",
        "attributes": [{"name": "Rows", "type": "valueTree"}] if bound else [],
        "pages": [{"name": "Main", "title": "", "controls": [table]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text(_MODULE, encoding="utf-8")

    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm"
    elements = json.loads((repeat / "Form.elem.json").read_bytes())
    element = elements["data"]["Main/Grid"]
    form = json.loads((repeat / "Form.json").read_bytes())["form"][0][0]
    assert element["raw"][2][1] == _PATTERN
    assert element["raw"][2][3] == [_PROVIDER, ["4", "1", expected_flag, ["0"]]]
    binding = dict(form[2][3][1:]).get(element["id"])
    if bound:
        attribute = next(prop["id"] for prop in elements["props"] if prop["name"] == "Rows")
        assert binding == ["1", [attribute]]
    else:
        assert binding is None
    assert (repeat / "Form.obj.bsl").read_text(encoding="utf-8-sig") == _MODULE
