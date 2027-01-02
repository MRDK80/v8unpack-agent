"""Preserve the CatalogList root row and the hierarchy column independently."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_CATALOG_LIST = "a62ba6b7-07de-48f6-8ca0-cf9d1ffc1321"


def _source(tmp_path, settings, *, catalog=True):
    metadata = tmp_path / "Catalogs"
    metadata.mkdir()
    (metadata / "Sample.xml").write_text(f"""
<MetaDataObject>
  <Catalog>
    <InternalInfo>
      <GeneratedType name="CatalogList.Sample"><TypeId>{_CATALOG_LIST}</TypeId></GeneratedType>
    </InternalInfo>
    <Properties><Name>Sample</Name></Properties>
  </Catalog>
</MetaDataObject>
""", encoding="utf-8")
    controls = []
    domain = {"kind": "reference", "name": "CatalogList.Sample"} if catalog else "valueTree"
    for index, (root, column) in enumerate(settings):
        controls.append({
            "kind": "table", "name": f"Grid{index}", "attribute": "Rows",
            "rect": [4, 25 * index, 158, 25 * index + 20],
            "staticColumns": [{"name": "Name", "title": "Name", "width": 15, **column}],
            **root,
        })
    doc = {
        "version": 1, "title": "Sample", "size": [165, 140], "module": "module.bsl",
        "attributes": [{"name": "Rows", "type": domain}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }
    source = tmp_path / "description.json"
    source.write_text(json.dumps(doc), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def test_catalog_root_row_and_hierarchy_column_are_independent(tmp_path):
    settings = [
        ({"tree": True}, {"showHierarchy": False}),
        ({"tree": False}, {"showHierarchy": True}),
        ({"tree": True}, {"showHierarchy": True}),
        ({}, {}),
    ]
    artifact = generate(_source(tmp_path, settings), tmp_path / "out", tmp_path)
    elements = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(elements.read_bytes())["data"]
    grids = [data[f"Main/Grid{index}"]["raw"][2] for index in range(len(settings))]
    providers = [grid[3][1] for grid in grids]
    assert [provider[1] for provider in providers] == ["1", "0", "1", "0"]
    assert providers[0][2:] == providers[1][2:] == providers[2][2:] == providers[3][2:]
    headers = [grid[2][1][23][1][1][1][1] for grid in grids]
    flags = [int(header[9]) for header in headers]
    assert flags == [flags[0], flags[0] | 1, flags[0] | 1, flags[0]] and not flags[0] & 1


@pytest.mark.parametrize(("root", "column", "catalog", "error"), [
    ({"tree": True}, {}, False, "tree: requires a CatalogList provider"),
    ({"tree": 1}, {}, True, "tree: expected true or false"),
    ({}, {"showHierarchy": 1}, True, "showHierarchy: expected a boolean"),
])
def test_root_row_requires_catalog_list_and_boolean_flags(tmp_path, root, column, catalog, error):
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, [(root, column)], catalog=catalog), tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()
