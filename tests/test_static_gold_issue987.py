"""Frozen expectations are not obtained by running the scanners."""
from scripts.static_gold import CASES, benchmark, quality, score


def test_versioned_set_is_reproducible_and_has_negative_controls():
    assert len({c.key for c in CASES}) == len(CASES)
    assert all(c.version == 1 and c.reason and c.source is not None for c in CASES)
    result = benchmark()
    assert result == benchmark()
    assert result["schema"] == "static-gold/1"
    assert set(result["groups"]) == {"form", "type", "ref", "bsl", "dynamic"}
    for group, metrics in result["groups"].items():
        cases = [c for c in CASES if c.group == group]
        assert {c.split for c in cases} == {"dev", "accept"}
        assert any(not c.expected for c in cases)
        assert metrics["expected"] == sum(len(c.expected) for c in cases)
        assert metrics["cases"] == len(cases)
    records = {r["id"]: r for r in result["records"]}
    assert records["form.conflict"]["reason"] == "raw_projection_mismatch"
    assert records["form.empty"]["reason"] is None
    assert records["dynamic.shadow"]["observed"] == []
    assert records["dynamic.root"]["observed"] == []
    assert records["dynamic.direct"]["observed"] == ["element_add@2"]
    assert records["ref.conflict"]["observed"] == []


def test_duplicate_is_a_false_positive_and_empty_denominators_are_undefined():
    assert quality(score(["A", "B"], ["A", "A"])) == {
        "tp": 1, "fp": 1, "fn": 1, "predictions": 2, "expected": 2,
        "precision": 0.5, "recall": 0.5,
    }
    empty = quality(score([], []))
    assert empty["precision"] is None and empty["recall"] is None
