"""Frozen manifest, explicit annotations and anonymized counters (#988)."""
import hashlib
import json

import pytest

from scripts.form_fixture_issue500 import write_fixture
from scripts.measure_static import compare, measure
from scripts.static_gold import benchmark
from v8unpack_agent.form_evidence import MAX_BYTES

REV = "a" * 40


def _record(root, mid, large=False):
    meta, elem = write_fixture(root, ["Code"], form_name=mid)
    bsl = meta.with_suffix(".obj.bsl")
    bsl.write_bytes(b'Procedure Build()\r\nX=Items.Add("Secret", Type("FormField"));\r\nX.Width=9;\r\nEndProcedure')
    if large:
        elem.write_bytes(b" " * MAX_BYTES + elem.read_bytes())
    row = {"id": mid}
    for path, prefix in [(bsl, ""), (meta, "metadata_"), (elem, "elem_")]:
        row[prefix + "path"] = path.relative_to(root).as_posix()
        row[prefix + "sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return row


def test_only_labelled_modules_contribute_to_quality(tmp_path):
    records = [_record(tmp_path, "PrivateA"), _record(tmp_path, "PrivateB", True)]
    manifest = {"root": str(tmp_path), "modules": records}
    labels = {"PrivateA": {"expected": [["element_add", 2]], "excluded": [["property_set", 3]]}}
    first = measure(manifest, labels, "strict", REV)
    assert first["balance"] == {
        "modules": 2, "kind_CommonForm": 2, "labelled": 1, "unlabelled": 1,
        "labelled_complete": 1, "unlabelled_complete": 0,
    }
    assert first["reasons"] == {"declarations_byte_budget": 1}
    assert first["labelled_quality"] == {
        "tp": 1, "fp": 0, "fn": 0, "predictions": 1, "expected": 1, "precision": 1, "recall": 1,
    }
    assert not any(value in json.dumps(first) for value in ("Private", "Secret", str(tmp_path), ".bsl"))
    records.reverse()
    assert first == measure(manifest, labels, "strict", REV)
    second = measure(manifest, labels, "probe", REV)
    assert second["labelled_quality"] == first["labelled_quality"]
    assert compare(first, second)["availability"]["complete"] == 1
    assert compare(first, second)["reasons"]["declarations_byte_budget"] == -1
    unlabelled = measure(manifest, {}, "strict", REV)
    assert unlabelled["labelled_quality"] is None
    with pytest.raises(ValueError, match="incompatible"):
        compare(first, unlabelled)


def test_unavailable_still_counts_as_missed_when_labelled(tmp_path):
    manifest = {"root": str(tmp_path), "modules": [_record(tmp_path, "Large", True)]}
    labels = {"Large": {"expected": [["element_add", 2]], "excluded": []}}
    result = measure(manifest, labels, "strict", REV)
    assert result["labelled_quality"]["fn"] == 1
    assert result["labelled_quality"]["precision"] is None
    assert result["labelled_quality"]["recall"] == 0
    assert measure(manifest, labels, "probe", REV)["labelled_quality"]["fp"] == 1


@pytest.mark.parametrize("error", ["changed", "duplicate", "outside", "unknown", "overlap"])
def test_invalid_input_is_not_silently_excluded(tmp_path, error):
    root = tmp_path / "export"
    row = _record(root, "A")
    records, labels = [row], {}
    if error == "changed":
        (root / row["metadata_path"]).write_bytes(b"{}")
    elif error == "duplicate":
        records.append(dict(row, id="B"))
    elif error == "outside":
        (tmp_path / "elsewhere").write_bytes(b"")
        row["path"] = "../elsewhere"
    elif error == "unknown":
        labels["B"] = {"expected": [], "excluded": []}
    else:
        labels["A"] = {"expected": [["element_add", 2]], "excluded": [["element_add", 2]]}
    with pytest.raises(ValueError):
        measure({"root": str(root), "modules": records}, labels, "strict", REV)


def test_integrated_gold_by_group():
    groups = benchmark()["groups"]
    assert {name: (g["tp"], g["fp"], g["fn"]) for name, g in groups.items()} == {
        "form": (3, 0, 0), "type": (5, 0, 0), "ref": (2, 0, 0),
        "bsl": (5, 0, 0), "dynamic": (4, 0, 0),
    }
