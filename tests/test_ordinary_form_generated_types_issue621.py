"""Resolve Designer GeneratedType.TypeId for properties, editors and table providers."""

import json
from uuid import UUID

import pytest

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.generated_types import MetadataExport
from examples.ordinary_form_generator.table_columns import _type_description
from examples.ordinary_form_generator.type_patterns import parse_domain


def _id(number):
    return str(UUID(int=number))


def _type(name, number):
    return (f'<GeneratedType name="{name}"><ValueId>{_id(101)}</ValueId>'
            f'<TypeId>{_id(number)}</TypeId></GeneratedType>')


def _owner(root, folder, kind, inside):
    directory = root / folder
    directory.mkdir()
    (directory / "Demo.xml").write_text(
        f'<MetaDataObject><{kind} uuid="{_id(100)}"><Properties><Name>Demo</Name></Properties>'
        f'{inside}</{kind}></MetaDataObject>', encoding="utf-8",
    )


def _export(path):
    _owner(path, "AccumulationRegisters", "AccumulationRegister",
           "<InternalInfo>" + _type("AccumulationRegisterList.Demo", 1)
           + _type("AccumulationRegisterRecordSet.Demo", 2) + "</InternalInfo>")
    _owner(path, "Documents", "Document",
           "<InternalInfo>" + _type("DocumentObject.Demo", 3) + _type("DocumentRef.Demo", 4)
           + "</InternalInfo><ChildObjects><TabularSection><InternalInfo>"
           + _type("DocumentTabularSectionRow.Demo.Items", 5)
           + "</InternalInfo></TabularSection></ChildObjects>")


def _reference(name):
    return {"kind": "reference", "name": name}


def test_named_attribute_editor_and_table_use_generated_type_ids(tmp_path):
    _export(tmp_path)
    names = ["AccumulationRegisterList.Demo", "AccumulationRegisterRecordSet.Demo",
             "DocumentObject.Demo", "DocumentRef.Demo", "DocumentTabularSectionRow.Demo.Items"]
    attributes = [{"name": f"Data{index}", "type": _reference(name)}
                  for index, name in enumerate(names)]
    spec = {
        "version": 1, "title": "Sample", "size": [180, 90], "attributes": attributes, "mainAttribute": "Data2", "module": "demo.bsl",
        "pages": [{"name": "Main", "title": "Sample", "controls": [
            {"name": "Records", "kind": "table", "attribute": "Data0", "rect": [1, 1, 175, 55]},
            {"name": "Edit", "kind": "field", "attribute": "Data3", "rect": [1, 60, 120, 80],
             "editorType": [_reference(names[3]), _reference(names[2])]},
        ]}],
    }
    source = tmp_path / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "demo.bsl").write_text("// Synthetic types\n", encoding="utf-8")
    epf = generate(source, tmp_path / "build", tmp_path)
    form = epf.parent / "repeat/Form/MainForm/Form.elem.json"
    result = json.loads(form.read_text(encoding="utf-8-sig"))
    props = {p["name"]: p["raw"][-1] for p in result["props"]}
    for index in range(len(names)):
        assert props[f"Data{index}"] == ['"Pattern"', ['"#"', _id(index + 1)]]
    primary = json.loads(form.with_name("Form.json").read_text(encoding="utf-8-sig"))["form"][0][0][2][0]
    assert primary == next(p["raw"][0] for p in result["props"] if p["name"] == "Data2")
    assert "ОбработкаОбъект" in props
    assert _type_description(parse_domain(_reference(names[1]), tmp_path, "type")) == (
        'Новый ОписаниеТипов("AccumulationRegisterRecordSet.Demo")'
    )
    table = result["data"]["Main/Records"]
    assert table["prop"] == "Data0"
    assert table["raw"][2][1] == props["Data0"]
    assert table["raw"][2][3] == ["9b4b78c0-21ff-11d6-a3c7-0050bae0a776", ["3", ["1", "0"], ["3", "1", ["0", "1"]]]]
    editor = result["data"]["Main/Edit"]["raw"][2]
    assert ['"Pattern"', ['"#"', _id(4)], ['"#"', _id(3)]] in editor


def test_ambiguous_named_declaration_requires_its_owner(tmp_path):
    name = "Shared.Demo"
    _owner(tmp_path, "Tasks", "Task", "<InternalInfo>" + _type(name, 6) + "</InternalInfo>")
    _owner(tmp_path, "Documents", "Document", "<InternalInfo>" + _type(name, 7) + "</InternalInfo>")
    export = MetadataExport(tmp_path)
    with pytest.raises(ValueError, match="ambiguous GeneratedType"):
        parse_domain(_reference(name), export, "type")
    alternatives = [{**_reference(name), "owner": owner} for owner in ("Task.Demo", "Document.Demo")]
    domain = parse_domain(alternatives, export, "type")
    assert [value.atom() for value in domain] == [['"#"', _id(6)], ['"#"', _id(7)]]
    with pytest.raises(ValueError, match="repeated type alternative"):
        parse_domain([alternatives[0], alternatives[0]], export, "type")
    with pytest.raises(ValueError, match="no GeneratedType declaration"):
        parse_domain({**_reference(name), "owner": "Catalog.Demo"}, export, "type")


def test_missing_or_malformed_type_id_does_not_use_value_id(tmp_path):
    _owner(tmp_path, "Tasks", "Task",
           f'<InternalInfo><GeneratedType name="TaskList.Demo"><ValueId>{_id(8)}</ValueId>'
           '</GeneratedType><GeneratedType name="TaskObject.Demo"><TypeId>abc</TypeId></GeneratedType></InternalInfo>')
    for name in ["TaskList.Demo", "TaskObject.Demo"]:
        with pytest.raises(ValueError, match="invalid or missing TypeId"):
            parse_domain(_reference(name), tmp_path, "type")
    with pytest.raises(ValueError, match="no GeneratedType declaration"):
        parse_domain(_reference("TaskRef.Demo"), tmp_path, "type")


def test_explicit_absent_primary_and_default_epf_context(tmp_path):
    spec = {"version": 1, "title": "", "size": [50, 50], "attributes": [], "module": "demo.bsl",
            "pages": [{"name": "Page", "title": "", "controls": []}]}
    (tmp_path / "demo.bsl").write_text("// Synthetic context\n", encoding="utf-8")
    source = tmp_path / "form.json"
    for label, explicit, expected in [("default", {}, ["1"]), ("absent", {"mainAttribute": None}, ["-1"])]:
        source.write_text(json.dumps({**spec, **explicit}), encoding="utf-8")
        epf = generate(source, tmp_path / label)
        form = epf.parent / "repeat/Form/MainForm/Form.json"
        assert json.loads(form.read_text(encoding="utf-8-sig"))["form"][0][0][2][0] == expected
    source.write_text(json.dumps({**spec, "mainAttribute": "Missing"}), encoding="utf-8")
    with pytest.raises(ValueError, match="mainAttribute: unknown attribute"):
        generate(source, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
