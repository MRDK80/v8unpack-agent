"""Host policy, validator and publication remain independent (#960)."""
import json

import pytest
from test_task_evidence_issue496 import fixture

from examples import verified_export_report as host


def test_host_selects_a_source_and_publishes_only_checked_facts(tmp_path):
    result = host.demo(tmp_path)
    assert result["status"] == "committed"
    envelope = result["provenance"]
    assert envelope["producer_request"] == "demo"
    assert envelope["value_semantics"] == "untrusted_data"
    assert envelope["fields"][0]["pointer"] == "/report/function_names/0"
    report = json.loads((tmp_path / "output" / "report.json").read_text(encoding="utf-8"))
    assert report == envelope["report"] == {"function_names": ["Actual"]}


@pytest.mark.parametrize(("source", "expected"), [
    (None, "unavailable"),
    ("#If Server Then\n#EndIf\n", "unsupported"),
    ("Function Broken() Export\n", "incomplete"),
])
def test_no_complete_report_on_failure(tmp_path, source, expected):
    root, output = tmp_path / "input", tmp_path / "output"
    output.mkdir()
    entry, index, path = fixture(root, source or "")
    if source is None:
        path.unlink()
    result = host.export_report(root, index, entry.module_id, request="demo",
                                output=output, allow_write=True)
    assert result["status"] == expected and result["reason"]
    assert "provenance" not in result
    assert not list(output.iterdir())


def test_independent_permissions_and_validation(tmp_path, monkeypatch):
    root, output = tmp_path / "input", tmp_path / "output"
    output.mkdir()
    entry, index, _ = fixture(root, "Function Actual() Export\nEndFunction\n")
    args = root, index, entry.module_id
    denied = host.export_report(*args, request="demo", output=output)
    assert denied == {"status": "blocked", "reason": "write_not_authorized"}

    original = host.make_report_proposal

    def wrong_report(contract):
        proposal = original(contract)
        proposal["report"]["function_names"] = ["Invented"]
        return proposal

    monkeypatch.setattr(host, "make_report_proposal", wrong_report)
    rejected = host.export_report(*args, request="demo", output=output, allow_write=True)
    assert rejected == {"status": "blocked", "reason": "report_mismatch"}
    assert not list(output.iterdir())
