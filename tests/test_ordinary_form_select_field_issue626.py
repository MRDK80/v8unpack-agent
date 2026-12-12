"""Selection controls keep their native presentation and their bound domains."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

CATALOG_OBJECT = "4fa31cf8-1c96-4f4e-9ff9-3a4b9cd8acbf"
CATALOG_REF = "283a347e-9ded-49eb-91c3-4f0e2c76ef2e"
ENUM_REF = "842b239c-6e86-455c-b898-ff509b9d1cc9"
COMPARISON = "7da6aed6-794f-4f0f-8673-5c8fe7937a89"


def _metadata(root):
    catalogs = root / "Catalogs"
    catalogs.mkdir()
    (catalogs / "Demo.xml").write_text(
        f"""<MetaDataObject><Catalog><InternalInfo>
        <GeneratedType name="CatalogObject.Demo"><TypeId>{CATALOG_OBJECT}</TypeId></GeneratedType>
        <GeneratedType name="CatalogRef.Demo"><TypeId>{CATALOG_REF}</TypeId></GeneratedType>
        </InternalInfo><Properties><Name>Demo</Name></Properties><ChildObjects>
        <Attribute uuid="{COMPARISON}"><Properties><Name>Comparison</Name>
        <Type><Type>ent:ComparisonType</Type></Type>
        </Properties></Attribute></ChildObjects></Catalog></MetaDataObject>""",
        encoding="utf-8",
    )
    enums = root / "Enums"
    enums.mkdir()
    (enums / "Demo.xml").write_text(
        f"""<MetaDataObject><Enum><InternalInfo>
        <GeneratedType name="EnumRef.Demo"><TypeId>{ENUM_REF}</TypeId></GeneratedType>
        </InternalInfo><Properties><Name>Demo</Name></Properties></Enum></MetaDataObject>""",
        encoding="utf-8",
    )


def test_selection_fields_reextract_with_domain_neutral_presentation(tmp_path):
    _metadata(tmp_path)
    ref = {"kind": "reference", "name": "CatalogRef.Demo"}
    enum = {"kind": "reference", "name": "EnumRef.Demo"}
    number = {"kind": "number", "digits": 8, "fraction": 3, "sign": "nonnegative"}
    string = {"kind": "string", "length": 12, "mode": "fixed"}
    domains = {
        "Flag": ("boolean", [['"B"']]),
        "Text": (string, [['"S"', "12", "0"]]),
        "Amount": (number, [['"N"', "8", "3", "1"]]),
        "Reference": (ref, [['"#"', CATALOG_REF]]),
        "Mixed": ([ref, string], [['"#"', CATALOG_REF], ['"S"', "12", "0"]]),
        "Enum": (enum, [['"#"', ENUM_REF]]),
        "Free": ([], []),
    }
    names = [*domains, "Object.Comparison"]
    controls = [
        {"name": f"Pick{i}", "kind": "selectField", "attribute": name,
         "rect": [1, 21 * i, 80, 21 * i + 20], "events": {"onChange": "SelectionChanged"}}
        for i, name in enumerate(names)
    ]
    spec = {
        "version": 1, "title": "Selection", "size": [140, 180], "module": "module.bsl",
        "attributes": [
            *[{"name": name, "type": domain} for name, (domain, _) in domains.items()],
            {"name": "Object", "type": {"kind": "reference", "name": "CatalogObject.Demo"}},
        ],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }
    source = tmp_path / "select.json"
    module = "Процедура SelectionChanged(Элемент)\nКонецПроцедуры\n"
    (tmp_path / "module.bsl").write_text(module, encoding="utf-8")
    source.write_text(json.dumps(spec), encoding="utf-8")
    epf = generate(source, tmp_path / "build", tmp_path)
    repeat = epf.parent / "repeat"
    folder = repeat / "Form/MainForm"
    elements = json.loads((folder / "Form.elem.json").read_bytes())
    properties = {prop["name"]: prop for prop in elements["props"]}
    for name, (_, atoms) in domains.items():
        assert properties[name]["raw"][-1] == ['"Pattern"', *atoms]
    styles = []
    binding_records = []
    for i, name in enumerate(names):
        root, separator, _ = name.partition(".")
        entry = elements["data"][f"Main/Pick{i}"]
        assert entry["prop"] == root
        raw = entry["raw"]
        assert raw[0] == "64483e7f-3833-48e2-8c75-2c31aac49f6e"
        assert raw[3][1:5] == list(map(str, controls[i]["rect"]))
        version, style, actions = raw[2]
        assert version == "2"
        styles.append(style)
        assert [style[j] for j in (4, 14, 15, 16, 17, 22)] == ["1", "255", "0", "0", "4", "0"]
        assert actions[0] == "1"
        assert actions[1][0] == "2147483647"
        assert actions[1][2][1] == '"SelectionChanged"'
        segment = [["0", COMPARISON]] if separator else []
        binding_records.append([entry["id"], [str(1 + len(segment)), [properties[root]["id"]], *segment]])
    assert all(style == styles[0] for style in styles)
    form = json.loads((folder / "Form.json").read_bytes())["form"][0][0]
    assert form[2][3] == [str(len(binding_records)), *binding_records]
    header = json.loads((repeat / "ExternalDataProcessor.json").read_bytes())
    assert [["0", COMPARISON], CATALOG_OBJECT, ["0", COMPARISON]] in header["copyinfo"][0][3]
    assert (folder / "Form.obj.bsl").read_text(encoding="utf-8-sig") == module

    controls[-1]["attribute"] = "Object.Absent"
    source.write_text(json.dumps(spec), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown or ambiguous metadata member"):
        generate(source, tmp_path / "invalid", tmp_path)
    assert not (tmp_path / "invalid").exists()
