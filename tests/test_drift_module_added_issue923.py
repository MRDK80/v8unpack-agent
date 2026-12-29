"""Первое появление кода у формы, для которой был сохранён путь-заглушка."""
import pytest

from v8unpack_agent.drift_checker import check_drift
from v8unpack_agent.scan_forms import scan_forms


@pytest.mark.parametrize("content", [b"", b"// code"])
def test_first_module_is_added_once(tmp_path, content):
    path = tmp_path / "index.json"
    root = tmp_path / "root"
    folder = root / "Catalog" / "A" / "CatalogForm" / "F"
    folder.mkdir(parents=True)
    (folder / "CatalogForm.elem.json").write_bytes(b'{"elements":[{"type":"InputField","name":"Field"}]}')
    initial = scan_forms(root, save_to=path).forms[0]
    assert initial.elem_sha256 and not initial.bsl_path.exists()
    initial.bsl_path.write_bytes(content)

    result = check_drift(root, path)
    assert result.has_drift
    assert result.added == ["Catalog/A/CatalogForm/F"]
    assert not (result.modified or result.removed or result.stale_extractions or result.structure_modified)

    scan_forms(root, save_to=path)
    assert not check_drift(root, path).has_drift
    initial.bsl_path.write_bytes(content + b"// update")
    report = check_drift(root, path)
    assert report.modified == result.added and not report.added
