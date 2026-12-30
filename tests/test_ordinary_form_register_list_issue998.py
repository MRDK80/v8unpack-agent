"""Preserve an unbound accounting register list beside an ordinary bound list."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_LIST = "AccountingRegisterList.Sample"
_TYPE = "a170373d-c9c3-4295-af68-404750f0cabf"


def _source(folder, provider):
    (folder / "Sample.xml").write_text(f"""
    <MetaDataObject><AccountingRegister>
      <InternalInfo><GeneratedType name="{_LIST}" category="List">
        <TypeId>{_TYPE}</TypeId>
      </GeneratedType></InternalInfo>
      <Properties><Name>Sample</Name></Properties>
    </AccountingRegister></MetaDataObject>
    """, encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    source = folder / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "", "size": [240, 150], "module": "module.bsl",
        "attributes": [{"name": "Rows", "type": {"kind": "reference", "name": _LIST}}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "Movements", "provider": provider, "rect": [10, 10, 225, 65]},
            {"kind": "table", "name": "Bound", "attribute": "Rows", "rect": [10, 75, 225, 135]},
        ]}],
    }), encoding="utf-8")
    return source


def test_standalone_accounting_register_list(tmp_path):
    artifact = generate(_source(tmp_path, _LIST), tmp_path / "out", tmp_path)
    form = artifact.parent / "repeat/Form/MainForm"
    tables = json.loads((form / "Form.elem.json").read_bytes())["data"]
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    bindings = dict(layout[2][3][1:])
    for name, flag in [("Movements", "0"), ("Bound", "1")]:
        table = tables[f"Main/{name}"]
        assert (table["id"] in bindings) == (name == "Bound")
        assert table["raw"][2][1] == ['"Pattern"', ['"#"', _TYPE]]
        assert table["raw"][2][3] == [
            "3d98de7a-e9b4-4676-b7b0-78bf54cea449", ["1", ["1", "0"], ["3", "1", ["0", flag]]],
        ]


@pytest.mark.parametrize("provider", ["AccountingRegisterList.Missing", "AccountingRegisterRecordSet.Sample"])
def test_standalone_register_requires_known_list(tmp_path, provider):
    with pytest.raises(ValueError, match="provider"):
        generate(_source(tmp_path, provider), tmp_path / "out", tmp_path)
