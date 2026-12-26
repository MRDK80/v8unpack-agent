"""Round-trip the provider, element Pattern and binding independently."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.type_patterns import VALUE_TABLE_UUID

_PROVIDER = "342cf854-134c-42bb-8af9-a2103d5d9723"
_VALUE_TABLE = ['"Pattern"', ['"#"', VALUE_TABLE_UUID]]
_STRING = ['"Pattern"', ['"S"']]


def _description(folder, controls):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Value table providers", "size": [180, 95], "module": "form.bsl",
        "attributes": [
            {"name": "Text", "type": "string"},
            {"name": "Rows", "type": "valueTable"},
            {"name": "Choices", "type": "valueList"},
        ],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (folder / "form.bsl").write_text("// No initialization\n", encoding="utf-8")
    return source


def _table(name="Grid", **options):
    return {"kind": "table", "name": name, "rect": [10, 10, 165, 79], **options}


def test_value_table_provider_round_trip_preserves_element_type_and_bindings(tmp_path):
    source = _description(tmp_path, [
        _table("WithText", attribute="Text", providerType="valueTable", elementType="valueTable"),
        _table("WithRows", attribute="Rows", valueTableProviderFlag=0),
        _table("Unbound", provider="valueTable"),
        _table("Default", attribute="Rows", changeRowComposition=False),
    ])
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm"
    elements = json.loads((repeat / "Form.elem.json").read_bytes())
    layout = json.loads((repeat / "Form.json").read_bytes())["form"][0][0]
    bindings = dict(layout[2][3][1:])
    props = {prop["name"]: prop["raw"] for prop in elements["props"]}
    assert props["Text"][-1] == _STRING
    assert props["Rows"][-1] == _VALUE_TABLE
    assert set(props) == {"ОбработкаОбъект", "Text", "Rows", "Choices"}

    for name, attribute, flag in (
        ("WithText", "Text", "1"), ("WithRows", "Rows", "0"),
        ("Unbound", None, "1"), ("Default", "Rows", "1"),
    ):
        entry = elements["data"][f"Main/{name}"]
        assert entry["raw"][2][1] == _VALUE_TABLE
        assert entry["raw"][2][3] == [_PROVIDER, ["5", "0", "0", flag]]
        assert entry.get("prop") == attribute
        if attribute is None:
            assert entry["id"] not in bindings
        else:
            assert bindings[entry["id"]] == ["1", props[attribute][0]]
    assert elements["data"]["Main/Default"]["raw"][2][2][1][22] == "0"


@pytest.mark.parametrize(("options", "error"), [
    ({"attribute": "Text", "providerType": "valueTable", "elementType": "number"},
     r"elementType: expected valueTable"),
    ({"attribute": "Text", "providerType": "valueList", "elementType": "valueTable"},
     r"elementType: requires a valueTable provider"),
    ({"attribute": "Rows", "valueTableProviderFlag": True}, r"valueTableProviderFlag: expected 0 or 1"),
    ({"attribute": "Rows", "valueTableProviderFlag": 2}, r"valueTableProviderFlag: expected 0 or 1"),
    ({"attribute": "Rows", "valueTableProviderFlag": None}, r"valueTableProviderFlag: expected 0 or 1"),
    ({"attribute": "Choices", "valueTableProviderFlag": 0}, r"valueTableProviderFlag: requires a valueTable provider"),
    ({"provider": "valueTable", "columns": []}, r"columns: initialization requires a direct valueTable attribute"),
    ({"provider": "valueTable", "providerType": "valueTable"}, r"providerType: requires a bound table attribute"),
])
def test_value_table_provider_rejects_unsupported_options(tmp_path, options, error):
    source = _description(tmp_path, [_table(**options)])
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()
