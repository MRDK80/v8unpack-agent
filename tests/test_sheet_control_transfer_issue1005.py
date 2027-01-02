"""Round-trip inline ordinary-form controls through a semantic declaration."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.sheet_control_transfer import (
    transfer_sheet_controls,
)


def test_transfer_sheet_controls_round_trip(tmp_path):
    placement = {
        "start": [0, 0, 9, -6], "end": [2, 2, 15, 12], "embeddedInCell": True,
        "visible": False, "parameters": [0, 1, 0, 17],
    }
    field = {"kind": "field", "name": "Entry", "attribute": "Text", "rect": [3, 5, 65, 20], "visible": True}
    label = {"kind": "label", "name": "Hint", "title": 'A"B',
             "rect": [3, 25, 65, 37], "visible": False}
    panel = {
        "kind": "panel", "name": "Inside", "pageSize": [85, 100], "placement": placement,
        "pages": [
            {"name": "Empty", "title": "", "controls": [], "visible": True},
            {"name": "Items", "title": {"ru": "Элементы"}, "controls": [field, label],
             "visible": False, "enabled": False},
        ],
    }
    group = {"kind": "group", "name": "Border", "title": "", "placement": placement}
    sheet = {"name": "Sheet", "kind": "tableField", "rect": [0, 0, 300, 180], "controls": [panel, group]}
    spec = {
        "version": 1, "title": "", "size": [400, 250], "module": "demo.bsl",
        "attributes": [{"name": "Text", "type": "string"}],
        "pages": [{"name": "Main", "title": "", "controls": [sheet]}],
    }
    source = tmp_path / "form.json"
    module = "Перем ТекстРезультата;\n"
    (tmp_path / "demo.bsl").write_text(module, encoding="utf-8")

    def build(folder):
        source.write_text(json.dumps(spec), encoding="utf-8")
        artifact = generate(source, tmp_path / folder)
        form = artifact.parent / "repeat/Form/MainForm"
        elements = json.loads((form / "Form.elem.json").read_bytes())
        assert (form / "Form.obj.bsl").read_text(encoding="utf-8-sig") == module
        return elements["data"]["Main/Sheet"]["raw"][-1]

    before = build("first")

    def transfer_field(control, raw, path):
        if control["kind"] != "field":
            return
        assert raw[2][1] == ['"Pattern"', ['"S"']]
        assert path == "Main/Sheet/Inside/Items/Entry"
        control["attribute"] = "Text"

    sheet["controls"] = transfer_sheet_controls(before, "Main/Sheet", transfer_field)
    assert sheet["controls"] == [panel, group]
    assert build("second") == before

    with pytest.raises(ValueError, match="child count"):
        transfer_sheet_controls(before[:-1], "Main/Sheet", transfer_field)

    panel_record = before[1]
    panel_record[-1][1][-3][-5] = "-1"
    with pytest.raises(ValueError, match="page index"):
        transfer_sheet_controls(before, "Main/Sheet", transfer_field)


def test_empty_and_unsupported_sheet_controls():
    def unexpected_property_transfer(control, raw, path):
        pytest.fail(f"unexpected control at {path}")

    assert transfer_sheet_controls(["0"], "Sheet", unexpected_property_transfer) == []
    with pytest.raises(ValueError, match="unsupported control type"):
        transfer_sheet_controls(["1", ["11111111-2222-3333-4444-555555555555"]], "Sheet",
                                unexpected_property_transfer)
