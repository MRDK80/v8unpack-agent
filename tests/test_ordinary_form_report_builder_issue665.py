"""Preserve report builder providers and the native property selectors."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_TABLES = [
    ("Отбор", 0, "4652c4ec-1d1d-4af4-b835-e33fcb43af8c", "0e9cdf36-6766-4c9d-b31b-08edb1404abb", ["2"]),
    ("ДоступныеПоля", 1, "4d599114-9432-447f-ab67-2d9aafbce68e", "faf09f19-d53d-4c77-b74f-c58f57530346",
     ["2", "0", "0", "0", "1"]),
    ("Порядок", 2, "0bbd3a56-3629-40a6-bf30-f3ea76d721a5", "de673751-81ff-41a8-8de6-39bc49971960", ["1"]),
    ("ВыбранныеПоля", 3, "12cf13c1-b5a6-4d5b-b089-f8faad42f56d", "72ef1f4c-2696-40ac-ac9a-9aee494a1b07", ["1"]),
    ("ИзмеренияСтроки", 4, "c7a7b7cd-91cd-41cc-9790-e0e9fa39e766", "788d52cc-d78d-4830-bf07-f880b1a63efe", ["1"]),
    ("ИзмеренияКолонки", 5, "c7a7b7cd-91cd-41cc-9790-e0e9fa39e766", "788d52cc-d78d-4830-bf07-f880b1a63efe", ["1"]),
    ("УсловноеОформление", 6, "7dd764b6-b22f-4712-8edc-c0d634340e60", "add2dce3-ca1f-4e62-ba6a-dfa47bda01d6", ["1"]),
]
_BUILDER = "0dda99d9-ae9f-43d2-b7ac-44f3fb0d4059"


def _probe(folder, nested):
    attrs = [{"name": "Builder", "type": "cfg:ReportBuilder"}] if nested else []
    controls = []
    for index, (member, _, type_id, _, _) in enumerate(_TABLES):
        if nested:
            binding = f"Builder.{member}"
        else:
            binding = f"Rows{index}"
            attrs.append({"name": binding, "type": {"typeId": type_id}})
        controls.append({
            "kind": "table", "name": f"Grid{index}", "attribute": binding,
            "rect": [10, 10 + index * 45, 205, 50 + index * 45],
        })
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Collections", "size": [240, 340], "module": "module.bsl",
        "attributes": attrs, "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize("nested", [False, True])
def test_report_builder_collections_round_trip_direct_and_nested(tmp_path, nested):
    artifact = generate(_probe(tmp_path, nested), tmp_path / "out")
    repeat = artifact.parent / "repeat"
    form = repeat / "Form/MainForm"
    elems = json.loads((form / "Form.elem.json").read_bytes())
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    attributes = {item["name"]: item for item in elems["props"]}
    if nested:
        assert attributes["Builder"]["raw"][-1] == ['"Pattern"', ['"#"', _BUILDER]]
    for index, (_, selector, type_id, provider, settings) in enumerate(_TABLES):
        grid = elems["data"][f"Main/Grid{index}"]
        raw = grid["raw"]
        assert raw[2][1] == ['"Pattern"', ['"#"', type_id]]
        assert raw[2][3] == [provider, settings]
        attr = attributes["Builder" if nested else f"Rows{index}"]
        path = ["2", [attr["id"]], [str(selector)]] if nested else ["1", [attr["id"]]]
        assert [grid["id"], path] in layout[2][3]
    if nested:
        copy_info = json.loads((repeat / "ExternalDataProcessor.json").read_bytes())["copyinfo"][0][3]
        assert all([[str(n)], _BUILDER, [str(n)]] in copy_info for n in range(7))


def test_available_fields_provider_preserves_select_and_order_independently(tmp_path):
    source = _probe(tmp_path, True)
    description = json.loads(source.read_bytes())
    original = description["pages"][0]["controls"][1]
    description["pages"][0]["controls"] += [
        dict(original, name="Selection", availableFields="select"),
        dict(original, name="Ordering", availableFields="order"),
    ]
    source.write_text(json.dumps(description), encoding="utf-8")
    artifact = generate(source, tmp_path / "out")
    elements = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    available = [elements[f"Main/{name}"]["raw"][2][3] for name in ("Grid1", "Selection", "Ordering")]
    assert available == [
        ["faf09f19-d53d-4c77-b74f-c58f57530346", ["2", "0", "0", "0", "1"]],
        ["faf09f19-d53d-4c77-b74f-c58f57530346", ["2", "1", "0", "0", "0"]],
        ["faf09f19-d53d-4c77-b74f-c58f57530346", ["2", "0", "0", "0", "1"]],
    ]


@pytest.mark.parametrize(("index", "setting", "error"), [
    (1, "other", r"availableFields: expected order or select"),
    (0, "select", r"availableFields: requires the report builder"),
])
def test_available_fields_mode_rejects_other_providers_and_values(tmp_path, index, setting, error):
    source = _probe(tmp_path, True)
    description = json.loads(source.read_bytes())
    description["pages"][0]["controls"][index]["availableFields"] = setting
    source.write_text(json.dumps(description), encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out")
