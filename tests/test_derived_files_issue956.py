"""Общий контракт замены, создания и чтения производных файлов (#956)."""
import json
import os
from pathlib import Path

import pytest
import test_ordinary_form_data as forms
from test_post_run_report_issue196 import _report
from test_skd_edit import _template

from v8unpack_agent.drift_checker import DriftReport
from v8unpack_agent.elem_parser import parse_elem_json
from v8unpack_agent.forms_index import FormsIndex
from v8unpack_agent.ordinary_form_data import capture_ordinary_form
from v8unpack_agent.ordinary_form_restore import restore_ordinary_form
from v8unpack_agent.run_report import write_post_run_report
from v8unpack_agent.scan_forms import FormScanIndex
from v8unpack_agent.skd_edit import replace_skd_query
from v8unpack_agent.skd_extractor import extract_skd_queries

extraction = forms.extraction


@pytest.mark.parametrize("existing", [False, True])
@pytest.mark.parametrize("writer", [
    lambda path: write_post_run_report(_report(), path),
    DriftReport(True, added=["Форма"]).save_to,
    FormsIndex().save,
    FormScanIndex().save,
], ids=["runner", "drift", "forms", "scan"])
def test_failed_replace_does_not_publish(tmp_path, monkeypatch, writer, existing):
    target = tmp_path / "out.json"
    if existing:
        target.write_bytes(b"previous")

    def denied(src, dst):
        assert Path(dst) == target
        assert Path(src).parent == target.parent
        assert json.loads(Path(src).read_bytes())
        raise OSError("replace denied")

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", denied)
        with pytest.raises(OSError):
            writer(target)
    assert list(tmp_path.iterdir()) == ([target] if existing else [])
    if existing:
        assert target.read_bytes() == b"previous"
    writer(target)
    assert json.loads(target.read_bytes())


@pytest.mark.parametrize("kind", ["elem", "skd"])
def test_implicit_destination_preserves_input_on_read_and_write_error(tmp_path, monkeypatch, kind):
    if kind == "elem":
        source = tmp_path / "Form.elem.json"
        source.write_bytes(b'{"tree":[{"name":"Field","type":"InputField"}]}')
        target = tmp_path / "form_elements_index.json"
        target.write_bytes(b"previous")
    else:
        source = tmp_path / "Template.bin"
        source.write_bytes(_template(("First", "SELECT 1")))
        target = tmp_path / "skd_queries.json"
        assert extract_skd_queries(tmp_path).skd_extracted
        source.write_bytes(_template(("First", "SELECT 2")))
    before = {p: p.read_bytes() for p in tmp_path.iterdir()}
    calls = []

    def denied(src, dst):
        calls.append(Path(dst))
        raise OSError("replace denied")

    monkeypatch.setattr(os, "replace", denied)
    if kind == "elem":
        read = parse_elem_json(tmp_path, write_index=False)
        assert not calls and read.elem_index_ok
        result = parse_elem_json(tmp_path)
        assert result.elem_index_ok and result.elements == read.elements
        assert len(result.warnings) == len(read.warnings) + 1
    else:
        assert extract_skd_queries(tmp_path, write_json=False).skd_extracted and not calls
        failed = extract_skd_queries(tmp_path)
        assert not failed.skd_extracted and failed.warnings
    assert calls == [target]
    assert {p: p.read_bytes() for p in tmp_path.iterdir()} == before


@pytest.mark.parametrize("kind", ["form", "skd"])
def test_editor_requires_new_destination(extraction, tmp_path, kind):
    root, folder = extraction
    if kind == "form":
        data = capture_ordinary_form(root, "Form/Main")
        args = (data, folder)
    else:
        source = folder / "Template.bin"
        source.write_bytes(_template(("First", "SELECT 1")))
        args = (source, source)
    before = {p: p.read_bytes() for p in folder.iterdir()}
    with pytest.raises(FileExistsError):
        if kind == "form":
            restore_ordinary_form(*args)
        else:
            replace_skd_query(*args, dataset="First", query="SELECT 2")
    assert {p: p.read_bytes() for p in folder.iterdir()} == before


def test_drift_encoding_failure_preserves_previous_report(tmp_path):
    target = tmp_path / "nested" / "drift.json"
    old = DriftReport(False)
    assert old.save_to(target) == target
    with pytest.raises(UnicodeEncodeError):
        DriftReport(True, added=[chr(0xD800)]).save_to(target)
    assert DriftReport.load_from(target) == old
    assert list(target.parent.iterdir()) == [target]
