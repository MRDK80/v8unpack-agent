"""Один scan_forms на вызов проверки, одинаковый порядок всех списков."""
import importlib

import pytest

from v8unpack_agent.drift_checker import check_drift


@pytest.mark.parametrize(("mode", "path", "prefix"), [
    ("config", "Catalog/A/CatalogForm", "Catalog/A/CatalogForm/"),
    ("external", "A.epf/Form", "ExternalDataProcessor/A.epf/Form/"),
])
def test_one_scan_and_sorted_keys(tmp_path, monkeypatch, mode, path, prefix):
    module = importlib.import_module("v8unpack_agent.scan_forms")
    scan = module.scan_forms
    root, index = tmp_path / "source", tmp_path / "index.json"
    files = []
    for name in ("Z", "M", "B", "A"):
        folder = root / path / name
        folder.mkdir(parents=True)
        layout = folder / (folder.parent.name + ".elem.json")
        bsl = folder / (folder.parent.name + ".obj.bsl")
        layout.write_bytes(b'{"elements":[{"name":"Field"}]}')
        if name in ("M", "Z"):
            bsl.write_bytes(b"// original")
        files.append((layout, bsl))
    scan(root, save_to=index, mode=mode)
    for layout, bsl in files:
        layout.write_bytes(b'{"elements":[{"name":"New"}]}')
        bsl.write_bytes(b"// current")

    calls = []

    def spy(*args, **kwargs):
        calls.append((kwargs["mode"], kwargs["include_elem_only"]))
        return scan(*args, **kwargs)

    monkeypatch.setattr(module, "scan_forms", spy)
    report = check_drift(root, index, mode=mode)
    assert calls == [(mode, True)]
    assert report.added == [prefix + k for k in "AB"]
    assert report.modified == [prefix + k for k in "MZ"]
    assert report.structure_modified == [prefix + k for k in "ABMZ"]
    assert not (report.removed or report.stale_extractions or report.structure_unavailable)
    calls.clear()
    check_drift(root, tmp_path / "absent", mode=mode)
    assert calls == [(mode, False)]
