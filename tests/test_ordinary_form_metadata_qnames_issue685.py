"""Resolve the namespace URI on XML QName values, including scoped aliases."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_ENTERPRISE = "http://v8.1c.ru/8.1/data/enterprise"
_OBJECT_ID = "4fa31cf8-1c96-4f4e-9ff9-3a4b9cd8acbf"
_MEMBER_ID = "7da6aed6-794f-4f0f-8673-5c8fe7937a89"
_TYPE_ID = "b1b064f3-ae38-49bf-8c6d-390c65fd94af"


def _source(tmp_path, namespace, prefix, *, scoped=False, editor_type=None, direct=False):
    root = tmp_path / "Catalogs"
    root.mkdir(exist_ok=True)
    outer_uri = "urn:other" if scoped else namespace
    local_scope = f' xmlns:{prefix}="{namespace}"' if scoped else ""
    (root / "Demo.xml").write_text(f"""
<MetaDataObject xmlns:{prefix}="{outer_uri}">
  <Catalog>
    <InternalInfo>
      <GeneratedType name="CatalogObject.Demo"><TypeId>{_OBJECT_ID}</TypeId></GeneratedType>
    </InternalInfo>
    <Properties><Name>Demo</Name></Properties>
    <ChildObjects>
      <Attribute uuid="{_MEMBER_ID}">
        <Properties><Name>Comparison</Name>
          <Type><Type{local_scope}>{prefix}:ComparisonType</Type></Type>
        </Properties>
      </Attribute>
    </ChildObjects>
  </Catalog>
</MetaDataObject>""", encoding="utf-8")
    attrs = [{"name": "Object", "type": {"kind": "reference", "name": "CatalogObject.Demo"}}]
    control = {"kind": "field", "name": "Comparison", "rect": [4, 4, 125, 24],
               "attribute": "Object.Comparison"}
    spec = {"version": 1, "title": "QName", "size": [140, 70], "module": "module.bsl",
            "attributes": attrs, "pages": [{"name": "Main", "title": "", "controls": [control]}]}
    if editor_type:
        control["editorType"] = editor_type
    if direct:
        spec["owner"] = "Catalog.Demo"
        attrs.append({"name": "Direct", "type": {"typeId": _TYPE_ID}, "source": "Comparison"})
    path = tmp_path / "description.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return path


def _assert_packed(artifact):
    repeat = artifact.parent / "repeat/Form/MainForm"
    rows = json.loads((repeat / "Form.elem.json").read_bytes())["data"]
    assert rows["Main/Comparison"]["raw"][2][1] == ['"Pattern"', ['"#"', _TYPE_ID]]
    form = json.loads((repeat / "Form.json").read_bytes())["form"][0][0]
    assert form[2][3] == ["1", ["2", ["2", ["2"], ["0", _MEMBER_ID]]]]


@pytest.mark.parametrize(("prefix", "scoped"), [("ent", False), ("enterprise", False), ("alt", True)])
def test_equivalent_type_qnames_preserve_pattern_and_path(tmp_path, prefix, scoped):
    source = _source(tmp_path, _ENTERPRISE, prefix, scoped=scoped, direct=True)
    _assert_packed(generate(source, tmp_path / "out", tmp_path))


@pytest.mark.parametrize("prefix", ["enterprise", "ent"])
def test_wrong_type_uri_requires_explicit_editor(tmp_path, prefix):
    source = _source(tmp_path, "urn:other", prefix)
    with pytest.raises(ValueError, match="specify the terminal domain"):
        generate(source, tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()
    source = _source(tmp_path, "urn:other", prefix, editor_type={"typeId": _TYPE_ID})
    _assert_packed(generate(source, tmp_path / "explicit", tmp_path))
