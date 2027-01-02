"""Ordinary form placement and resize settings survive EPF assembly."""

import json

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate


def _source(folder, **settings):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1,
        "title": "Window",
        "size": [194, 76],
        "attributes": [],
        "pages": [{"name": "Main", "title": "", "controls": []}],
        "module": "form.bsl",
        **settings,
    }), encoding="utf-8")
    (folder / "form.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize(("settings", "flags"), [
    ({}, ["0", "0"]),
    ({"windowLocation": "auto", "resizable": True}, ["0", "0"]),
    ({"windowLocation": "center"}, ["1", "0"]),
    ({"resizable": False}, ["0", "1"]),
    ({"windowLocation": "center", "resizable": False}, ["1", "1"]),
])
def test_window_settings_survive_round_trip(tmp_path, settings, flags):
    artifact = generate(_source(tmp_path, **settings), tmp_path / "output")
    form = artifact.parent / "repeat/Form/MainForm/Form.json"
    record = json.loads(form.read_text(encoding="utf-8"))["form"][0][0]
    assert record[0] == "27"
    assert record[9:11] == flags
    assert record[1][3:5] == record[1][11:13] == ["194", "76"]


@pytest.mark.parametrize("value", [0, "false", None])
def test_resizable_requires_a_boolean(tmp_path, value):
    with pytest.raises(ValueError, match=r"description\.resizable: expected true or false"):
        load_description(_source(tmp_path, resizable=value))


@pytest.mark.parametrize("value", [1, "centered", None, []])
def test_window_location_requires_a_supported_name(tmp_path, value):
    with pytest.raises(ValueError, match=r"description\.windowLocation: expected auto or center"):
        load_description(_source(tmp_path, windowLocation=value))
