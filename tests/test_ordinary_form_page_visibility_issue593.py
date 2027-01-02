"""Preserve initial visibility on root and nested ordinary-form pages."""

import json
from pathlib import Path

import pytest
from v8unpack.v8unpack import build, extract

from examples.ordinary_form_generator.generate import generate

FORM = Path("Form/MainForm/Form.elem.json")


def _page(name, **settings):
    return {"name": name, "title": "", "controls": [], **settings}


def _source(tmp_path, pages):
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Page visibility", "size": [260, 160],
        "module": "module.bsl", "attributes": [], "pages": pages,
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def _pages(data, parent=""):
    return [(name, data[f"{parent}{name}"]["raw"]) for name in data[f"{parent}-pages-"]]


@pytest.mark.parametrize("names", [("Start", "Hidden", "Shown"), ("", "", "")])
def test_root_and_nested_page_visibility_round_trip(tmp_path, names):
    root, hidden_root, shown_root = names
    panel = {
        "kind": "panel", "name": "Tabs", "rect": [10, 10, 250, 140],
        "pages": [_page(root), _page(hidden_root, visible=False), _page(shown_root, visible=True)],
    }
    source = _source(tmp_path, [
        _page(root, controls=[panel]), _page(hidden_root, visible=False), _page(shown_root, visible=True),
    ])
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat"
    stages = [artifact.parent / "source", repeat]
    if root:
        # The named-page case can be opened through the plain saby entry points.
        repacked = tmp_path / "repacked.epf"
        second = tmp_path / "second"
        options = {"auto_include": False}
        build(str(repeat), str(repacked), processes=1, options=options)
        extract(str(repacked), str(second), processes=1, options=options)
        stages.append(second)

    expected_keys = list(names) if root else ["@0", "@1", "@2"]
    for stage in stages:
        data = json.loads((stage / FORM).read_bytes())["data"]
        for parent in ("", f"{expected_keys[0]}/Tabs/"):
            records = _pages(data, parent)
            assert [name for name, _ in records] == expected_keys
            assert [row[4] for _, row in records] == ["1", "0", "1"]
            assert [row[5] for _, row in records] == ["1", "1", "1"]
            assert [row[6] for _, row in records] == [f'"{name}"' for name in names]


@pytest.mark.parametrize("value", [None, 0, 1, "false"])
def test_non_boolean_page_visibility_fails_before_build(tmp_path, value):
    output = tmp_path / "out"
    with pytest.raises(ValueError, match=r"description\.pages\[0\]\.visible: expected true or false"):
        generate(_source(tmp_path, [_page("Main", visible=value)]), output)
    assert not output.exists()
