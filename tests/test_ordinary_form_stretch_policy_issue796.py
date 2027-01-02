"""High-level resizing policy preserves the existing low-level layout contract."""

import json
import warnings
from pathlib import Path

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "ordinary_form_generator"


def _source(tmp_path, change):
    spec = json.loads((EXAMPLE / "stretch_policy.json").read_text())
    change(spec)
    source = tmp_path / "stretch_policy.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "stretch_policy.bsl").write_bytes((EXAMPLE / "stretch_policy.bsl").read_bytes())
    return source


def test_stretch_sets_page_edges_and_survives_roundtrip(tmp_path):
    description = load_description(EXAMPLE / "stretch_policy.json")
    field, button, table = description.pages[0].controls
    assert [(a.edge, a.target_edge, a.offset) for a in field.anchors] == [("right", "right", -150)]
    assert [(a.edge, a.target_edge, a.offset) for a in table.anchors] == [
        ("right", "right", -15), ("bottom", "bottom", -35),
    ]
    assert button.anchors  # The independent, explicitly anchored button remains intact.
    artifact = generate(EXAMPLE / "stretch_policy.json", tmp_path / "out")
    assert artifact.is_file()


def test_missing_policy_warns_only_when_opted_in(tmp_path):
    def remove_policy(spec):
        spec["pages"][0]["controls"][0].pop("stretch")
        spec["pages"][0]["controls"][2].pop("stretch")

    source = _source(tmp_path, remove_policy)
    with pytest.warns(UserWarning, match=r"controls\[0\].*without stretch or anchors"):
        description = load_description(source)
    assert not description.pages[0].controls[0].anchors
    spec = json.loads(source.read_text())
    spec["resizable"] = False
    source.write_text(json.dumps(spec), encoding="utf-8")
    with warnings.catch_warnings(record=True) as warnings_seen:
        warnings.simplefilter("always")
        load_description(source)
    assert not warnings_seen


def test_stretch_rejects_conflicting_or_invalid_policy(tmp_path):
    def conflict(spec):
        spec["pages"][0]["controls"][0]["anchors"] = {"right": {"edge": "right", "offset": -150}}

    with pytest.raises(ValueError, match="cannot be combined with anchors"):
        load_description(_source(tmp_path, conflict))
