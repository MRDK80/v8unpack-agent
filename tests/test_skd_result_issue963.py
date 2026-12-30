"""One state contract for returned data and publication outcomes (#963)."""
import json
from pathlib import Path

import pytest
from test_skd_status_issue287 import EXPECTED, SAMPLES, put

from v8unpack_agent import SkdResult, extract_all_skd_queries, extract_skd_queries
from v8unpack_agent.run_report import RunObjectStatus, skd_status


def test_constructor_preserves_positional_defaults_and_explicit_status():
    assert SkdResult(True, [], []).status == "query_extracted"
    assert SkdResult(False).status == "error"
    assert SkdResult(False, [], ["empty"], "schema_without_query", "T") == SkdResult(
        skd_extracted=False, warnings=["empty"], status="schema_without_query", template_path="T",
    )


@pytest.mark.parametrize("kind", ["query", "no_datasets", "object", "other_kind", "query_tag_unparsed"])
@pytest.mark.parametrize("write_json", [False, True])
def test_single_and_batch_agree(tmp_path, kind, write_json):
    path = put(tmp_path, "A", "T", SAMPLES[kind])
    owner = tmp_path / "Catalog" / "A"
    target = owner / "skd_queries.json"
    single = extract_skd_queries(owner, write_json=write_json)
    batch = extract_all_skd_queries(tmp_path, write_json=write_json)
    assert batch.results == [single]
    assert single.status == EXPECTED[kind]
    assert single.skd_extracted is batch.skd_extracted is (kind == "query")
    assert bool(single.warnings) is bool(batch.warnings) is (kind != "query")
    assert path.read_bytes() == SAMPLES[kind]
    assert target.exists() is (write_json and kind == "query")
    if target.exists():
        assert json.loads(target.read_bytes()) == single.datasets


def test_failed_owner_keeps_data_without_reclassifying_unrelated_templates(tmp_path):
    for name, kind in [("A", "query"), ("B", "no_datasets"), ("C", "query_tag_unparsed"), ("D", "query")]:
        put(tmp_path, "First", name, SAMPLES[kind])
    put(tmp_path, "Second", "A", SAMPLES["query"])
    owner = tmp_path / "Catalog" / "First"
    target = owner / "skd_queries.json"
    target.write_bytes(b"{}")  # Reserved by another writer.
    before = extract_all_skd_queries(tmp_path, write_json=False)
    assert before.results[0] == extract_skd_queries(owner, write_json=False)
    assert not (tmp_path / "Catalog" / "Second" / target.name).exists()

    single = extract_skd_queries(owner)
    batch = extract_all_skd_queries(tmp_path)
    assert batch.results[0] == single
    for pos in (0, 3):
        failed = batch.results[pos]
        assert failed.status == "error" and not failed.skd_extracted
        assert failed.datasets == before.results[pos].datasets and failed.datasets
        assert failed.template_path == before.results[pos].template_path
        assert len(failed.warnings) == 1 and target.name in failed.warnings[0]
        assert skd_status(failed.skd_extracted, has_warnings=bool(failed.warnings),
                          status=failed.status) == (RunObjectStatus.FAILED, "skd_not_extracted")
    assert batch.results[1:3] == before.results[1:3]
    assert target.read_bytes() == b"{}"
    assert batch.skd_extracted and batch.results[4] == before.results[4]


def test_failed_cleanup_appends_diagnostic_and_keeps_source(tmp_path, monkeypatch):
    path = put(tmp_path, "A", "T", SAMPLES["query"])
    owner = tmp_path / "Catalog" / "A"
    target = owner / "skd_queries.json"
    assert extract_skd_queries(owner).skd_extracted
    path.write_bytes(SAMPLES["no_datasets"])
    empty = extract_skd_queries(owner, write_json=False)
    unlink = Path.unlink

    def deny(output, *args, **kwargs):
        if output == target:
            raise PermissionError
        return unlink(output, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", deny)
    failed = extract_skd_queries(owner)
    assert extract_all_skd_queries(tmp_path).results == [failed]
    assert failed.status == "error" and not failed.skd_extracted and not failed.datasets
    assert failed.template_path == str(path)
    assert failed.warnings[:-1] == empty.warnings
    assert target.name in failed.warnings[-1]
