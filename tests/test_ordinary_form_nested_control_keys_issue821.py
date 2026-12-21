"""Round-trip nested same-name controls and their control-to-control links."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


@pytest.fixture
def declaration(tmp_path):
    tabs = []
    for side in ("First", "Second"):
        tabs.append({
            "name": side,
            "title": side,
            "controls": [{
                "kind": "label",
                "name": "Entry",
                "key": f"{side}Entry",
                "title": side,
                "rect": [4, 4, 90, 23],
                "anchors": {"bottom": [{"control": f"{side}Entry", "edge": "top", "offset": 19}, None]},
            }],
        })
    tabs[0]["controls"].append({
        "kind": "label",
        "name": "Follower",
        "title": "Linked",
        "rect": [92, 4, 150, 23],
        "anchors": {"left": [{"control": "SecondEntry", "edge": "right", "offset": 2}, None]},
    })
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return {
        "version": 1,
        "title": "Sample",
        "size": [200, 125],
        "module": "module.bsl",
        "attributes": [],
        "pages": [{
            "name": "Main",
            "title": "Main",
            "controls": [{"kind": "panel", "name": "Tabs", "rect": [4, 4, 194, 120], "pages": tabs}],
        }],
    }


def _write_description(tmp_path, declaration):
    source = tmp_path / "description.json"
    source.write_text(json.dumps(declaration), encoding="utf-8")
    return source


def test_nested_repeated_names_keep_native_paths_and_anchor_targets(tmp_path, declaration):
    artifact = generate(_write_description(tmp_path, declaration), tmp_path / "out")
    elements = artifact.parent / "repeat" / "Form" / "MainForm" / "Form.elem.json"
    recovered = json.loads(elements.read_text(encoding="utf-8"))["data"]
    first = recovered["Main/Tabs/First/Entry"]
    second = recovered["Main/Tabs/Second/Entry"]
    assert first["id"] != second["id"]
    for entry in (first, second):
        assert entry["raw"][-2][1] == '"Entry"'
        assert entry["raw"][-3][7][1] == ["2", entry["id"], "0", "19"]
    follower = recovered["Main/Tabs/First/Follower"]
    assert follower["raw"][-3][8][1] == ["2", second["id"], "3", "2"]


def test_nested_anchor_rejects_ambiguous_native_name(tmp_path, declaration):
    tabs = declaration["pages"][0]["controls"][0]["pages"]
    follower = tabs[0]["controls"][1]
    follower["anchors"]["left"][0]["control"] = "Entry"
    source = _write_description(tmp_path, declaration)
    output = tmp_path / "out"

    with pytest.raises(ValueError, match=r"\.anchors\.left: unknown control 'Entry' in this panel"):
        generate(source, output)

    assert not output.exists()
