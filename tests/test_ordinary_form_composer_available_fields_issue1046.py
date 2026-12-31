"""Round-trip the direct paths to available filter and order fields in BP."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_COMPOSER = "cab0d12b-3c88-4993-8edc-8c3827cadc7d"
_STRUCTURE = "3c72ff56-7e04-4385-bc03-92d4bd6c351c"
_FILTER = "f6841c6b-6c71-4c82-ae9e-d08b49db326c"
_ORDER = "11743ff3-2db3-4cfc-9404-90ed8209437f"
_AVAILABLE_FIELDS = "9d9f5b23-a154-4b09-8a43-d8f7cbcff42e"
_PROVIDER = ["52443d85-454a-4d26-8c5d-e0fc71a8e23b", ["2", "0"]]


def _description(folder, binding):
    source = folder / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Composer available fields", "size": [180, 90],
        "module": "module.bsl",
        "attributes": [{"name": "Composer", "type": "dcsset:SettingsComposer"}],
        "pages": [{"name": "Main", "title": "", "controls": [{
            "kind": "table", "name": "Fields", "rect": [4, 4, 175, 85],
            "attribute": {"root": "Composer", **binding},
        }]}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize(("selector", "parent"), [(1, _FILTER), (3, _ORDER)], ids=["filter", "order"])
@pytest.mark.parametrize("explicit", [False, True], ids=["inferred", "explicit"])
def test_direct_available_fields_round_trip(tmp_path, selector, parent, explicit):
    binding = {"path": [0, selector, 0]}
    if explicit:
        binding.update(type={"typeId": _AVAILABLE_FIELDS}, parentTypeIds=[None, _STRUCTURE, parent])
    artifact = generate(_description(tmp_path, binding), tmp_path / "out")
    repeat = artifact.parent / "repeat"
    form = repeat / "Form/MainForm"
    elements = json.loads((form / "Form.elem.json").read_bytes())
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    copyinfo = json.loads((repeat / "ExternalDataProcessor.json").read_bytes())["copyinfo"][0][3]
    table = elements["data"]["Main/Fields"]
    root, = (prop for prop in elements["props"] if prop["name"] == "Composer")

    steps = [["0"], [str(selector)], ["0"]]
    parents = [_COMPOSER, _STRUCTURE, parent]
    assert dict(layout[2][3][1:])[table["id"]] == ["4", [root["id"]], *steps]
    assert table["raw"][2][1] == ['"Pattern"', ['"#"', _AVAILABLE_FIELDS]]
    assert table["raw"][2][3] == _PROVIDER
    assert all([step, parent_id, step] in copyinfo[1:] for step, parent_id in zip(steps, parents))


@pytest.mark.parametrize(("binding", "error"), [
    ({"path": [0, 1, 1], "parentTypeIds": [None, _STRUCTURE, _FILTER]},
     r"attribute\.type: specify the terminal domain"),
    ({"path": [0, 3, 0], "type": "valueTable"},
     r"attribute\.type: does not match terminal metadata member"),
    ({"path": [0, 1, 0], "parentTypeIds": [None, _STRUCTURE, _ORDER]},
     r"attribute\.parentTypeIds\[2\]: does not match the property context"),
], ids=["unobserved-selector", "wrong-terminal-type", "wrong-parent"])
def test_direct_available_fields_reject_unsupported_context(tmp_path, binding, error):
    with pytest.raises(ValueError, match=error):
        generate(_description(tmp_path, binding), tmp_path / "out")
    assert not (tmp_path / "out").exists()
