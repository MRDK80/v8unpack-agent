"""Preserve the aggregate account reference in the two #867 form Patterns."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

ACCOUNT_REF = "ac606d60-0209-4159-8e4c-794bc091ce38"
DOC_REF = "38bfd075-3e63-4aaa-a93e-94521380d579"
ENUM_REF = "474c3bf6-08b5-4ddc-a2ad-989cedf11583"
CATALOG_REF = "e61ef7b8-f3e1-4f4b-8ac7-676e90524997"


def _description(tmp_path, length, digits, fraction, account_ref):
    spec = {
        "version": 1, "title": "Composite form attribute", "size": [180, 90], "module": "module.bsl",
        "attributes": [{"name": "ProbeValue", "type": [
            {"typeId": DOC_REF},
            {"typeId": ENUM_REF},
            "boolean",
            {"kind": "string", "length": length, "mode": "variable"},
            "date",
            account_ref,
            {"kind": "number", "digits": digits, "fraction": fraction, "sign": "any"},
            {"typeId": CATALOG_REF},
        ]}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "label", "name": "ProbeLabel", "title": "probe", "rect": [4, 4, 172, 20]},
        ]}],
    }
    source = tmp_path / "description.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("// Composite form attribute\n", encoding="utf-8")
    return source


@pytest.mark.parametrize(("length", "digits", "fraction"), [(255, 26, 6), (10, 20, 3)], ids=["parameter", "assistant"])
@pytest.mark.parametrize("account_ref", [{"typeId": ACCOUNT_REF}, "cfg:ChartOfAccountsRef"], ids=["uuid", "xdto"])
def test_account_reference_in_full_pattern(tmp_path, length, digits, fraction, account_ref):
    source = _description(tmp_path, length, digits, fraction, account_ref)
    epf = generate(source, tmp_path / "build")
    recovered = epf.parent / "repeat/Form/MainForm/Form.elem.json"
    elements = json.loads(recovered.read_text(encoding="utf-8-sig"))
    attribute, = [prop for prop in elements["props"] if prop["name"] == "ProbeValue"]
    assert attribute["raw"][-1] == [
        '"Pattern"', ['"#"', DOC_REF], ['"#"', ENUM_REF], ['"B"'],
        ['"S"', str(length), "1"], ['"D"'], ['"#"', ACCOUNT_REF],
        ['"N"', str(digits), str(fraction), "0"], ['"#"', CATALOG_REF],
    ]


def test_arbitrary_type_uuid_is_rejected_inside_composite_form_attribute(tmp_path):
    unknown = "ac606d60-0209-4159-8e4c-794bc091ce39"
    source = _description(tmp_path, 255, 26, 6, {"typeId": unknown})
    output = tmp_path / "build"
    with pytest.raises(ValueError, match=f"unknown platform type UUID '{unknown}'"):
        generate(source, output)
    assert not output.exists()
