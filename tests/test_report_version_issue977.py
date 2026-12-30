"""Сверка таблиц версий с реальными артефактами пустой выгрузки."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from v8unpack_agent import cli, runner
from v8unpack_agent.forms_index import FormsIndex
from v8unpack_agent.scan_forms import scan_forms

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("document", ["README.md", "docs/pipeline.md"])
def test_schema_table_matches_output(tmp_path, capsys, document):
    root = tmp_path / "export"
    root.mkdir()
    target = tmp_path / "post-run.json"
    assert cli.main([str(root), "--report-path", str(target), "--json"]) == 0
    envelope = json.loads(capsys.readouterr().out)
    report = json.loads(target.read_text(encoding="utf-8"))
    assert report["schema_version"] == runner.SCHEMA_VERSION == 2
    assert envelope["data"]["report"]["schema_version"] == report["schema_version"]
    assert envelope["schema_version"] == cli.JSON_SCHEMA_VERSION

    text = (ROOT / document).read_text(encoding="utf-8")
    section = text.split("## Версии схем", 1)[1].split("\n## ", 1)[0]
    rows = [line.split("|") for line in section.splitlines() if line.startswith("|")]
    for label, version in (
        ("post-run report", report["schema_version"]),
        ("FormsIndex", FormsIndex().to_dict()["schema_version"]),
        ("FormScanIndex", scan_forms(root).to_dict()["schema_version"]),
        ("--json", envelope["schema_version"]),
    ):
        published = [row[2].split()[0].strip("`") for row in rows if label in row[1]]
        assert published == [json.dumps(version)], label


def test_disabling_reference_resolution_keeps_current_schema(tmp_path):
    options = runner.RunOptions(tmp_path, include_reference_resolution=False)
    report = runner.run_pipeline(options).report
    assert report.completed
    assert report.schema_version == 2
    assert "reference_resolution" not in report.to_dict()["summary"]
    assert replace(report, schema_version=1).to_dict()["schema_version"] == 1
