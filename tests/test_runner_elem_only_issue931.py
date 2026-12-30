"""Форма без модуля в реальном CLI, от скана до сохранённого отчёта."""
import json

import pytest

from v8unpack_agent import cli, runner
from v8unpack_agent.scan_forms import _discover_forms, _format_scan_warning


@pytest.mark.parametrize(("valid", "extra", "code", "reason"), [
    (True, False, 0, None),
    (True, True, 3, "form_scan_error"),
    (False, False, 3, "elem_index_unavailable"),
    (False, True, 3, "elem_index_unavailable"),
])
def test_form_without_module(tmp_path, monkeypatch, capsys, valid, extra, code, reason):
    root, report = tmp_path / "export", tmp_path / "post.json"
    folder = root / "DataProcessor" / "Example" / "Form" / "F"
    folder.mkdir(parents=True)
    (folder / "Form.json").write_bytes(b"{}")
    (folder / "Form.elem.json").write_bytes(b'{"elements":[{"name":"Field","type":"InputField"}]}' if valid else b"{}")
    if extra:
        def with_error(*args, **kwargs):
            index = _discover_forms(*args, **kwargs)
            index.forms[0].warnings.append(_format_scan_warning("FORM_SCAN_ERROR", "extra"))
            return index

        monkeypatch.setattr(runner, "_discover_forms", with_error)
    rc = cli.main([str(root), "--report-path", str(report), "--skip-skd", "--json"])
    data = json.loads(report.read_bytes())
    envelope = json.loads(capsys.readouterr().out)
    assert rc == envelope["exit_code"] == code
    assert envelope["data"]["scan_warnings"] == 1
    row, = data["objects"]
    assert row["status"] == ("partial" if reason else "complete")
    assert row.get("reason_code") == reason
    assert row.get("stage") == ("parse_elem" if not valid else "scan" if extra else None)
