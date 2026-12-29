"""Отсутствие индекса и повреждение существующего файла имеют разный контракт."""
import json
from pathlib import Path

import pytest

from v8unpack_agent.drift_checker import check_drift


@pytest.fixture(params=[False, True])
def tree(tmp_path, request):
    root = tmp_path / "source"
    root.mkdir()
    if request.param:
        folder = root / "Catalog" / "A" / "CatalogForm" / "F"
        folder.mkdir(parents=True)
        (folder / "CatalogForm.obj.bsl").write_bytes(b"// code")
    return root, tmp_path / "index.json", request.param


@pytest.mark.parametrize(("payload", "error"), [
    (b'{"forms":', json.JSONDecodeError),
    (b'{"schema_version":999,"forms":[]}', ValueError),
    (b'{}', ValueError),
    (b'{"forms":[{}]}', ValueError),
    (b'{"forms":{}}', ValueError),
    (None, PermissionError),
])
def test_bad_baseline_stops_before_report(tree, payload, error, monkeypatch):
    root, index, _ = tree
    report = index.with_name("report.json")
    index.write_bytes(payload or b'{"forms":[]}')
    saved = index.read_bytes()
    if payload is None:
        read = Path.read_text

        def fail_index(path, *args, **kwargs):
            if path == index:
                raise PermissionError("test")
            return read(path, *args, **kwargs)

        monkeypatch.setattr(Path, "read_text", fail_index)
    with pytest.raises(error):
        check_drift(root, index, save_to=report)
    assert not report.exists()
    assert index.read_bytes() == saved


def test_first_run_and_protect_baseline(tree):
    root, index, populated = tree
    first = check_drift(root, index)
    assert first.added == (["Catalog/A/CatalogForm/F"] if populated else [])
    assert first.has_drift == populated
    assert not index.exists()
    index.write_bytes(b'{"forms":[]}')
    with pytest.raises(ValueError, match="save_to"):
        check_drift(root, index, save_to=index)
    assert index.read_bytes() == b'{"forms":[]}'
