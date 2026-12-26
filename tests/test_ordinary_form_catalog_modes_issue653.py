"""Preserve independent initial flags for ordinary catalog lists."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_MODULE = "Перем Remembered;\n\nRemembered = Истина;\n"


def _spec(tmp_path, domain, settings, form_mode=None):
    if domain == "catalog":
        metadata = tmp_path / "Catalogs" / "Sample.xml"
        metadata.parent.mkdir(exist_ok=True)
        metadata.write_text("""<MetaDataObject>
          <Catalog><InternalInfo><GeneratedType name="CatalogList.Sample">
            <TypeId>d5269a84-46c1-450c-bc43-0ead82bbfb88</TypeId>
          </GeneratedType></InternalInfo><Properties><Name>Sample</Name></Properties></Catalog>
        </MetaDataObject>""", encoding="utf-8")
        domain = {"kind": "reference", "name": "CatalogList.Sample"}
    data = {
        "version": 1, "title": "Rows", "size": [400, 180], "module": "module.bsl",
        "mainAttribute": "PrimaryItems",
        "attributes": [{"name": "PrimaryItems", "type": domain}, {"name": "OtherItems", "type": domain}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "Primary", "attribute": "PrimaryItems", "rect": [10, 10, 150, 100],
             **settings[0]},
            {"kind": "table", "name": "Other", "attribute": "OtherItems", "rect": [155, 10, 290, 100],
             **settings[1]},
        ]}],
    }
    if form_mode is not None:
        data["choiceMode"] = form_mode
    source = tmp_path / "form.json"
    source.write_text(json.dumps(data), encoding="utf-8")
    (tmp_path / "module.bsl").write_text(_MODULE, encoding="utf-8")
    return source


def _unpack(artifact):
    form = artifact.parent / "repeat/Form/MainForm"
    tables = json.loads((form / "Form.elem.json").read_bytes())["data"]
    settings = [tables[f"Main/{name}"]["raw"][2][3][1] for name in ("Primary", "Other")]
    return settings, (form / "Form.obj.bsl").read_text(encoding="utf-8-sig")


def test_catalog_modes_keep_independent_table_settings_and_initialize_choice_order(tmp_path):
    original = _spec(tmp_path, "catalog", [{}, {}])
    old, old_bsl = _unpack(generate(original, tmp_path / "legacy", tmp_path))
    assert old_bsl == _MODULE
    source = _spec(tmp_path, "catalog", [
        {"hierarchicalView": False, "choiceMode": False},
        {"hierarchicalView": True, "choiceMode": True},
    ], form_mode=True)
    updated, bsl = _unpack(generate(source, tmp_path / "new", tmp_path))
    assert [settings[3] for settings in updated] == ["0", "1"]
    for previous, result in zip(old, updated, strict=True):
        result[3] = previous[3]
        assert result == previous
    assert bsl == _MODULE + """
РежимВыбора = Истина;
ЭлементыФормы["Primary"].РежимВыбора = Ложь;
ЭлементыФормы["Other"].РежимВыбора = Истина;
"""


@pytest.mark.parametrize(("domain", "settings", "form_mode", "error"), [
    ("catalog", {"hierarchicalView": 0}, None, r"\.hierarchicalView: expected"),
    ("catalog", {"choiceMode": None}, None, r"\.choiceMode: expected"),
    ("catalog", {}, "no", r"description\.choiceMode: expected"),
    ("valueTree", {"hierarchicalView": True}, None, r"require a CatalogList provider"),
    ("valueTable", {"choiceMode": False}, None, r"require a CatalogList provider"),
])
def test_bad_modes_fail_before_writing_outputs(tmp_path, domain, settings, form_mode, error):
    with pytest.raises(ValueError, match=error):
        generate(_spec(tmp_path, domain, [settings, {}], form_mode), tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()
