"""Preserve platform attribute and editor Patterns found in the BP 2.0 forms."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

ATTRIBUTE_TYPES = {
    "CharacteristicPlan": "99892482-ed55-4fb5-a7f7-20888820a758",
    "ChartType": "5878e725-50de-4998-b589-3c56ea63e735",
    "Color": "9cd510c7-abfc-11d4-9434-004095e12fc7",
    "BeginningDate": "0387f3a2-7df5-4804-948b-4580a51e4a15",
}
ACCOUNT_KIND = "872f7198-7083-4e3e-b57e-a2a9802c769e"
UNKNOWN = "872f7198-7083-4e3e-b57e-a2a9802c769f"


@pytest.fixture
def spec():
    return {
        "version": 1, "title": "BP platform types", "size": [180, 90], "module": "module.bsl",
        "attributes": [
            {"name": name, "type": {"typeId": type_id}} for name, type_id in ATTRIBUTE_TYPES.items()
        ],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "field", "name": "AccountKind", "rect": [4, 4, 172, 20],
             "editorType": {"typeId": ACCOUNT_KIND}, "attribute": "CharacteristicPlan"},
        ]}],
    }


def _description(tmp_path, spec):
    source = tmp_path / "description.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def test_platform_patterns_survive_epf_round_trip(tmp_path, spec):
    spec["attributes"][2]["type"] = [
        {"kind": "string", "length": 12, "mode": "fixed"},
        {"typeId": ATTRIBUTE_TYPES["Color"].upper()},
        {"kind": "number", "digits": 7, "fraction": 3, "sign": "nonnegative"},
    ]
    epf = generate(_description(tmp_path, spec), tmp_path / "build")
    recovered = epf.parent / "repeat/Form/MainForm/Form.elem.json"
    elements = json.loads(recovered.read_text(encoding="utf-8-sig"))
    patterns = {prop["name"]: prop["raw"][-1] for prop in elements["props"]}
    for name in ("CharacteristicPlan", "ChartType", "BeginningDate"):
        assert patterns[name] == ['"Pattern"', ['"#"', ATTRIBUTE_TYPES[name]]]
    assert patterns["Color"] == [
        '"Pattern"', ['"S"', "12", "0"], ['"#"', ATTRIBUTE_TYPES["Color"]], ['"N"', "7", "3", "1"],
    ]
    editor = elements["data"]["Main/AccountKind"]
    assert editor["prop"] == "CharacteristicPlan"
    assert editor["raw"][2][1] == ['"Pattern"', ['"#"', ACCOUNT_KIND]]


@pytest.mark.parametrize("field", [False, True], ids=["attribute", "editor"])
def test_unlisted_uuid_is_rejected_before_build(tmp_path, spec, field):
    if field:
        spec["pages"][0]["controls"][0]["editorType"] = {"typeId": UNKNOWN}
    else:
        spec["attributes"][0]["type"] = {"typeId": UNKNOWN}
    output = tmp_path / "build"
    with pytest.raises(ValueError, match=f"unknown platform type UUID '{UNKNOWN}'"):
        generate(_description(tmp_path, spec), output)
    assert not output.exists()
