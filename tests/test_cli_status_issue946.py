"""Сверка обоих режимов CLI с фактическим содержимым отчёта (#946)."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import pytest

from v8unpack_agent import cli, runner


def _fail_stage(*args, **kwargs):
    raise RuntimeError("stage failed")


def _deny_stat(monkeypatch, blocked):
    original = Path.stat

    def stat(path, **kwargs):
        if path == blocked:
            raise PermissionError(f"private path: {blocked}")
        return original(path, **kwargs)

    monkeypatch.setattr(Path, "stat", stat)


@pytest.mark.parametrize("json_mode", [False, True], ids=["text", "json"])
@pytest.mark.parametrize(
    "scenario,write_failure,code,status,error",
    [
        ("ok", None, 0, "ok", None),
        ("degraded", None, 3, "degraded", None),
        ("fatal", None, 4, "fatal", "pipeline_fatal"),
        ("ok", "missing", 5, "write_error", "report_write_failed"),
        ("degraded", "denied", 5, "write_error", "report_write_failed"),
        ("fatal", "denied", 6, "fatal_and_write_error", "pipeline_fatal_and_report_write_failed"),
    ],
)
def test_run_result(tmp_path, monkeypatch, capsys, json_mode, scenario, write_failure, code, status, error):
    root = tmp_path / "export"
    modules = root / "CommonModule"
    (modules / "Sample").mkdir(parents=True)
    (modules / "Sample" / "CommonModule.obj.bsl").write_text("// sample", encoding="utf-8")
    (root / "Configuration.app.bsl").write_bytes(b"")
    degraded = scenario != "ok"
    if degraded:
        (modules / "Empty").mkdir()
        (modules / "Empty" / "CommonModule.obj.bsl").write_bytes(b"")
        (modules / "Missing").mkdir()
    fatal = scenario == "fatal"
    if fatal:
        # Отказ после обработки модулей сохраняет уже полученные результаты.
        monkeypatch.setattr(runner, "extract_all_skd_queries", _fail_stage)

    written = write_failure is None
    # Индекс учитывает четыре модуля конфигурации, пустой и три отсутствующих.
    expected = {
        "found": 3 if degraded else 1,
        "complete": 1,
        "partial": int(degraded),
        "failed": int(degraded),
        "excluded": 4,
    }
    directory = tmp_path / "output"
    if write_failure != "missing":
        directory.mkdir()
    target = directory / "report.json"
    if write_failure == "denied":
        target.write_bytes(b"previous")
        _deny_stat(monkeypatch, directory)
    argv = [str(root), "--include-module-index", "--report-path", str(target)]
    assert cli.main(argv + (["--json"] if json_mode else [])) == code
    out, err = capsys.readouterr()
    assert "private path" not in err and str(tmp_path) not in err
    assert ("фатальная ошибка" in err) is fatal
    assert ("не удалось записать отчёт" in err) is not written
    assert len(err.splitlines()) == int(fatal) + int(not written)

    if written:
        report = json.loads(target.read_text(encoding="utf-8"))
        assert report["run"]["completed"] is not fatal
        assert (report["fatal_error"] is not None) is fatal
        counts = Counter(item["status"] for item in report["objects"])
        summary = report["summary"]
        for key in ("complete", "partial", "failed", "excluded"):
            assert counts[key] == summary[key]
        assert summary["discovered"] == len(report["objects"]) == summary["found"] + counts["excluded"]
        assert summary["found"] == counts["complete"] + counts["partial"] + counts["failed"]
        assert {key: summary[key] for key in expected} == expected
    elif write_failure == "denied":
        assert target.read_bytes() == b"previous"
    else:
        assert not target.exists()

    if not json_mode:
        assert out.splitlines() == [
            "обнаружено: {found}, complete: {complete}, partial: {partial}, "
            "failed: {failed}, excluded: {excluded}".format(**expected),
            "промпт-символов: 0",
            "предупреждений сканера: 0",
        ] + (["отчёт записан"] if written else [])
        return

    assert out.count("\n") == 1
    payload = json.loads(out)
    assert payload["exit_code"] == code
    assert payload["ok"] is (code == 0)
    assert payload["status"] == status
    assert payload["error"] == ({"code": error} if error else None)
    data = payload["data"]
    assert data["report"]["written"] is written
    assert data["summary"] == expected
    assert data["completed"] is not fatal
    assert data["degraded"] is degraded
    assert (data["fatal_error"] is not None) is fatal
    if fatal:
        assert data["fatal_error"]["reason_code"] == runner.FATAL_SKD_FAILED
        if written:
            for key, value in data["fatal_error"].items():
                assert report["fatal_error"][key] == value


@pytest.mark.parametrize("json_mode", [False, True], ids=["text", "json"])
@pytest.mark.parametrize("scenario", ["arguments", "root", "internal"])
def test_no_report_without_outcome(tmp_path, monkeypatch, capsys, json_mode, scenario):
    root = tmp_path / "export"
    root.mkdir()
    target = tmp_path / "report.json"
    argv = [str(root), "--report-path", str(target)]
    if scenario == "root":
        _deny_stat(monkeypatch, root)
    elif scenario == "arguments":
        argv += ["--mode", "invalid"]
    else:
        monkeypatch.setattr(cli, "run_pipeline", _fail_stage)
    code = 4 if scenario == "internal" else 2
    assert cli.main(argv + (["--json"] if json_mode else [])) == code
    out, err = capsys.readouterr()
    assert not target.exists()
    assert err and "private path" not in err and "Traceback" not in err
    if not json_mode:
        assert out == ""
        return
    payload = json.loads(out)
    assert payload["exit_code"] == code
    assert payload["ok"] is False
    assert payload["data"] is None
    assert payload["error"]["code"] == {
        "arguments": "arguments_invalid",
        "root": "export_root_invalid",
        "internal": "internal_error",
    }[scenario]
