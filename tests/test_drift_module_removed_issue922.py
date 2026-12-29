"""Исчезновение модуля с сохранением разметки и удаление всего каталога."""
import shutil

import pytest

from v8unpack_agent.drift_checker import DriftReport, check_drift
from v8unpack_agent.scan_forms import scan_forms


@pytest.mark.parametrize("whole_form", [False, True])
def test_removed_module_and_untouched_neighbours(tmp_path, whole_form):
    root, path = tmp_path / "source", tmp_path / "scan.json"
    forms = root / "Catalog" / "A" / "CatalogForm"
    for name in ("Code", "Layout", "Keep"):
        folder = forms / name
        folder.mkdir(parents=True)
        (folder / "CatalogForm.elem.json").write_bytes(b'{"elements":[{"name":"Field","type":"InputField"}]}')
        if name != "Layout":
            (folder / "CatalogForm.obj.bsl").write_bytes(b"// code")
    assert scan_forms(root, save_to=path).total == 3
    assert not check_drift(root, path).has_drift
    if whole_form:
        shutil.rmtree(forms / "Code")
    else:
        (forms / "Code" / "CatalogForm.obj.bsl").unlink()

    output = tmp_path / "report.json"
    result = check_drift(root, path, save_to=output)
    key = "Catalog/A/CatalogForm/Code"
    assert result.has_drift
    assert result.removed == result.stale_extractions == [key]
    assert not result.added and not result.modified
    assert DriftReport.load_from(output) == result
