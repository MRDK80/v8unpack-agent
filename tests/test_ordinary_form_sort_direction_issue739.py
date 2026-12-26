"""Preserve the platform sort direction in fields and screen columns."""

import json
import zlib
from base64 import b64decode
from xml.etree import ElementTree

import pytest

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.type_patterns import wire_pattern, xml_type

UUID = "8acd280e-c29c-4543-8be7-7f78cad52c06"
PATTERN = ['"Pattern"', ['"#"', UUID]]


def _form(folder, controls, attributes, module=""):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1,
        "title": "Sort direction",
        "size": [180, 95],
        "module": "module.bsl",
        "attributes": attributes,
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text(module, encoding="utf-8")
    artifact = generate(source, folder / "out")
    repeat = artifact.parent / "repeat/Form/MainForm"
    elements = json.loads((repeat / "Form.elem.json").read_bytes())["data"]
    return elements, (repeat / "Form.obj.bsl").read_text(encoding="utf-8-sig")


@pytest.mark.parametrize("editor", ["sortDirection", "ent:SortDirection", {"typeId": UUID}])
def test_sort_direction_field_preserves_value_pattern(tmp_path, editor):
    elements, _ = _form(tmp_path, [{
        "name": "Direction", "kind": "field", "rect": [4, 4, 155, 24],
        "attribute": "Order", "editorType": editor,
    }], [{"name": "Order", "type": "sortDirection"}])
    assert elements["Main/Direction"]["prop"] == "Order"
    assert elements["Main/Direction"]["raw"][2][1] == PATTERN


def test_sort_direction_in_xml_metadata():
    entry = ElementTree.fromstring("<Type>ent:SortDirection</Type>")
    assert wire_pattern((xml_type(entry, "ent:SortDirection", None, "SortOrder"),)) == PATTERN


def test_sort_direction_keeps_screen_column_and_typed_rows(tmp_path):
    elements, module = _form(tmp_path, [{
        "name": "Grid", "kind": "table", "attribute": "Rows", "rect": [4, 4, 156, 80],
        "columns": [{"name": "Order", "title": "Order", "type": "ent:SortDirection"}],
        "staticColumns": [{
            "name": "OrderColumn", "title": "Order", "width": 18, "data": "Order",
            "valueType": {"typeId": UUID}, "editorType": "sortDirection",
        }],
    }], [{"name": "Rows", "type": "valueTable"}], "// @DeclaredTables\nInitializeDeclaredTables();\n")
    column = elements["Main/Grid"]["raw"][2][2][1][23][1][1][1][1]
    assert column[35] == PATTERN
    encoded = column[39][0][0].removeprefix("#base64:")
    editor = zlib.decompress(b64decode(encoded)[18:], -15)
    assert f'{{"#",{UUID}}}' in "".join(editor[8:].decode("utf-8-sig").split())
    assert 'Новый ОписаниеТипов("НаправлениеСортировки")' in module
