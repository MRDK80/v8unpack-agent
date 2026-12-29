"""Исходное наличие модуля не зависит от текущего содержимого выгрузки."""
import json

import pytest

from v8unpack_agent.drift_checker import _index_snapshot
from v8unpack_agent.scan_forms import scan_forms


@pytest.mark.parametrize("with_code", [False, True])
@pytest.mark.parametrize("legacy", [False, True])
def test_baseline_module_presence_survives_move_and_disk_change(tmp_path, with_code, legacy):
    root, moved, path = tmp_path / "old", tmp_path / "new", tmp_path / "index.json"
    folder = root / "Catalog" / "A" / "CatalogForm" / "F"
    folder.mkdir(parents=True)
    bsl = folder / "CatalogForm.obj.bsl"
    (folder / "CatalogForm.elem.json").write_bytes(b"{}")
    if with_code:
        bsl.write_bytes(b"")
    payload = scan_forms(root).to_dict()
    row = payload["forms"][0]
    if legacy:
        del payload["schema_version"]
        del row["bsl_sha256"]
    elif with_code:
        row["bsl_mtime"] = 0  # Достаточно хеша даже для пустого модуля.
    path.write_text(json.dumps(payload), encoding="utf-8")
    key = "Catalog/A/CatalogForm/F"
    assert _index_snapshot(path, root)[key].elem_only == (not with_code)
    root.rename(moved)
    module = moved / row["bsl_path"]
    if with_code:
        module.unlink()
    else:
        module.write_bytes(b"")
    assert _index_snapshot(path, moved)[key].elem_only == (not with_code)
