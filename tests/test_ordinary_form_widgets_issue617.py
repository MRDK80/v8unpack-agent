"""Re-extract synthetic ordinary controls, their native class, binding and action."""

import json

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.widgets import WIDGETS


def test_native_widget_classes_bounds_and_bindings(tmp_path):
    module = "Процедура Press(Элемент)\nКонецПроцедуры\n"
    (tmp_path / "demo.bsl").write_text(module)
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
