"""Use the platform type description in ordinary field bindings and editors."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_TYPE_DESCRIPTION = "f5c65050-3bbb-11d5-b988-0050bae0a95d"
_OWNER_ID = "a62ba6b7-07de-48f6-8ca0-cf9d1ffc1305"
_MEMBER_ID = "a62ba6b7-07de-48f6-8ca0-cf9d1ffc1306"


@pytest.mark.parametrize("editor", ["typeDescription", "v8:TypeDescription", {"typeId": _TYPE_DESCRIPTION}])
def test_type_description_with_native_property_selector(tmp_path, editor):
    _assert_field(
        tmp_path, {"root": "Owner", "path": [-11], "type": "typeDescription"},
        "-11", editor=editor,
    )


def test_type_description_inferred_from_owner_metadata(tmp_path):
    _assert_field(tmp_path, "Owner.Domain", "0", _MEMBER_ID)


def _assert_field(tmp_path, attribute, selector, *selector_arguments, editor=None):
    catalogs = tmp_path / "Catalogs"
    catalogs.mkdir()
    (catalogs / "Example.xml").write_text(f"""
<MetaDataObject xmlns:v8="http://v8.1c.ru/8.1/data/core">
  <Catalog>
    <InternalInfo>
      <GeneratedType name="CatalogObject.Example"><TypeId>{_OWNER_ID}</TypeId></GeneratedType>
    </InternalInfo>
    <Properties><Name>Example</Name></Properties>
    <ChildObjects>
      <Attribute uuid="{_MEMBER_ID}">
        <Properties><Name>Domain</Name><Type><Type>v8:TypeDescription</Type></Type></Properties>
      </Attribute>
    </ChildObjects>
  </Catalog>
</MetaDataObject>
""", encoding="utf-8")
    control = {"kind": "field", "name": "Domain", "rect": [4, 4, 128, 24], "attribute": attribute}
    if editor is not None:
        control["editorType"] = editor
    spec = {
        "version": 1, "title": "Domain", "size": [140, 70], "module": "module.bsl",
        "attributes": [{"name": "Owner", "type": {"kind": "reference", "name": "CatalogObject.Example"}}],
        "pages": [{"name": "Main", "title": "", "controls": [control]}],
    }
    source = tmp_path / "form.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")

    artifact = generate(source, tmp_path / "out", tmp_path)
    repeat = artifact.parent / "repeat/Form/MainForm"
    field = json.loads((repeat / "Form.elem.json").read_bytes())["data"]["Main/Domain"]
    assert field["raw"][2][1] == ['"Pattern"', ['"#"', _TYPE_DESCRIPTION]]
    form = json.loads((repeat / "Form.json").read_bytes())["form"][0][0]
    assert form[2][3] == ["1", ["2", ["2", ["2"], [selector, *selector_arguments]]]]
