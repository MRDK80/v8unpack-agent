"""Retain historical type atoms only on proven metadata table bindings."""

import json
import zlib
from base64 import b64decode
from io import StringIO

import pytest
from v8unpack.json_container_decoder import JsonContainerDecoder

from examples.ordinary_form_generator.generate import generate

_LIST = "a62ba6b7-07de-48f6-8ca0-cf9d1ffc1311"
_MEMBER = "a62ba6b7-07de-48f6-8ca0-cf9d1ffc1312"
_HISTORICAL = "a62ba6b7-07de-48f6-8ca0-cf9d1ffc1313"
_SECOND_HISTORICAL = "a62ba6b7-07de-48f6-8ca0-cf9d1ffc1314"


def _source(tmp_path, provider="InformationRegister", selector=True, *, historical=True, uid=_HISTORICAL):
    entry = {"historicalTypeId" if historical else "typeId": uid}
    column = {
        "name": "Bound", "title": "Bound", "width": 15,
        "valueType": [entry, "number"],
        "editorType": [{"historicalTypeId": _SECOND_HISTORICAL}, entry],
    }
    if provider == "valueTable":
        domain = provider
        if selector:
            column["data"] = "Source"
    else:
        folder = tmp_path / (provider + "s")
        folder.mkdir()
        (folder / "Sample.xml").write_text(f"""
<MetaDataObject>
  <{provider}>
    <InternalInfo>
      <GeneratedType name="{provider}List.Sample"><TypeId>{_LIST}</TypeId></GeneratedType>
    </InternalInfo>
    <Properties><Name>Sample</Name></Properties>
    <ChildObjects>
      <Attribute uuid="{_MEMBER}">
        <Properties><Name>Source</Name><Type><Type>xs:boolean</Type></Type></Properties>
      </Attribute>
    </ChildObjects>
  </{provider}>
</MetaDataObject>
""", encoding="utf-8")
        domain = {"kind": "reference", "name": f"{provider}List.Sample"}
        if selector is True:
            column["data"] = {"uuid": _MEMBER}
        elif selector is not False:
            column["data"] = selector
    table = {
        "name": "Grid", "kind": "table", "attribute": "Rows", "rect": [4, 4, 130, 55],
        "staticColumns": [column],
    }
    spec = {
        "version": 1, "title": "Sample", "size": [140, 70], "module": "module.bsl",
        "attributes": [{"name": "Rows", "type": domain}],
        "pages": [{"name": "Main", "title": "", "controls": [table]}],
    }
    source = tmp_path / "description.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize(("provider", "selector", "expected"), [
    ("InformationRegister", True, ["0", _MEMBER]),
    ("AccumulationRegister", -3, ["-3"]),
])
def test_historical_pattern_round_trips_with_proven_provider_binding(tmp_path, provider, selector, expected):
    artifact = generate(_source(tmp_path, provider, selector), tmp_path / "out", tmp_path)
    file = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    raw = json.loads(file.read_bytes())["data"]["Main/Grid"]["raw"]
    column = raw[2][2][1][23][1][1][1]
    header = column[1]
    assert column[2] == expected
    assert header[35] == ['"Pattern"', ['"#"', _HISTORICAL], ['"N"']]
    compressed = b64decode(header[39][0][0].removeprefix("#base64:"))
    config, = JsonContainerDecoder().decode_file(
        StringIO(zlib.decompress(compressed[18:], -15)[8:].decode("utf-8-sig"))
    )
    assert config[1] == ['"Pattern"', ['"#"', _SECOND_HISTORICAL], ['"#"', _HISTORICAL]]


@pytest.mark.parametrize(("options", "error"), [
    ({"provider": "valueTable"}, "requires a verified metadata column binding"),
    ({"selector": False}, "requires a verified metadata column binding"),
    ({"selector": {"uuid": _SECOND_HISTORICAL}}, "requires a verified metadata column binding"),
    ({"selector": -3}, "requires a verified metadata column binding"),
    ({"historical": False}, "unknown platform type UUID"),
    ({"uid": "invalid"}, "historicalTypeId: expected a UUID"),
])
def test_historical_pattern_does_not_weaken_other_type_checks(tmp_path, options, error):
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, **options), tmp_path / "out", tmp_path)
    assert not (tmp_path / "out").exists()


def test_route_point_type_set_uses_the_native_aggregate_pattern(tmp_path):
    source = _source(tmp_path, "Catalog")
    metadata = tmp_path / "Catalogs" / "Sample.xml"
    metadata.write_text(
        metadata.read_text(encoding="utf-8").replace(
            "<Type>xs:boolean</Type>", "<TypeSet>cfg:BusinessProcessRoutePointRef</TypeSet>",
        ),
        encoding="utf-8",
    )
    spec = json.loads(source.read_text(encoding="utf-8"))
    column = spec["pages"][0]["controls"][0]["staticColumns"][0]
    uid = "11e5f865-1501-40c6-b4d4-022095a296a5"
    column["valueType"] = {"historicalTypeId": uid}
    column["editorType"] = {"typeId": uid}
    source.write_text(json.dumps(spec), encoding="utf-8")

    artifact = generate(source, tmp_path / "out", tmp_path)

    file = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    grid = json.loads(file.read_bytes())["data"]["Main/Grid"]["raw"]
    record = grid[2][2][1][23][1][1][1]
    assert record[2] == ["0", _MEMBER]
    assert record[1][35] == ['"Pattern"', ['"#"', uid]]
    compressed = b64decode(record[1][39][0][0].removeprefix("#base64:"))
    config, = JsonContainerDecoder().decode_file(
        StringIO(zlib.decompress(compressed[18:], -15)[8:].decode("utf-8-sig"))
    )
    assert config[1] == ['"Pattern"', ['"#"', uid]]
