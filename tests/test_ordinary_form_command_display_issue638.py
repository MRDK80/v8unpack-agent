"""Command display modes preserve the command binding and caption."""

import json
from copy import deepcopy
from itertools import count
from uuid import UUID

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_hello import contract_containers

ZERO = "00000000-0000-0000-0000-000000000000"
MENU = "b78f2e80-ec68-11d4-9dcf-0050bae2bc79"
CLOSE = [6, 4294967295, ZERO, 142, [1, 99, MENU, 55, 1], 0, 1]
MODES = {"auto": 0, "text": 1, "image": 2, "textAndImage": 3}


def _source(folder, commands):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Button presentation", "size": [400, 200],
        "attributes": [],
        "pages": [{"name": "Main", "title": "", "controls": [{
            "kind": "commandPanel", "name": "Actions", "rect": [0, 0, 380, 35], "commands": commands,
        }]}],
        "module": "form.bsl",
    }), encoding="utf-8")
    (folder / "form.bsl").write_text("Procedure Handle(Item)\nEndProcedure\n", encoding="utf-8")
    return source


def _panel(folder, name, commands, monkeypatch):
    # Keep command identities stable so the test observes any unintended changes to action bindings.
    identities = count(1)
    monkeypatch.setattr(contract_containers, "uuid4", lambda: UUID(int=next(identities)))
    artifact = generate(_source(folder, commands), folder / name)
    records = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    return records["Main/Actions"]["raw"]


def test_each_display_mode_only_changes_the_menu_item(tmp_path, monkeypatch):
    commands = [
        {"name": "SaveDraft", "title": "Save Draft", "handler": "Handle"},
        {"name": "Close", "title": "Close", "standardAction": CLOSE},
    ]
    baseline = _panel(tmp_path, "legacy", commands, monkeypatch)
    assert baseline[2][1][7][-1][6][10] == baseline[2][1][7][-1][8][10] == "0"
    for mode, value in MODES.items():
        updated = _panel(tmp_path, mode, [dict(item, display=mode) for item in commands], monkeypatch)
        expected = deepcopy(baseline)
        for index in (6, 8):
            expected[2][1][7][-1][index][10] = str(value)
        assert updated == expected


@pytest.mark.parametrize("value", [None, 0, True, "unknown"])
def test_display_requires_a_known_mode(tmp_path, value):
    path = _source(tmp_path, [{
        "name": "Example", "title": "Example", "handler": "Handle", "display": value,
    }])
    with pytest.raises(ValueError, match=r"display: expected auto, text, image or textAndImage"):
        load_description(path)
