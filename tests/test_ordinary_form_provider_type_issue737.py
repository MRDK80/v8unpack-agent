"""Preserve a separately serialized ordinary table provider and binding type."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(folder, **extra):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Independent provider", "size": [180, 95], "module": "form.bsl",
        "attributes": [{"name": "Text", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "Grid", "rect": [10, 10, 165, 79], "attribute": "Text", **extra},
        ]}],
    }), encoding="utf-8")
    (folder / "form.bsl").write_text("// No initialization\n", encoding="utf-8")
    return source


def test_bound_table_provider_is_separate_from_attribute_pattern(tmp_path):
    artifact = generate(_source(tmp_path, providerType="valueTable"), tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    elements = json.loads(repeat.read_bytes())
    table = elements["data"]["Main/Grid"]
    assert table["prop"] == "Text"
    props = {item["name"]: item["raw"][-1] for item in elements["props"]}
    assert table["raw"][2][1] == props["Text"] == ['"Pattern"', ['"S"']]
    assert table["raw"][2][3] == ["342cf854-134c-42bb-8af9-a2103d5d9723", ["5", "0", "0", "1"]]


@pytest.mark.parametrize(("options", "message"), [
    ({}, r"attribute: no ordinary table provider"),
    ({"providerType": "boolean"}, r"providerType: no ordinary table provider"),
    ({"providerType": "valueTable", "columns": [{"name": "Column", "title": "Column", "type": "string"}]},
     "columns: declared value-table columns require valueTable"),
])
def test_provider_type_does_not_replace_the_bound_attribute_type(tmp_path, options, message):
    with pytest.raises(ValueError, match=message):
        generate(_source(tmp_path, **options), tmp_path / "out")
    assert not (tmp_path / "out").exists()
