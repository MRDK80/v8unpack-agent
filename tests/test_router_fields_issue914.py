"""Полная запись соседней формы без модуля при обновлении одноимённой формы."""
from dataclasses import replace

from v8unpack_agent.drift_checker import check_drift
from v8unpack_agent.form_router import FormRouter
from v8unpack_agent.scan_forms import FormScanIndex, scan_forms


def test_partial_reindex_preserves_fields_and_container_keys(tmp_path):
    root = tmp_path / "export"
    path = tmp_path / "index.json"
    for container in ("DocumentForm", "Form"):
        form = root / "Document" / "Order" / container / "List"
        form.mkdir(parents=True)
        (form / f"{container}.elem.json").write_text(
            '{"elements": [{"name": "Field", "type": "InputField"}]}', encoding="utf-8"
        )
        if container == "DocumentForm":
            (form / "DocumentForm.obj.bsl").write_text("// code", encoding="utf-8")
            (form / "DocumentForm.json").write_text("{}", encoding="utf-8")
    index = scan_forms(root, include_elem_only=True)
    by_container = {entry.container_name: entry for entry in index.forms}
    unchanged = by_container["Form"]
    assert unchanged.elem_json_path and not unchanged.bsl_path.exists()
    assert unchanged.warnings and unchanged.elem_sha256
    changed = by_container["DocumentForm"]
    assert changed.bsl_sha256
    index.save(path)
    assert not check_drift(root, path).has_drift

    updated = replace(changed, warnings=["updated"], bsl_mtime=20.0)
    router = FormRouter(path, scan_root=root)
    router.reindex([updated])

    reopened = FormScanIndex.load(path, root=root)
    expected = [updated if entry == changed else entry for entry in index.forms]
    assert reopened.forms == expected
    assert router.route("List").matched == expected
    assert FormRouter(path, scan_root=root).route("List").matched == expected
    assert not check_drift(root, path).has_drift
