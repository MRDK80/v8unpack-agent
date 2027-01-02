"""Typed 0-27 controls, including checked owner bindings and editor overrides."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

CATALOG_TYPE = "da479075-0d5f-4269-a94a-2399d8b63d01"
ENUM_TYPE = "871a1d16-9480-4d33-b348-21633eb61645"
SHORT_TEXT = {"kind": "string", "length": 10, "mode": "variable"}


def _metadata(root, folder, kind, name, extra):
    directory = root / folder
    directory.mkdir(exist_ok=True, parents=True)
    (directory / f"{name}.xml").write_text(
        f"<MetaDataObject><{kind}><Properties><Name>{name}</Name></Properties>"
        f"{extra}</{kind}></MetaDataObject>",
        encoding="utf-8",
    )


def _ref_extra(kind, name, uid):
    return (
        f'<InternalInfo><GeneratedType name="{kind}Ref.{name}"><TypeId>{uid}</TypeId>'
        "</GeneratedType></InternalInfo>"
    )


def _source(tmp_path):
    root = tmp_path / "metadata"
    _metadata(root, "Catalogs", "Catalog", "Price", _ref_extra("Catalog", "Price", CATALOG_TYPE))
    _metadata(root, "Enums", "Enum", "Kind", _ref_extra("Enum", "Kind", ENUM_TYPE))
    _metadata(
        root, "Catalogs", "Catalog", "Contract",
        "<ChildObjects><Attribute><Properties><Name>Enabled</Name><Type><Type>xs:boolean</Type>"
        "</Type></Properties></Attribute><Attribute><Properties><Name>Percentage</Name>"
        "<Type><Type>xs:decimal</Type><NumberQualifiers><Digits>5</Digits><FractionDigits>2</FractionDigits>"
        "<AllowedSign>Nonnegative</AllowedSign></NumberQualifiers></Type></Properties></Attribute>"
        "<Attribute><Properties><Name>PriceKind</Name><Type><Type>cfg:CatalogRef.Price</Type>"
        "<Type>cfg:EnumRef.Kind</Type></Type></Properties></Attribute></ChildObjects>",
    )
    ref = {"kind": "reference", "name": "CatalogRef.Price"}
    enum = {"kind": "reference", "name": "EnumRef.Kind"}
    attributes = [
        {"name": "Caption", "type": SHORT_TEXT},
        {"name": "PriceKind", "type": [ref, enum], "source": "PriceKind"},
        {"name": "Enabled", "type": "boolean", "source": "Enabled"},
        {
            "name": "Amount", "type": {"kind": "number", "digits": 5, "fraction": 2, "sign": "nonnegative"},
            "source": "Percentage",
        },
        {"name": "TermDate", "type": {"kind": "date", "parts": "date"}},
        {"name": "Kind", "type": enum},
    ]
    controls = [
        {"name": "Text", "kind": "field", "attribute": "Caption", "rect": [1, 1, 40, 20]},
        {"name": "PriceField", "kind": "field", "attribute": "PriceKind", "rect": [1, 21, 40, 40]},
        {"name": "PriceMirror", "kind": "field", "attribute": "PriceKind", "rect": [1, 41, 40, 60]},
        {
            "name": "Editor", "kind": "field", "attribute": "Enabled", "editorType": SHORT_TEXT,
            "rect": [1, 61, 40, 80],
        },
        {
            "name": "EnableCheck", "kind": "checkBox", "attribute": "Enabled", "title": "Enabled",
            "rect": [1, 81, 40, 100],
        },
        {"name": "AmountField", "kind": "field", "attribute": "Amount", "rect": [1, 101, 40, 120]},
        {"name": "DateField", "kind": "field", "attribute": "TermDate", "rect": [1, 121, 40, 140]},
        {"name": "KindField", "kind": "selectField", "attribute": "Kind", "rect": [1, 141, 40, 160]},
    ]
    spec = {
        "version": 1,
        "title": "Contract",
        "size": [400, 200],
        "owner": "Catalog.Contract",
        "attributes": attributes,
        "pages": [{"name": "Card", "title": "Card", "controls": controls}],
        "module": "case.bsl",
    }
    source = tmp_path / "case.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "case.bsl").write_text("// No behavior in this fixture.\n", encoding="utf-8")
    return root, source, spec


def test_typed_fields_keep_distinct_editor_and_attribute_patterns(tmp_path):
    root, source, _ = _source(tmp_path)
    output = tmp_path / "generated"
    generate(source, output, root)
    recovered = output / "repeat" / "Form" / "MainForm"
    elements = json.loads((recovered / "Form.elem.json").read_text(encoding="utf-8-sig"))
    pattern = '"Pattern"'
    data = elements["data"]
    props = {prop["name"]: prop["raw"][5] for prop in elements["props"]}
    assert props["Enabled"] == [pattern, ['"B"']]
    assert props["Amount"] == [pattern, ['"N"', "5", "2", "1"]]
    assert props["TermDate"] == [pattern, ['"D"', '"D"']]
    assert props["Kind"] == [pattern, ['"#"', ENUM_TYPE]]
    assert props["PriceKind"] == [pattern, ['"#"', CATALOG_TYPE], ['"#"', ENUM_TYPE]]
    for name in ("PriceField", "PriceMirror"):
        field = data[f"Card/{name}"]
        assert field["prop"] == "PriceKind"
        assert field["raw"][2][1] == props["PriceKind"]
    assert data["Card/Editor"]["prop"] == "Enabled"
    assert data["Card/Editor"]["raw"][2][1] == props["Caption"]
    assert props["Caption"] == [pattern, ['"S"', "10", "1"]]


def test_owner_metadata_mismatch_is_rejected_before_build(tmp_path):
    root, source, spec = _source(tmp_path)
    spec["attributes"][2]["type"] = "string"
    source.write_text(json.dumps(spec), encoding="utf-8")
    output = tmp_path / "generated"
    with pytest.raises(ValueError, match="does not match owner attribute 'Enabled'"):
        generate(source, output, root)
    assert not output.exists()
