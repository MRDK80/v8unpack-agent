"""Preserve the open button on bound and unbound ordinary selection fields."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


@pytest.mark.parametrize("bound", [False, True])
@pytest.mark.parametrize(("options", "encoded"), [({}, "0"), ({"openButton": False}, "0"), ({"openButton": True}, "1")])
def test_select_field_open_button_survives_reextract(tmp_path, bound, options, encoded):
    control = {"kind": "selectField", "name": "Pick", "rect": [10, 10, 120, 27], **options}
    if bound:
        control["attribute"] = "Option"
    source = tmp_path / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Selection", "size": [160, 90], "module": "form.bsl",
        "attributes": [{"name": "Option", "type": "string"}] if bound else [],
        "pages": [{"name": "Main", "title": "", "controls": [control]}],
    }), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("// No initialization\n", encoding="utf-8")
    artifact = generate(source, tmp_path / "out")
    result = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    field = result["data"]["Main/Pick"]
    assert field["raw"][2][1][10] == encoded
    assert field.get("prop") == ("Option" if bound else None)


@pytest.mark.parametrize("value", [None, 0, "true"])
def test_select_field_rejects_non_boolean_open_button(tmp_path, value):
    source = tmp_path / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Selection", "size": [160, 90], "module": "form.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [{
            "kind": "selectField", "name": "Pick", "rect": [10, 10, 120, 27], "openButton": value,
        }]}],
    }), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("// No initialization\n", encoding="utf-8")
    with pytest.raises(ValueError, match="openButton: expected a boolean"):
        generate(source, tmp_path / "out")


def test_open_handler_stays_attached_to_unbound_select_field(tmp_path):
    source = tmp_path / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Selection", "size": [160, 90], "module": "form.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [{
            "kind": "selectField", "name": "Pick", "rect": [10, 10, 120, 27],
            "openButton": True, "events": {"onOpen": "OpenPick"},
        }]}],
    }), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("Процедура OpenPick(Элемент, СтандартнаяОбработка)\nКонецПроцедуры\n",
                                         encoding="utf-8")
    artifact = generate(source, tmp_path / "out")
    result = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())
    field = result["data"]["Main/Pick"]["raw"]
    assert field[2][1][10] == "1"
    assert field[2][2][1][2][1] == '"OpenPick"'


@pytest.mark.parametrize("bound", [False, True])
def test_open_button_coexists_with_saved_choices(tmp_path, bound):
    control = {
        "kind": "selectField", "name": "Pick", "rect": [10, 10, 120, 27],
        "openButton": True, "choices": {"items": [{"value": "A", "presentation": "Option A"}]},
    }
    if bound:
        control["attribute"] = "Option"
    source = tmp_path / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Selection", "size": [160, 90], "module": "form.bsl",
        "attributes": [{"name": "Option", "type": "string"}] if bound else [],
        "pages": [{"name": "Main", "title": "", "controls": [control]}],
    }), encoding="utf-8")
    (tmp_path / "form.bsl").write_text("// No initialization\n", encoding="utf-8")
    artifact = generate(source, tmp_path / "out")
    field = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]["Main/Pick"]
    presentation = field["raw"][2][1]
    assert presentation[10] == "1"
    assert presentation[25] == "1"
    assert "Option A" in json.dumps(presentation[26])
    assert field.get("prop") == ("Option" if bound else None)
