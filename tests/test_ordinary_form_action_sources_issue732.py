"""Native action source IDs are resolved against the original form inventory."""

import json

import pytest

from examples.ordinary_form_generator.action_source_transfer import (
    resolve_action_sources,
)
from examples.ordinary_form_generator.generate import generate


def _description():
    return {
        "version": 1, "title": "Sources", "size": [300, 180], "module": "case.bsl",
        "attributes": [{"name": "Data", "type": "valueTable"}],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"name": "Missing", "kind": "commandPanel", "rect": [4, 4, 280, 28],
             "commands": [], "autoFill": False, "actionSource": {"sourceId": 83}},
            {"name": "Resolved", "kind": "commandPanel", "rect": [4, 32, 280, 56],
             "commands": [], "autoFill": True, "actionSource": {"sourceId": 7}},
            {"name": "Rows", "kind": "table", "attribute": "Data", "rect": [4, 60, 280, 160]},
        ]}],
    }


def test_missing_and_resolved_sources_survive_build(tmp_path):
    source = tmp_path / "case.json"
    original = _description()
    source.write_text(json.dumps(original), encoding="utf-8")
    (tmp_path / "case.bsl").write_text("", encoding="utf-8")
    native_controls = {7: "Rows", 11: "Missing", 12: "Resolved"}

    with pytest.raises(ValueError, match="missing keys: control"):
        generate(source, tmp_path / "before")
    translated = resolve_action_sources(original, native_controls)
    panels = translated["pages"][0]["controls"]
    assert panels[0]["actionSource"] is None
    assert panels[1]["actionSource"] == {"control": "Rows"}
    assert original["pages"][0]["controls"][0]["actionSource"] == {"sourceId": 83}

    artifact = generate(source, tmp_path / "out", native_controls=native_controls)
    recovered = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    rows_id = recovered["Main/Rows"]["id"]
    assert recovered["Main/Missing"]["raw"][4][2] == "4294967295"
    assert recovered["Main/Missing"]["raw"][2][1][3] == "0"
    assert recovered["Main/Resolved"]["raw"][4][2] == rows_id
    assert recovered["Main/Resolved"]["raw"][2][1][3] == "1"


def test_existing_source_must_be_transferred():
    with pytest.raises(ValueError, match="does not name a transferred table"):
        resolve_action_sources(_description(), {83: "Untransferred", 7: "Rows"})


def test_command_names_do_not_replace_control_names():
    description = _description()
    description["pages"][0]["controls"][1]["commands"] = [
        {"name": "Rows", "kind": "separator", "title": ""},
    ]
    translated = resolve_action_sources(description, {7: "Rows"})
    assert translated["pages"][0]["controls"][1]["actionSource"] == {"control": "Rows"}


def test_existing_named_source_is_preserved():
    description = _description()
    description["pages"][0]["controls"][1]["actionSource"] = {"control": "Rows"}
    translated = resolve_action_sources(description, {})
    assert translated["pages"][0]["controls"][1]["actionSource"] == {"control": "Rows"}


def test_missing_source_with_auto_fill_requires_more_evidence():
    description = _description()
    description["pages"][0]["controls"][0]["autoFill"] = True
    with pytest.raises(ValueError, match="missing source with autoFill enabled"):
        resolve_action_sources(description, {7: "Rows"})


@pytest.mark.parametrize("source_id", [True, -1, 4294967296, "83"])
def test_invalid_native_source_id_is_rejected(source_id):
    description = _description()
    description["pages"][0]["controls"][0]["actionSource"] = {"sourceId": source_id}
    with pytest.raises(ValueError, match="expected a 32-bit integer"):
        resolve_action_sources(description, {7: "Rows"})
