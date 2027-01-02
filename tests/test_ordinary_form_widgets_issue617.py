"""Re-extract synthetic ordinary controls, their native class, binding and action."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.widgets import WIDGETS


def test_native_widget_classes_bounds_and_bindings(tmp_path):
    module = "Процедура Press(Элемент)\nКонецПроцедуры\n"
    (tmp_path / "demo.bsl").write_text(module, encoding="utf-8")
    attributes = [{"name": "Choice", "type": "boolean"}, {"name": "Day", "type": "date"},
                  {"name": "Amount", "type": "number"}, {"name": "Items", "type": "valueList"}]
    options = {
        "button": {"title": "Go", "events": {"onClick": "Press"}},
        "radioBtn": {"attribute": "Choice", "title": "Yes", "value": True},
        "calendarBox": {"attribute": "Day"}, "trackBar": {"attribute": "Amount", "minimum": -10, "maximum": 70, "step": 10, "pageStep": 20},
        "indicator": {"attribute": "Amount"}, "listField": {"attribute": "Items"},
    }
    controls = []
    for i, kind in enumerate(WIDGETS):
        controls.append({"name": "Test" + kind, "kind": kind, "rect": [2, 20 * i, 82, 20 * i + 19],
                         **options.get(kind, {})})
    source = tmp_path / "test.json"
    source.write_text(json.dumps({"version": 1, "title": "Synthetic", "size": [180, 400], "module": "demo.bsl",
                                 "attributes": attributes, "pages": [{"name": "Page", "title": "", "controls": controls}]}))
    epf = generate(source, tmp_path / "out")
    folder = epf.parent / "repeat/Form/MainForm"
    elems = json.loads((folder / "Form.elem.json").read_bytes())
    for item in controls:
        entry = elems["data"]["Page/" + item["name"]]
        raw = entry["raw"]
        assert raw[0] == WIDGETS[item["kind"]]
        assert list(map(int, raw[-3][1:5])) == item["rect"]
        assert entry.get("prop") == item.get("attribute")
    button = elems["data"]["Page/Testbutton"]["raw"]
    assert button[2][2][1][2][1] == '"Press"'
    radio = elems["data"]["Page/TestradioBtn"]["raw"]
    assert radio[2][4] == ['"B"', "1"]
    assert radio[-2][-1] == "1"
    assert elems["data"]["Page/TesttrackBar"]["raw"][2][1][2:6] == ["-10", "70", "10", "20"]
    assert (folder / "Form.obj.bsl").read_text(encoding="utf-8-sig") == module

@pytest.mark.parametrize(("direction", "expected"), [("vertical", "0"), ("horizontal", "1"), ("auto", "2")])
def test_separator_orientation_and_typed_empty_radio(tmp_path, direction, expected):
    uid = "b1da52a0-2233-478e-a38f-66f9b37a7d64"
    member = "e86c5d60-9702-48e1-be46-7634a2ed84c9"
    enum = tmp_path / "Enums"
    enum.mkdir()
    (enum / "Mode.xml").write_text(f"""
    <MetaDataObject><Enum><InternalInfo><GeneratedType name="EnumRef.Mode"><TypeId>{uid}</TypeId>
    </GeneratedType></InternalInfo><Properties><Name>Mode</Name></Properties><ChildObjects>
    <EnumValue uuid="{member}"><Properties><Name>Second</Name></Properties></EnumValue>
    </ChildObjects></Enum></MetaDataObject>""")
    (tmp_path / "demo.bsl").write_text("// Synthetic.\n")
    controls = [
        {"name": "Split", "kind": "separator", "orientation": direction, "rect": [30, 2, 34, 96]},
        {"name": "Empty", "kind": "radioBtn", "value": {"enum": "EnumRef.Mode", "member": None},
         "attribute": "Choice", "rect": [40, 4, 140, 24]},
        {"name": "Second", "kind": "radioBtn", "value": {"enum": "EnumRef.Mode", "member": "Second"},
         "rect": [40, 30, 140, 50]},
    ]
    doc = {"version": 1, "title": "Synthetic", "size": [180, 110], "module": "demo.bsl",
           "attributes": [{"name": "Choice", "type": {"kind": "reference", "name": "EnumRef.Mode"}}],
           "pages": [{"name": "Page", "title": "", "controls": controls}]}
    path = tmp_path / "form.json"
    path.write_text(json.dumps(doc))
    epf = generate(path, tmp_path / "out", tmp_path)
    data = json.loads((epf.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    assert data["Page/Split"]["raw"][2][1][2] == expected
    for name, value in (("Empty", "00000000-0000-0000-0000-000000000000"), ("Second", member)):
        assert data["Page/" + name]["raw"][2][4] == ['"#"', "5c14e26f-099b-4d37-84a6-b433d87400da", ["0", uid, value]]
    controls[0]["orientation"] = "diagonal"
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="orientation"):
        generate(path, tmp_path / "invalid", tmp_path)
