"""Declared read-only controls preserve the rest of the ordinary form record."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.generate import generate

MODULE = """Процедура Track(Элемент)
КонецПроцедуры
"""
ATTRIBUTES = {
    "Text": "string", "Rows": "valueTable", "Items": "valueList", "Flag": "boolean",
}
WIDGETS = (
    ("field", {"attribute": "Text", "openButton": True, "events": {"onChange": "Track"}}, (2, 0, 13), False),
    ("selectField", {"attribute": "Text", "events": {"onChange": "Track"}}, (1, 13), False),
    ("table", {"attribute": "Rows"}, (2, 1, 1), True),
    ("listField", {"attribute": "Items"}, (1, 1, 1), True),
    ("listField", {}, (1, 1, 1), True),
    ("graphicalSchemaField", {}, (4,), False),
    ("tableField", {}, (20,), False),
    ("textDocumentField", {}, (5,), False),
)


def _source(folder, controls, *, attributes=ATTRIBUTES, module=MODULE):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Режим просмотра", "size": [400, 280],
        "attributes": [{"name": name, "type": domain} for name, domain in attributes.items()],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
        "module": "form.bsl",
    }, ensure_ascii=False), encoding="utf-8")
    (folder / "form.bsl").write_text(module, encoding="utf-8")
    return source


def _recover(artifact):
    folder = artifact.parent / "repeat/Form/MainForm"
    elements = json.loads((folder / "Form.elem.json").read_bytes())["data"]
    module = (folder / "Form.obj.bsl").read_text(encoding="utf-8-sig")
    return elements, module


def _controls(in_sheet):
    controls = []
    for index, (kind, extra, _, _) in enumerate(WIDGETS):
        for mode_index, read_only in enumerate((True, False)):
            y = 8 + index * 30
            x = 8 + mode_index * 180
            item = {"kind": kind, "name": f"W{index}Mode{mode_index}", **extra}
            if in_sheet:
                item["placement"] = {"start": [mode_index, index, 9, 6], "end": [mode_index, index, 45, 28]}
            else:
                item["rect"] = [x, y, x + 150, y + 22]
            item["readOnly"] = read_only
            controls.append(item)
    return controls


def _placements(controls, in_sheet):
    if in_sheet:
        return [{"kind": "tableField", "name": "Sheet", "rect": [0, 0, 380, 260], "controls": controls}]
    return controls


def _entries(elements, in_sheet):
    if in_sheet:
        return elements["Main/Sheet"]["raw"][-1][1:]
    return [value["raw"] for key, value in elements.items() if key.startswith("Main/")]


@pytest.mark.parametrize("in_sheet", [False, True])
def test_read_only_changes_one_class_slot_independent_of_placement(tmp_path, in_sheet):
    controls = _controls(in_sheet)
    without = [{key: value for key, value in control.items() if key != "readOnly"} for control in controls]
    baseline, old_module = _recover(generate(_source(tmp_path, _placements(without, in_sheet)), tmp_path / "baseline"))
    restored, new_module = _recover(generate(_source(tmp_path, _placements(controls, in_sheet)), tmp_path / "ordered"))
    assert new_module == old_module == MODULE
    for index, (initial, changed) in enumerate(zip(_entries(baseline, in_sheet), _entries(restored, in_sheet), strict=True)):
        control = controls[index]
        _, _, path, inverted = WIDGETS[index // 2]
        read_only = control["readOnly"]
        assert changed[-3][0] == ("3" if in_sheet else "8")
        expected = deepcopy(initial)
        config = expected[2]
        for offset in path[:-1]:
            config = config[offset]
        slot = path[-1]
        if inverted:
            flags = int(config[slot])
            config[slot] = str(flags & ~1024 if read_only else flags | 1024)
        else:
            config[slot] = str(int(read_only))
        assert changed == expected, control["name"]


@pytest.mark.parametrize("static", [False, True])
def test_typed_tables_keep_explicit_mode_and_legacy_initializer(tmp_path, static):
    tables = []
    attributes = {}
    for index, (name, read_only) in enumerate((("Omitted", None), ("Unlocked", False), ("Locked", True))):
        attribute = f"Rows{name}"
        attributes[attribute] = "valueTable"
        table = {
            "name": name, "kind": "table", "attribute": attribute,
            "rect": [10, 10 + index * 85, 370, 75 + index * 85],
            "columns": [{"name": "Key", "title": "Value", "type": "string"}],
        }
        if read_only is not None:
            table["readOnly"] = read_only
        if static:
            table["staticColumns"] = [{"name": "Key", "title": "Value", "width": 15, "data": "Key",
                                       "readOnly": name == "Unlocked"}]
        tables.append(table)
    module = "// @DeclaredTables\nInitializeDeclaredTables();\n"
    elements, compiled = _recover(generate(_source(tmp_path, tables, attributes=attributes, module=module), tmp_path / "out"))
    for name in ("Omitted", "Unlocked", "Locked"):
        raw = elements[f"Main/{name}"]["raw"]
        assert bool(int(raw[2][2][1][1]) & 1024) == (name == "Unlocked")
        if static:
            column = raw[2][2][1][23][1][1][1][1]
            assert bool(int(column[9]) & 2) == (name == "Unlocked")
    assert compiled.count("ТаблицаФормы.ТолькоПросмотр = Ложь;") == 1
    assert 'ЭлементыФормы["Omitted"];\n    ТаблицаФормы.ТолькоПросмотр = Ложь;' in compiled
    assert compiled.count("ТаблицаФормы.ИзменятьСоставСтрок = Истина;") == 3
    assert compiled.count("ТаблицаФормы.СоздатьКолонки();") == (0 if static else 3)
    assert 'Если RowsLocked.Колонки.Найти("Key") = Неопределено Тогда' in compiled


@pytest.mark.parametrize("value", [None, 0, 1, "true", [], {}])
def test_explicit_read_only_requires_boolean(tmp_path, value):
    field = {"kind": "field", "name": "Input", "attribute": "Text", "rect": [0, 0, 100, 25], "readOnly": value}
    with pytest.raises(ValueError, match=r"readOnly: expected true or false"):
        generate(_source(tmp_path, [field]), tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_read_only_is_not_an_option_on_check_box(tmp_path):
    checkbox = {"kind": "checkBox", "name": "Button", "title": "Flag", "attribute": "Flag",
                "rect": [0, 0, 140, 25], "readOnly": True}
    with pytest.raises(ValueError, match="unsupported keys: readOnly"):
        generate(_source(tmp_path, [checkbox]), tmp_path / "out")
    assert not (tmp_path / "out").exists()
