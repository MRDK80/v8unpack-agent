"""Жизненный цикл разметки не зависит от наличия модуля."""
import json

import pytest

from v8unpack_agent.drift_checker import check_drift
from v8unpack_agent.scan_forms import scan_forms


@pytest.mark.parametrize("code,event", [(True, "deleted"), (False, "deleted"), (True, "legacy"), (True, "added")])
def test_layout_lifecycle(tmp_path, code, event):
    root, index = tmp_path / "source", tmp_path / "index.json"
    folder = root / "Catalog" / "A" / "CatalogForm" / "F"
    folder.mkdir(parents=True)
    layout = folder / "CatalogForm.elem.json"
    content = b'{"elements":[{"name":"Field","type":"InputField"}]}'
    if code:
        (folder / "CatalogForm.obj.bsl").write_bytes(b"// code")
    if event != "added":
        layout.write_bytes(content)
    data = scan_forms(root).to_dict()
    row = data["forms"][0]
    if event == "legacy":
        del data["schema_version"], row["elem_sha256"], row["elem_json_path"]
    elif event == "deleted":
        assert row["elem_sha256"]
    index.write_text(json.dumps(data), encoding="utf-8")
    if event == "added":
        layout.write_bytes(content)
    else:
        layout.unlink()
    report = check_drift(root, index)
    assert not (report.modified or report.stale_extractions or report.added or report.removed)
    assert report.structure_modified == ([] if event == "legacy" else ["Catalog/A/CatalogForm/F"])
    assert report.has_drift == (event != "legacy")
