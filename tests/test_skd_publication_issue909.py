"""Жизненный цикл результата СКД при повторном запуске (#909)."""
from __future__ import annotations

import json
import os
from codecs import BOM_UTF8
from pathlib import Path

import pytest

from v8unpack_agent import cli
from v8unpack_agent.skd_extractor import (
    STATUS_ERROR,
    STATUS_SCHEMA_WITHOUT_DATASETS,
    extract_all_skd_queries,
    extract_skd_queries,
)

OUTPUT = "skd_queries.json"
EMPTY = BOM_UTF8 + b"<DataCompositionSchema/>"


def _template(owner: Path, name: str) -> Path:
    path = owner / "Template" / name / "Template.bin"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(BOM_UTF8 + (
        f'<DataCompositionSchema><DataSet Name="{name}">'
        f'<Query>ВЫБРАТЬ 10 КАК Значение{name}</Query></DataSet></DataCompositionSchema>'
    ).encode())
    return path


@pytest.mark.parametrize("batch", [False, True])
@pytest.mark.parametrize("replacement", [EMPTY, b"broken", None])
def test_refresh_without_queries(tmp_path, batch, replacement):
    owner = tmp_path / "Report" / "One"
    template = _template(owner, "A")
    output = owner / OUTPUT
    run = extract_all_skd_queries if batch else extract_skd_queries
    root = tmp_path if batch else owner
    assert run(root).skd_extracted
    assert output.exists()
    if replacement is None:
        template.unlink()
    else:
        template.write_bytes(replacement)

    result = run(root)
    assert not result.skd_extracted
    assert not output.exists()
    if replacement is None and batch:
        assert result.results == []
    else:
        item = result.results[0] if batch else result
        assert item.status == (STATUS_SCHEMA_WITHOUT_DATASETS if replacement == EMPTY else STATUS_ERROR)


def test_partial_batch_does_not_retain_failed_or_missing_sources(tmp_path):
    owner = tmp_path / "Report" / "First"
    _template(owner, "A")
    second = _template(owner, "B")
    other = tmp_path / "Report" / "Second"
    removed = _template(other, "C")
    assert extract_all_skd_queries(tmp_path).skd_extracted
    second.write_bytes(b"broken")
    removed.unlink()
    batch = extract_all_skd_queries(tmp_path)
    assert batch.skd_extracted and batch.results[1].status == STATUS_ERROR
    assert json.loads((owner / OUTPUT).read_bytes()) == batch.results[0].datasets
    assert not (other / OUTPUT).exists()


def test_missing_template_directory_only_cleans_known_report_owners(tmp_path):
    owner = tmp_path / "Report" / "One"
    template = _template(owner, "A")
    assert extract_all_skd_queries(tmp_path).skd_extracted
    template.unlink()
    template.parent.rmdir()
    template.parent.parent.rmdir()
    unrelated = tmp_path / "notes" / OUTPUT
    unrelated.parent.mkdir()
    original = (owner / OUTPUT).read_bytes()
    unrelated.write_bytes(original)

    assert not extract_all_skd_queries(tmp_path).results
    assert not (owner / OUTPUT).exists()
    assert unrelated.read_bytes() == original


def test_read_only_modes_leave_old_results_intact(tmp_path):
    root = tmp_path / "export"
    owner = root / "Report" / "One"
    template = _template(owner, "A")
    assert extract_skd_queries(owner).skd_extracted
    template.write_bytes(EMPTY)

    def contents():
        return {p: p.read_bytes() if p.is_file() else None for p in root.rglob("*")}

    original = contents()
    assert not extract_all_skd_queries(root, write_json=False).skd_extracted
    assert not extract_skd_queries(owner, write_json=False).skd_extracted
    assert cli.main([str(root), "--skip-skd", "--report-path", str(tmp_path / "run.json")]) == 0
    assert contents() == original


@pytest.mark.parametrize("batch", [False, True])
def test_replace_failure_preserves_previous_file_and_reports_error(tmp_path, monkeypatch, batch):
    template = _template(tmp_path, "A")
    run = extract_all_skd_queries if batch else extract_skd_queries
    assert run(tmp_path).skd_extracted
    target = tmp_path / OUTPUT
    previous = target.read_bytes()
    template.write_bytes(template.read_bytes().replace(b"10", b"20"))

    def fail(source, destination):
        assert Path(destination) == target
        assert json.loads(Path(source).read_bytes()) != json.loads(previous)
        assert target.read_bytes() == previous
        raise OSError("replace failed")

    monkeypatch.setattr(os, "replace", fail)
    result = run(tmp_path)
    assert not result.skd_extracted
    for item in result.results if batch else [result]:
        assert item.status == STATUS_ERROR and item.warnings
    assert target.read_bytes() == previous
    assert {p.name for p in tmp_path.iterdir()} == {OUTPUT, "Template"}


def test_preserve_foreign_files_and_bound_output_root(tmp_path):
    root = tmp_path / "Report" / "Parent" / "Export"
    root.mkdir(parents=True)
    path = _template(root, "A")
    direct = root / "Template.bin"
    direct.write_bytes(path.read_bytes())
    path.unlink()
    assert extract_all_skd_queries(root).skd_extracted
    owned = root / OUTPUT
    assert owned.exists()
    sibling = root / "notes" / OUTPUT
    sibling.parent.mkdir()
    sibling.write_bytes(owned.read_bytes())
    owned.write_bytes(b'{"foreign": true}')
    assert not extract_all_skd_queries(root).skd_extracted
    direct.write_bytes(EMPTY)
    extract_skd_queries(root)
    extract_all_skd_queries(root)
    assert owned.read_bytes() == b'{"foreign": true}'
    assert sibling.exists()
    assert not (root.parent / OUTPUT).exists()


def test_cleanup_failure_with_no_surviving_template_is_reported(tmp_path, monkeypatch):
    owner = tmp_path / "Report" / "One"
    template = _template(owner, "A")
    assert extract_all_skd_queries(tmp_path).skd_extracted
    template.unlink()
    target = owner / OUTPUT
    previous = target.read_bytes()
    unlink = Path.unlink

    def fail(path, *args, **kwargs):
        if path == target:
            raise PermissionError
        return unlink(path, *args, **kwargs)

    monkeypatch.setattr(Path, "unlink", fail)
    batch = extract_all_skd_queries(tmp_path)
    assert not batch.skd_extracted and batch.warnings
    assert len(batch.results) == 1
    assert batch.results[0].status == STATUS_ERROR
    assert batch.results[0].template_path is None
    assert target.read_bytes() == previous


def test_output_symlink_and_referenced_file_are_preserved(tmp_path):
    owner = tmp_path / "Report" / "One"
    template = _template(owner, "A")
    other = tmp_path / "other.json"
    other.write_bytes(b'["unchanged"]')
    target = owner / OUTPUT
    try:
        target.symlink_to(other)
    except OSError:
        pytest.skip("symlink not available")
    assert extract_skd_queries(owner).status == STATUS_ERROR
    template.write_bytes(EMPTY)
    extract_all_skd_queries(tmp_path)
    assert target.is_symlink()
    assert other.read_bytes() == b'["unchanged"]'


def test_replacing_windows_result_refreshes_contents(tmp_path):
    path = _template(tmp_path, "A")
    assert extract_skd_queries(tmp_path).skd_extracted
    target = tmp_path / OUTPUT
    target.write_bytes(target.read_bytes().replace(b"\n", b"\r\n"))
    path.write_bytes(path.read_bytes().replace(b"10", b"20"))
    result = extract_skd_queries(tmp_path)
    assert result.skd_extracted
    assert "20" in result.datasets[0]["query"]
    assert json.loads(target.read_bytes()) == result.datasets
