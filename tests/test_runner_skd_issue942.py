"""Одна строка отчёта на макет, включая схемы без запроса и прочие макеты."""
import json
from collections import Counter

import pytest
from test_skd_status_issue287 import EXPECTED, SAMPLES, put, run_walkthrough

from v8unpack_agent import cli
from v8unpack_agent.skd_extractor import extract_all_skd_queries


def run(root, *args):
    report = root.parent / "post.json"
    code = cli.main([str(root), "--report-path", str(report), *args])
    return code, json.loads(report.read_bytes())


@pytest.mark.parametrize("kind", sorted(SAMPLES))
def test_one_layout(tmp_path, kind):
    root = tmp_path / "source"
    put(root, "A", "T", SAMPLES[kind])
    code, report = run(root)
    expected = EXPECTED[kind]
    status = {"query_extracted": "complete", "error": "failed"}.get(expected, "excluded")
    assert code == (3 if status == "failed" else 0)
    assert report["summary"]["discovered"] == report["summary"][status] == 1
    row, = report["objects"]
    assert row["status"] == status
    if status == "excluded":
        assert (row["stage"], row["reason_code"]) == ("skd", expected)


@pytest.mark.parametrize("error", [False, True])
def test_mixed_package_and_walkthrough(tmp_path, error):
    root = tmp_path / "source"
    kinds = ["object", "query", "no_datasets", "other_kind"]
    if error:
        kinds.append("garbage")
    for pos, kind in reversed(list(enumerate(kinds))):
        put(root, "A", f"T{pos}", SAMPLES[kind])
    batch = extract_all_skd_queries(root, write_json=False)
    assert [r.status for r in batch.results] == [EXPECTED[k] for k in kinds]
    code, report = run(root)
    assert code == (3 if error else 0)
    assert [row["object"] for row in report["objects"]] == [
        f"skd_artifact_{n:03d}" for n in range(1, len(kinds) + 1)
    ]
    assert [row.get("reason_code") for row in report["objects"]] == [
        "schema_without_query", None, "schema_without_datasets", "not_schema"
    ] + (["skd_not_extracted"] if error else [])
    skipped_code, skipped = run(root, "--skip-skd")
    assert skipped_code == 0 and skipped["objects"] == []
    step = run_walkthrough(root)
    counts = Counter(item.status for item in batch.results)
    assert step["status"] == ("degraded" if error else "ok")
    summary = report["summary"]
    assert summary["discovered"] == int(step["batch_results"]) == len(kinds)
    assert summary["complete"] == int(step["success"]) == counts["query_extracted"]
    assert summary["failed"] == int(step["error"]) == counts["error"]
    assert summary["excluded"] == sum(int(step[s]) for s in (
        "schema_without_query", "schema_without_datasets", "not_schema"
    )) == 3
