"""Saved choices coexist with the rest of the selection field format."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_MODULE = "// Choice test module\n"
_PRESENTATION = "87024738-fc2a-4436-ada1-df79d395c424"


def _source(folder, settings):
    form = folder / "form.json"
    controls = []
    for index, fields in enumerate(settings):
        controls.append({
            "kind": "selectField", "name": f"Grid{index}", "attribute": "SelectedValue",
            "rect": [10, 10 + index * 30, 190, 32 + index * 30], **fields,
        })
    form.write_text(json.dumps({
        "version": 1, "title": "Choices", "size": [210, 170], "module": "module.bsl",
        "attributes": [{"name": "SelectedValue", "type": []}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text(_MODULE, encoding="utf-8")
    return form


def _unpack(artifact):
    form = artifact.parent / "repeat/Form/MainForm"
    assert (form / "Form.obj.bsl").read_text(encoding="utf-8-sig") == _MODULE
    return json.loads((form / "Form.elem.json").read_bytes())["data"]


def test_choice_order_types_presentations_ids_and_remaining_slots(tmp_path):
    data = {"items": [
        {"id": 8, "value": 2, "presentation": {"ru": "Два", "en": "Two"}},
        {"value": True, "presentation": "Flag"},
        {"value": 'Letter "X"', "presentation": ""},
        {"id": 4, "value": None, "presentation": {"ru": "Пусто"}},
    ], "lastId": 10}
    result = _unpack(generate(_source(tmp_path, [
        {"choices": data}, {"choices": {"items": [], "lastId": 3}}, {},
    ]), tmp_path / "out"))
    before = _unpack(generate(_source(tmp_path, [{}, {}, {}]), tmp_path / "legacy"))
    explicit = result["Main/Grid0"]["raw"][2][1]
    empty = result["Main/Grid1"]["raw"][2][1]
    assert explicit[25] == empty[25] == "1"
    assert result["Main/Grid2"] == before["Main/Grid2"]
    assert explicit[26][2][-2:] == ["-1", "10"]
    assert empty[26][2][-3:] == [["1", "0"], "-1", "3"]
    assert explicit[26][2][6] == ["1", "4",
        ["2", "8", "2", ['"N"', "2"], ['"#"', _PRESENTATION, ["2", '"ru"', '"Два"', '"en"', '"Two"']], "0"],
        ["2", "1", "2", ['"B"', "1"], ['"#"', _PRESENTATION, ["2", '"en"', '"Flag"', '"ru"', '"Flag"']], "0"],
        ["2", "2", "2", ['"S"', '"Letter ""X"""'],
         ['"#"', _PRESENTATION, ["2", '"en"', '""', '"ru"', '""']], "0"],
        ["2", "4", "2", ['"U"'], ['"#"', _PRESENTATION, ["1", '"ru"', '"Пусто"']], "0"],
    ]
    for index, appearance in enumerate((explicit, empty)):
        appearance[25:27] = ["0"]
        assert result[f"Main/Grid{index}"] == before[f"Main/Grid{index}"]


@pytest.mark.parametrize(("choices", "error"), [
    ({"items": [{"value": 7, "presentation": "Item", "id": True}]}, r"\.items\[0\]\.id: expected"),
    ({"items": [{"value": 7, "presentation": "Item", "id": 1},
                {"value": 8, "presentation": "Other"}]}, r"\.items\[1\]\.id: expected"),
    ({"items": [{"value": 7, "presentation": "Item", "id": 7}], "lastId": 1}, r"\.lastId: expected"),
    ({"items": [{"value": "zero\0byte", "presentation": "Item"}]}, r"\.value: expected a string without NUL"),
    ({"items": [{"value": 7, "presentation": {"ru": None}}]}, r"\.presentation\.ru: expected a string"),
])
def test_bad_option_values_fail_before_pack(tmp_path, choices, error):
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, [{"choices": choices}]), tmp_path / "out")
    assert not (tmp_path / "out").exists()
