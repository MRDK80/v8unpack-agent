"""Ошибка разметки не скрывает дрейф соседней формы и не означает удаление."""
import json
from pathlib import Path

import pytest

from v8unpack_agent.drift_checker import DriftReport, check_drift
from v8unpack_agent.scan_forms import scan_forms


@pytest.mark.parametrize("with_code", [False, True])
@pytest.mark.parametrize(("payload", "reason"), [
    (None, "read_error"),
    (b'{"elements":[]}', "empty_structure"),
    (b'{"unknown":42}', "unsupported_format"),
    (b'{', "invalid_json"),
    (b'{"elements":[{"name":"Field"}]}', None),
])
def test_unavailable_layout(tmp_path, monkeypatch, with_code, payload, reason):
    root, index, report = tmp_path / "source", tmp_path / "scan.json", tmp_path / "out.json"
    files = []
    for name in ("Test", "Other"):
        folder = root / "Catalog" / "A" / "CatalogForm" / name
        folder.mkdir(parents=True)
        if with_code:
            (folder / "CatalogForm.obj.bsl").write_bytes(b"// code")
        files.append(folder / "CatalogForm.elem.json")
        files[-1].write_bytes(b'{"elements":[{"name":"Field"}]}')
    scan_forms(root, save_to=index)
    first, other = files
    if payload is None:
        read = Path.read_text

        def fail_one(path, *args, **kwargs):
            if path == first:
                raise PermissionError("test")
            return read(path, *args, **kwargs)

        monkeypatch.setattr(Path, "read_text", fail_one)
    else:
        first.write_bytes(payload)
    other.write_bytes(b'{"elements":[{"name":"Changed"}]}')
    result = check_drift(root, index, save_to=report)
    assert result.structure_unavailable == ({"Catalog/A/CatalogForm/Test": reason} if reason else {})
    assert result.structure_modified == ["Catalog/A/CatalogForm/Other"]
    assert result.has_drift and not (result.modified or result.removed or result.added or result.stale_extractions)
    assert DriftReport.load_from(report) == result
    old = json.loads(report.read_bytes())
    del old["structure_unavailable"]
    report.write_text(json.dumps(old), encoding="utf-8")
    assert DriftReport.load_from(report).structure_unavailable == {}
    other.write_bytes(b'{"elements":[{"name":"Field"}]}')
    only = check_drift(root, index)
    assert only.has_drift == bool(reason)
    assert not only.structure_modified
