"""Полный цикл для двух разных реестров форм (#911, #919)."""
import json
from dataclasses import replace

from v8unpack_agent import FormsIndex
from v8unpack_agent.drift_checker import check_drift
from v8unpack_agent.form_router import FormRouter
from v8unpack_agent.scan_forms import FormScanIndex, scan_forms


def test_scan_move_update_reload_and_check_drift(tmp_path):
    source = tmp_path / "source"
    root = tmp_path / "moved"
    path = tmp_path / "index.json"
    obj = source / "Catalog" / "Products"
    uuid = "00000000-0000-4000-8000-000000000123"
    obj.mkdir(parents=True)
    metadata = {"header": [["metadata", ["object", uuid]]]}
    (obj / "Catalog.json").write_text(json.dumps(metadata), encoding="utf-8")
    for name in ("Code", "Layout"):
        folder = obj / "CatalogForm" / name
        folder.mkdir(parents=True)
        (folder / "CatalogForm.elem.json").write_text(
            '{"elements": [{"name": "Field", "type": "InputField"}]}', encoding="utf-8"
        )
        if name == "Code":
            (folder / "CatalogForm.obj.bsl").write_text("// before", encoding="utf-8")
            (folder / "CatalogForm.json").write_text("{}", encoding="utf-8")

    original = scan_forms(source, save_to=path)
    assert original.total == 2 and original.resolve_reference_type(uuid)
    assert all(f.elem_json_path and f.elem_sha256 for f in original.forms)
    payload = path.read_bytes()
    source.rename(root)
    expected = FormScanIndex.load(path, root=root)
    assert expected.to_dict() == original.to_dict()
    assert all(f.form_path.is_dir() for f in expected.forms)
    assert not check_drift(root, path).has_drift

    router = FormRouter(path, scan_root=root)
    router.reindex([])
    assert path.read_bytes() == payload
    assert router.route("Products").matched == expected.forms
    assert not check_drift(root, path).has_drift

    code = next(f for f in expected.forms if f.form_name == "Code")
    code.bsl_path.write_text("// after", encoding="utf-8")
    assert check_drift(root, path).modified == ["Catalog/Products/CatalogForm/Code"]
    updated = next(f for f in scan_forms(root).forms if f.form_name == "Code")
    assert updated.bsl_sha256 != code.bsl_sha256
    router.reindex([updated])

    after = replace(expected, forms=[updated if f == code else f for f in expected.forms])
    assert FormScanIndex.load(path, root=root) == after
    assert json.loads(path.read_bytes()) == after.to_dict()
    assert FormRouter(path, scan_root=root).route("Products").matched == after.forms
    assert not check_drift(root, path).has_drift


def test_migration_preserves_staleness_and_extraction_result(tmp_path):
    path = tmp_path / "forms_index.json"
    row = {
        "bin_path": "one/Form.bin", "unpacked_root": "one",
        "bin_mtime": 20, "unpacked_mtime": 10,
        "extraction_ok": False, "warnings": ["incomplete"],
    }
    other = {**row, "bin_path": "two/Form.bin", "unpacked_root": "two",
             "unpacked_mtime": 30, "extraction_ok": True, "warnings": []}
    path.write_text(json.dumps({"forms": row, "Other": other}), encoding="utf-8")
    migrated = FormsIndex.load(path)
    assert migrated.stale_forms() == ("forms",)
    migrated.save(path)
    reopened = FormsIndex.load(path)
    assert reopened.entries() == migrated.entries()
    assert reopened.stale_forms() == ("forms",)
    assert reopened.get("forms").warnings == ["incomplete"]
    assert not reopened.get("forms").extraction_ok
