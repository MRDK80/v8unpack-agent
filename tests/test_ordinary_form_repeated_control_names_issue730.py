"""Preserve repeated native names while references use distinct declaration keys."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, *, on_same_page=False, same_key=False, target="SecondField"):
    first = {"kind": "field", "name": "Entry", "attribute": "Before", "rect": [4, 4, 120, 25], "key": "FirstField"}
    second = {"kind": "field", "name": "Entry", "attribute": "After", "rect": [4, 28, 120, 48], "key": "SecondField"}
    observed = {"kind": "label", "name": "Follow", "title": "Linked", "rect": [123, 28, 175, 48],
                "anchors": {"left": {"edge": "right", "offset": 3, "control": target}}}
    if same_key:
        second["key"] = "FirstField"
    controls = [{
        "name": "BeforePage", "title": "Before", "controls": [first, second] if on_same_page else [first],
    }, {
        "name": "AfterPage", "title": "After", "controls": [observed] if on_same_page else [second, observed],
    }]
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Sample", "size": [180, 90], "module": "module.bsl",
        "attributes": [{"name": "Before", "type": "string"}, {"name": "After", "type": "date"}],
        "pages": controls,
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def test_repeated_control_names_preserve_both_bindings_and_reference_target(tmp_path):
    artifact = generate(_source(tmp_path), tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm"
    recovered = json.loads((repeat / "Form.elem.json").read_bytes())["data"]
    first = recovered["BeforePage/Entry"]
    second = recovered["AfterPage/Entry"]
    linked = recovered["AfterPage/Follow"]["raw"][-3]
    assert first["id"] != second["id"]
    assert first["raw"][-2][1] == second["raw"][-2][1] == '"Entry"'
    assert first["prop"] == "Before" and second["prop"] == "After"
    assert first["raw"][-3][-5] == "0" and second["raw"][-3][-5] == "1"
    assert linked[8][1] == ["2", second["id"], "3", "3"]


@pytest.mark.parametrize(("options", "error"), [
    ({"on_same_page": True}, "duplicate name 'Entry'"),
    ({"same_key": True}, "duplicate name 'FirstField'"),
    ({"target": "Entry"}, "unknown control 'Entry' in this panel"),
])
def test_control_keys_require_unambiguous_scoped_paths(tmp_path, options, error):
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, **options), tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_table_keys_resolve_current_rows_and_native_action_sources(tmp_path):
    source = tmp_path / "description.json"
    pages = []
    attrs = []
    for side in ("First", "Second"):
        key = f"{side}Table"
        attribute = f"{side}Rows"
        attrs.append({"name": attribute, "type": "valueTable"})
        pages.append({"name": side, "title": side, "controls": [
            {"name": "Rows", "key": key, "kind": "table", "attribute": attribute,
             "rect": [4, 34, 160, 90]},
            {"name": "Toolbar", "key": f"{side}Toolbar", "kind": "commandPanel",
             "rect": [4, 4, 160, 27], "commands": [],
             "actionSource": {"sourceId": 71 if side == "First" else 115}},
            {"name": "Active", "key": f"{side}Field", "kind": "field", "rect": [4, 96, 160, 114],
             "attribute": {"currentRow": key.lower(), "path": [42], "type": "string"}},
        ]})
    source.write_text(json.dumps({
        "version": 1, "title": "Sample", "size": [180, 130], "module": "module.bsl",
        "attributes": attrs, "pages": pages,
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    artifact = generate(source, tmp_path / "out", native_controls={71: "FirstTable", 115: "SecondTable"})
    repeat = artifact.parent / "repeat/Form/MainForm"
    recovered = json.loads((repeat / "Form.elem.json").read_bytes())["data"]
    bindings = dict(json.loads((repeat / "Form.json").read_bytes())["form"][0][0][2][3][1:])
    for side in ("First", "Second"):
        table = recovered[f"{side}/Rows"]
        assert recovered[f"{side}/Toolbar"]["raw"][4][2] == table["id"]
        assert bindings[recovered[f"{side}/Active"]["id"]][1:4] == [["-2"], [table["id"]], ["0"]]
    assert recovered["First/Rows"]["id"] != recovered["Second/Rows"]["id"]


@pytest.mark.parametrize("shared_rows", [False, True])
def test_repeated_table_columns_require_distinct_bindings(tmp_path, shared_rows):
    source = tmp_path / "description.json"
    pages = []
    for side in ("First", "Second"):
        table = {"name": "Grid", "key": f"{side}Grid", "kind": "table", "attribute": f"{side}Rows",
                 "rect": [4, 4, 160, 90]}
        if side == "First" or not shared_rows:
            table["columns"] = [{"name": "Value", "title": side, "type": "string"}]
        else:
            table["attribute"] = "FirstRows"
        pages.append({"name": side, "title": side, "controls": [table]})
    source.write_text(json.dumps({
        "version": 1, "title": "Sample", "size": [180, 130], "module": "module.bsl",
        "attributes": [{"name": f"{side}Rows", "type": "valueTable"} for side in ("First", "Second")],
        "pages": pages,
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("// @DeclaredTables\n", encoding="utf-8")
    if shared_rows:
        with pytest.raises(ValueError, match=r"FirstGrid\.columns: repeated tables need distinct data attributes"):
            generate(source, tmp_path / "out")
        return

    artifact = generate(source, tmp_path / "out")
    module = artifact.parent / "repeat/Form/MainForm/Form.obj.bsl"
    bsl = module.read_text(encoding="utf-8-sig")
    for data in ("FirstRows", "SecondRows"):
        assert f'НРег(КандидатТаблицы.Данные) = НРег("{data}") Тогда' in bsl
    assert "КандидатТаблицы.Значение" not in bsl
    assert 'ЭлементыФормы["Grid"]' not in bsl


def test_initial_focus_resolves_repeated_control_key(tmp_path):
    source = _source(tmp_path)
    document = json.loads(source.read_text(encoding="utf-8"))
    document["initialFocus"] = "SecondField"
    source.write_text(json.dumps(document), encoding="utf-8")
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm"
    elements = json.loads((repeat / "Form.elem.json").read_bytes())["data"]
    form = json.loads((repeat / "Form.json").read_bytes())["form"][0][0]
    assert form[1][2][1][1][-10] == elements["AfterPage/Entry"]["id"]


@pytest.mark.parametrize(("setting", "value"), [("choiceMode", True), ("ownerFilter", "Owner")])
def test_named_catalog_table_settings_require_unique_native_name(tmp_path, setting, value):
    metadata = tmp_path / "Catalogs"
    metadata.mkdir()
    (metadata / "Sample.xml").write_text(
        '<MetaDataObject><Catalog><InternalInfo>'
        '<GeneratedType name="CatalogList.Sample"><TypeId>00000000-0000-4000-8000-000000000730</TypeId>'
        '</GeneratedType></InternalInfo><Properties><Name>Sample</Name></Properties></Catalog></MetaDataObject>',
        encoding="utf-8",
    )
    source = _source(tmp_path)
    document = json.loads(source.read_text(encoding="utf-8"))
    for page, key in zip(document["pages"], ("FirstGrid", "SecondGrid"), strict=True):
        page["controls"] = [{
            "name": "Grid", "key": key, "kind": "table",
            "provider": "CatalogList.Sample", "rect": [4, 4, 160, 80],
        }]
    document["pages"][0]["controls"][0][setting] = value
    source.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(ValueError, match=rf"FirstGrid\.{setting}: expected a unique native control name"):
        generate(source, tmp_path / "out", tmp_path)

    assert not (tmp_path / "out").exists()
