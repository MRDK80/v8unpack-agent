"""Preserve ordinary-page availability through transfer, assembly and extraction."""

import json
from pathlib import Path

import pytest

from examples.ordinary_form_generator.generate import generate
from scripts import transfer_ut_page_visibility_issue1050 as page_transfer

FORM = Path("Form/MainForm/Form.elem.json")


def _page(name, **settings):
    return {"name": name, "title": name, "controls": [], **settings}


def _description(tmp_path, pages):
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Page availability", "size": [260, 160],
        "module": "module.bsl", "attributes": [], "pages": pages,
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("", encoding="utf-8")
    return source


def test_root_and_nested_page_availability_round_trip(tmp_path):
    pages = [
        _page("Start"),
        _page("HiddenLegacy", visible=False),
        _page("HiddenDisabled", visible=False, enabled=False),
        _page("VisibleDisabled", enabled=False),
        _page("ExplicitEnabled", enabled=True),
    ]
    panel = {"kind": "panel", "name": "Tabs", "rect": [10, 10, 250, 140], "pages": pages}
    source = _description(tmp_path, [_page("Start", controls=[panel]), *pages[1:]])
    artifact = generate(source, tmp_path / "out")

    for stage in ("source", "repeat"):
        data = json.loads((artifact.parent / stage / FORM).read_bytes())["data"]
        for parent in ("", "Start/Tabs/"):
            records = [data[parent + page["name"]]["raw"] for page in pages]
            assert [tuple(map(str, record[4:6])) for record in records] == [
                ("1", "1"), ("0", "1"), ("0", "0"), ("1", "0"), ("1", "1"),
            ]


@pytest.mark.parametrize("value", [None, 0, 1, "false"])
def test_non_boolean_page_availability_fails_before_build(tmp_path, value):
    output = tmp_path / "out"
    with pytest.raises(ValueError, match=r"description\.pages\[0\]\.enabled: expected true or false"):
        generate(_description(tmp_path, [_page("Main", enabled=value)]), output)
    assert not output.exists()


@pytest.mark.parametrize("include_availability", [False, True])
def test_transfer_page_availability_is_opt_in(tmp_path, monkeypatch, include_availability):
    input_dir = tmp_path / "input"
    input_dir.mkdir()
    panel = {
        "kind": "panel", "name": "Tabs", "rect": [10, 10, 250, 140],
        "pages": [_page("Start"), _page("Hidden")],
    }
    source = _description(input_dir, [_page("Main", controls=[panel])])
    rows = [
        ["3", [], "", "", "1", "1", '"Start"'],
        ["3", [], "", "", "0", "0", '"Hidden"'],
    ]
    monkeypatch.setattr(page_transfer, "native_panel_rows", lambda *_: rows)
    out = tmp_path / "transferred"
    options = {"include_availability": True} if include_availability else {}
    assert page_transfer.transfer(tmp_path / "Form.bin", "Tabs", "Hidden", source, out, **options) is False
    document = json.loads((out / source.name).read_bytes())
    panels = list(page_transfer.declaration_panels(document))
    expected = _page("Hidden", visible=False)
    if include_availability:
        expected["enabled"] = False
    assert panels[0]["pages"] == [_page("Start"), expected]
