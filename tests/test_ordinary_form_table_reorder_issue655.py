"""Preserve row-order settings separately for each list and tree table."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_MODULE = "Процедура Pick()\nКонецПроцедуры\n"


def _description(folder, domain, settings):
    attributes, controls = [], []
    for index, setting in enumerate(settings):
        name = f"Grid{index}"
        attribute = f"Rows{index}"
        attributes.append({"name": attribute, "type": domain})
        controls.append({
            "kind": "table", "name": name, "attribute": attribute,
            "rect": [10, 10 + index * 80, 190, 80 + index * 80],
            **setting,
        })
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Rows", "size": [200, 320], "module": "module.bsl",
        "attributes": attributes, "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text(_MODULE, encoding="utf-8")
    return source


def _unpack(artifact):
    form = artifact.parent / "repeat/Form/MainForm"
    assert (form / "Form.obj.bsl").read_text(encoding="utf-8-sig") == _MODULE
    tables = json.loads((form / "Form.elem.json").read_bytes())["data"]
    return [tables[f"Main/Grid{index}"]["raw"] for index in range(3)]


@pytest.mark.parametrize("domain", ["valueList", "valueTree"])
def test_row_order_flag_does_not_leak_between_controls_or_replace_other_settings(tmp_path, domain):
    source = _description(tmp_path, domain, [{"reorderRows": False}, {}, {"reorderRows": True}])
    updated = _unpack(generate(source, tmp_path / "with-options"))
    source = _description(tmp_path, domain, [{}, {}, {}])
    previous = _unpack(generate(source, tmp_path / "legacy"))
    assert [table[2][3][1][2] for table in updated] == ["0", "1", "1"]
    assert [table[2][3][1][2] for table in previous] == ["1", "1", "1"]
    updated[0][2][3][1][2] = "1"
    assert updated == previous


@pytest.mark.parametrize(("domain", "setting", "error"), [
    ("valueList", 1, r"\.reorderRows: expected"),
    ("valueTree", None, r"\.reorderRows: expected"),
    ("valueTable", False, r"\.reorderRows: requires a valueList or valueTree provider"),
])
def test_bad_row_order_setting_fails_before_build(tmp_path, domain, setting, error):
    with pytest.raises(ValueError, match=error):
        generate(_description(tmp_path, domain, [{"reorderRows": setting}]), tmp_path / "out")
    assert not (tmp_path / "out").exists()
