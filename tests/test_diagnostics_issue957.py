"""Диагностика, машинные коды и явно запрошенные данные (#957)."""
import json
import sys

import pytest
import test_ordinary_form_data as forms
from test_skd_edit import _template

import v8unpack_agent.scan_forms as scanner
from v8unpack_agent import cli, ordinary_form_cli, runner, search_cli, skd_extractor
from v8unpack_agent.ordinary_form_data import capture_ordinary_form
from v8unpack_agent.search_api import collect_search_corpus
from v8unpack_agent.search_fragments import fragment_corpus

extraction = forms.extraction

MARKER = "Synthetic Marker957"
TAIL = ["a", "b", "c", "d", "source.bsl"]
POSIX = "/" + "/".join(["home", MARKER, *TAIL])
WINDOWS = chr(92).join(["C:", "Users", MARKER, *TAIL])


def _clean(text):
    assert "Marker957" not in text
    assert "Traceback" not in text


@pytest.mark.parametrize("command", [
    "restore-ordinary-form", "add-ordinary-form-button",
    "remove-ordinary-form-menu-item", "replace-skd-query",
])
@pytest.mark.parametrize("path", [POSIX, WINDOWS], ids=["posix", "nt"])
def test_editor_usage_never_echoes_local_prefix(command, path, capsys):
    argv = [command, "source", "out"]
    if command == "add-ordinary-form-button":
        argv += ["--prototype", "Node", "--name", "Go", "--caption", "Go",
                 "--handler", "OnGo", "--handler-body", "body", "--vertical-offset", path]
    elif command == "restore-ordinary-form":
        argv += ["--right-edge", path]
    elif command == "replace-skd-query":
        argv += ["--dataset", "D", "--query-file", "query", path]
    else:
        argv += ["--panel", "Panel", "--name", "Item", path]
    with pytest.raises(SystemExit) as result:
        ordinary_form_cli.main(argv)
    assert result.value.code == 2
    out, err = capsys.readouterr()
    assert out == "" and command in err
    _clean(err)


@pytest.mark.parametrize("path", [POSIX, WINDOWS], ids=["posix", "nt"])
def test_invalid_mode_has_stable_machine_result(path, capsys, monkeypatch):
    assert cli.main(["root", "--report-path", "report", "--json", "--mode", path]) == 2
    out, err = capsys.readouterr()
    assert json.loads(out)["error"] == {"code": "arguments_invalid"}
    assert "--mode" in err
    _clean(err + out)
    assert search_cli.main(["query", "root", "--query", "x", "--mode", path]) == 2
    out, err = capsys.readouterr()
    assert not out and len(err.splitlines()) == 1
    _clean(err)
    monkeypatch.setattr(sys, "argv", ["scan_forms", "root", "--mode", path])
    with pytest.raises(SystemExit) as result:
        scanner.main()
    assert result.value.code == 2
    out, err = capsys.readouterr()
    assert not out and "--mode" in err
    _clean(err)


@pytest.mark.parametrize("code", sorted(scanner.SCAN_WARNING_CODES))
def test_all_scan_reasons_survive_serialization(code):
    raw = scanner._format_scan_warning(code, f"warning {POSIX}")
    index = scanner.FormScanIndex(scan_warnings=[raw])
    warning, = index.to_dict()["scan_warnings"]
    _clean(warning)
    assert scanner.scan_warning_code(warning) == code
    assert index.scan_warnings == [raw]


def test_scanner_keeps_reason_at_each_boundary(tmp_path, monkeypatch, caplog, capsys):
    root, report = tmp_path / "export", tmp_path / "report.json"
    folder = root / "DataProcessor" / "Example" / "Form" / "F"
    folder.mkdir(parents=True)
    (folder / "Form.json").write_bytes(b"{}")
    (folder / "Form.elem.json").write_bytes(b'{"elements":[{"name":"Field","type":"InputField"}]}')
    with monkeypatch.context() as patch:
        def fail(*args, **kwargs):
            raise OSError(f"read_denied {WINDOWS}")
        patch.setattr(scanner, "_scan_form_dir", fail)
        index = scanner.scan_forms(root)
    assert "error scanning" in caplog.text and "read_denied" in caplog.text
    warning = next(w for w in index.scan_warnings if scanner.scan_warning_code(w) == "FORM_SCAN_ERROR")
    assert "read_denied" in warning
    _clean(warning + caplog.text)
    entry, = index.forms
    entry.warnings.append(warning)
    target = tmp_path / "index.json"
    index.save(target)
    _clean(target.read_text(encoding="utf-8"))
    reloaded = scanner.FormScanIndex.load(target, root=root)
    assert scanner.scan_warning_code(reloaded.forms[0].warnings[-1]) == "FORM_SCAN_ERROR"
    monkeypatch.setattr(runner, "_discover_forms", lambda *a, **kw: reloaded)
    assert cli.main([str(root), "--report-path", str(report), "--skip-skd", "--json"]) == 3
    out, err = capsys.readouterr()
    _clean(out + err + report.read_text(encoding="utf-8"))
    envelope = json.loads(out)
    assert envelope["status"] == "degraded"
    assert envelope["data"]["scan_warnings"] == len(index.scan_warnings)
    row, = json.loads(report.read_bytes())["objects"]
    assert row["reason_code"] == "form_scan_error" and row["stage"] == "scan"


def test_source_is_data_in_restore_and_search(extraction, tmp_path, capsys):
    root, folder = extraction
    source = ("// " + POSIX + "\r\n").encode()
    (folder / "Form.obj.bsl").write_bytes(source)
    bundle, output = tmp_path / "capture.json", tmp_path / "out"
    data = capture_ordinary_form(root, "Form/Main")
    bundle.write_bytes(json.dumps(data).encode())
    assert ordinary_form_cli.main(["restore-ordinary-form", str(bundle), str(output)]) == 0
    assert capsys.readouterr() == ("", "")
    assert (output / "Form.obj.bsl").read_bytes() == source
    export = tmp_path / "export"
    export.mkdir()
    (export / "Configuration.802.bsl").write_bytes(source)
    fragments = fragment_corpus(collect_search_corpus(export))
    key = fragments.fragments[0].document.artifact.artifact_id
    argv = ["query", str(export), "--query", key, "--search-mode", "exact"]
    assert search_cli.main(argv) == 0
    out, err = capsys.readouterr()
    _clean(out + err)
    assert search_cli.main([*argv, "--include-text"]) == 0
    out, err = capsys.readouterr()
    assert POSIX in json.loads(out)["context"]["text"]
    assert not err


def test_skd_diagnostics_are_separate_from_requested_values(tmp_path, monkeypatch):
    folder = tmp_path / MARKER / "a" / "b" / "c" / "d"
    folder.mkdir(parents=True)
    for extract in (skd_extractor.extract_skd_queries, skd_extractor.extract_all_skd_queries):
        result = extract(folder, write_json=False)
        assert result.warnings
        _clean(str(result.warnings))
    source = folder / "Template.bin"
    source.write_bytes(_template(("First", POSIX)))
    result = skd_extractor.extract_skd_queries(folder, write_json=False)
    assert result.template_path == str(source) and result.datasets[0]["query"] == POSIX

    def fail(*args):
        raise OSError(WINDOWS)
    monkeypatch.setattr(skd_extractor, "_read_xml_from_v8_container", fail)
    batch = skd_extractor.extract_all_skd_queries(folder, write_json=False)
    row, = batch.results
    assert row.status == "error" and row.warnings and batch.warnings
    _clean(str(row.warnings + batch.warnings))


def test_editor_error_keeps_code_without_input_or_extra_lines(extraction, tmp_path, monkeypatch, capsys):
    root, _ = extraction
    data = capture_ordinary_form(root, "Form/Main")
    bundle, output = tmp_path / "capture.json", tmp_path / "out"
    bundle.write_bytes(json.dumps(data).encode())

    def unavailable(*args, **kwargs):
        raise ordinary_form_cli.OrdinaryFormDataError(f"invalid layout\n{WINDOWS} [code=FORM_SCAN_ERROR]")

    monkeypatch.setattr(ordinary_form_cli, "restore_ordinary_form", unavailable)
    assert ordinary_form_cli.main(["restore-ordinary-form", str(bundle), str(output)]) == 2
    out, err = capsys.readouterr()
    assert not out and not output.exists()
    assert len(err.splitlines()) == 1 and scanner.scan_warning_code(err.strip()) == "FORM_SCAN_ERROR"
    _clean(err)


@pytest.mark.parametrize("path", [POSIX, WINDOWS], ids=["posix", "nt"])
def test_failed_report_envelope_exposes_only_file_name(path, tmp_path, monkeypatch, capsys):
    def denied(report, target):
        raise cli.RunReportWriteError(f"permission denied {target}")
    monkeypatch.setattr(cli, "write_post_run_report", denied)
    assert cli.main([str(tmp_path), "--report-path", path, "--json", "--skip-skd"]) == 5
    out, err = capsys.readouterr()
    envelope = json.loads(out)
    assert envelope["error"] == {"code": "report_write_failed"}
    assert envelope["data"]["report"]["file_name"] == "source.bsl"
    _clean(out + err)
