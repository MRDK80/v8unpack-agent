"""Preserve an empty attribute domain separately from an omitted editor domain."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.type_patterns import owner_domain


def _source(folder, controls, attributes):
    spec = {
        "version": 1, "title": "Sample", "size": [180, 90], "module": "demo.bsl",
        "attributes": attributes, "pages": [{"name": "Page", "title": "", "controls": controls}],
    }
    source = folder / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (folder / "demo.bsl").write_text("// Synthetic empty Pattern\n", encoding="utf-8")
    return source


def _control(kind, name, attribute, **options):
    return {"name": name, "kind": kind, "attribute": attribute, "rect": [1, 1, 65, 16], **options}


def test_empty_and_typed_attributes_keep_independent_editor_domains(tmp_path):
    source = _source(tmp_path, [
        _control("label", "Display", "Mixed", title="Value"),
        _control("selectField", "Pick", "Mixed"),
        _control("field", "Free", "Mixed"),
        _control("field", "FreeEditor", "Typed", editorType=[]),
        _control("field", "TypedEditor", "Mixed", editorType="string"),
        _control("field", "Inherited", "Typed"),
    ], [{"name": "Mixed", "type": []}, {"name": "Typed", "type": "number"}, {"name": "Unbound", "type": []}])
    epf = generate(source, tmp_path / "build")
    form = epf.parent / "repeat/Form/MainForm/Form.elem.json"
    result = json.loads(form.read_text(encoding="utf-8-sig"))
    props = {p["name"]: p["raw"][-1] for p in result["props"]}
    empty = ['"Pattern"']
    assert props["Mixed"] == props["Unbound"] == empty
    assert props["Typed"] == ['"Pattern"', ['"N"']]
    controls = result["data"]
    for name in ("Display", "Pick", "Free", "TypedEditor"):
        assert controls["Page/" + name]["prop"] == "Mixed"
    for name in ("FreeEditor", "Inherited"):
        assert controls["Page/" + name]["prop"] == "Typed"
    for name, pattern in [("Free", empty), ("FreeEditor", empty), ("TypedEditor", ['"Pattern"', ['"S"']]),
                          ("Inherited", props["Typed"])]:
        assert controls["Page/" + name]["raw"][2][1] == pattern


def test_unbound_input_controls_keep_values_and_events_on_the_controls(tmp_path):
    source = _source(tmp_path, [
        {"kind": "selectField", "name": "Pick", "rect": [1, 1, 65, 16],
         "events": {"onChange": "PickChanged"}},
        {"kind": "field", "name": "Text", "rect": [1, 18, 65, 33],
         "editorType": "string", "events": {"onChange": "TextChanged"}},
        {"kind": "field", "name": "Untyped", "rect": [1, 35, 65, 50]},
        {"kind": "checkBox", "name": "Flag", "title": "Flag", "rect": [1, 52, 65, 67],
         "events": {"onChange": "FlagChanged"}},
    ], [])
    (tmp_path / "demo.bsl").write_text(
        "Процедура PickChanged(Элемент)\nКонецПроцедуры\n"
        "Процедура TextChanged(Элемент)\nКонецПроцедуры\n"
        "Процедура FlagChanged(Элемент)\nКонецПроцедуры\n", encoding="utf-8"
    )
    epf = generate(source, tmp_path / "build")
    result = json.loads((epf.parent / "repeat/Form/MainForm/Form.elem.json").read_text(encoding="utf-8-sig"))
    assert [prop["name"] for prop in result["props"]] == ["ОбработкаОбъект"]
    for name in ("Pick", "Text", "Untyped", "Flag"):
        assert "prop" not in result["data"]["Page/" + name]
    assert result["data"]["Page/Untyped"]["raw"][2][1] == ['"Pattern"']
    assert result["data"]["Page/Text"]["raw"][2][1] == ['"Pattern"', ['"S"']]


def test_checkbox_preserves_boolean_and_numeric_attribute_patterns(tmp_path):
    controls = [
        _control("checkBox", "LogicalFlag", "LogicalValue", title="Logical"),
        _control("checkBox", "NumericFlag", "NumericValue", title="Numeric"),
    ]
    attrs = [{"name": "LogicalValue", "type": "boolean"}, {"name": "NumericValue", "type": "number"}]
    epf = generate(_source(tmp_path, controls, attrs), tmp_path / "build")
    elements = json.loads((epf.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    domains = {item["name"]: item["raw"][-1] for item in elements["props"]}
    for name, binding, pattern in [("LogicalFlag", "LogicalValue", "B"), ("NumericFlag", "NumericValue", "N")]:
        assert elements["data"][f"Page/{name}"]["prop"] == binding
        assert domains[binding] == ['"Pattern"', [f'"{pattern}"']]


@pytest.mark.parametrize(("kind", "type_spec", "error"), [
    ("table", [], "no ordinary table provider"),
    ("checkBox", [], "requires a boolean attribute"),
    ("selectField", "valueTable", "valueTable requires a table control"),
])
def test_control_with_incompatible_domain_fails_before_build(tmp_path, kind, type_spec, error):
    options = {"title": "Check"} if kind == "checkBox" else {}
    source = _source(tmp_path, [_control(kind, "Test", "Value", **options)], [{"name": "Value", "type": type_spec}])
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "build")
    assert not (tmp_path / "build").exists()


def test_empty_column_type_remains_invalid(tmp_path):
    col = {"name": "Cell", "title": "Cell", "type": []}
    source = _source(tmp_path, [_control("table", "Grid", "Data", columns=[col])], [{"name": "Data", "type": "valueTable"}])
    with pytest.raises(ValueError, match="expected a scalar column type"):
        generate(source, tmp_path / "build")
    assert not (tmp_path / "build").exists()


def test_owner_attribute_distinguishes_empty_type_from_missing_type(tmp_path):
    folder = tmp_path / "Reports"
    folder.mkdir()
    (folder / "Demo.xml").write_text(
        "<MetaDataObject><Report><Properties><Name>Demo</Name></Properties><ChildObjects>"
        "<Attribute><Properties><Name>Mixed</Name><Type/></Properties></Attribute>"
        "<Attribute><Properties><Name>Missing</Name></Properties></Attribute>"
        "</ChildObjects></Report></MetaDataObject>", encoding="utf-8",
    )
    assert owner_domain("Report.Demo", "Mixed", tmp_path, "type") == ()
    with pytest.raises(ValueError, match="no type for metadata attribute"):
        owner_domain("Report.Demo", "Missing", tmp_path, "type")
