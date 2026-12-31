"""One set of saved scans for full entries and drift-only baselines (#965)."""
import json

import pytest

from v8unpack_agent.drift_checker import check_drift
from v8unpack_agent.forms_index import FormsIndex
from v8unpack_agent.scan_forms import FormScanIndex, scan_forms


@pytest.fixture
def tree(tmp_path):
    root, index = tmp_path / "source", tmp_path / "scan.json"
    folder = root / "Catalog" / "Example" / "CatalogForm" / "Main"
    folder.mkdir(parents=True)
    (folder / "CatalogForm.obj.bsl").write_bytes(b"// synthetic source")
    (folder / "CatalogForm.json").write_bytes(b"{}")
    return root, index


@pytest.mark.parametrize("kind", ["current", "moved", "legacy", "schema1", "minimal", "mtime_only"])
def test_snapshot_readers(tree, kind):
    root, index = tree
    payload = scan_forms(root).to_dict()
    row, = payload["forms"]
    if kind == "moved":
        root = root.rename(root.with_name("moved"))
    elif kind in ("legacy", "schema1", "minimal", "mtime_only"):
        payload.pop("schema_version")
        for field in ("form_path", "bsl_path", "json_path"):
            row[field] = (root / row[field]).as_posix()
        row.pop("bsl_sha256")
        if kind == "schema1":
            payload["schema_version"] = 1
        if kind in ("minimal", "mtime_only"):
            fields = ["object_type", "object_name", "container_name", "form_name"]
            fields.append("bsl_path" if kind == "minimal" else "bsl_mtime")
            payload = {"forms": [{key: row[key] for key in fields}]}
    original = json.dumps(payload).encode("utf-8")
    index.write_bytes(original)

    if kind in ("minimal", "mtime_only"):
        # A drift baseline need not provide enough paths to build a FormEntry.
        with pytest.raises(ValueError, match="form_path"):
            FormScanIndex.load(index, root=root)
    else:
        entry, = FormScanIndex.load(index, root=root).forms
        assert entry.bsl_path == (root / row["bsl_path"]).resolve()
        assert entry.bsl_path.is_file()
    assert not check_drift(root, index).has_drift

    # Legacy null / missing layout has no prior evidence of file absence.
    folder = root / "Catalog" / "Example" / "CatalogForm" / "Main"
    (folder / "CatalogForm.elem.json").write_bytes(
        b'{"tree":[{"name":"Field","type":"InputField"}]}'
    )
    expected = ["Catalog/Example/CatalogForm/Main"] if kind in ("current", "moved") else []
    assert check_drift(root, index).structure_modified == expected
    assert index.read_bytes() == original


def test_missing_file_is_first_run(tree):
    root, index = tree
    assert FormScanIndex.load(index, root=root) == FormScanIndex(scan_root=root.resolve())
    assert check_drift(root, index).added == ["Catalog/Example/CatalogForm/Main"]
    assert not index.exists()


@pytest.mark.parametrize("data", [
    [], {}, {"schema_version": True, "forms": []}, {"schema_version": 2.0, "forms": []},
])
def test_bad_structure_cannot_become_empty_scan(tree, data):
    root, index = tree
    index.write_bytes(json.dumps(data).encode("utf-8"))
    with pytest.raises(ValueError):
        FormScanIndex.load(index)
    with pytest.raises(ValueError):
        check_drift(root, index)


def test_empty_forms_registry_is_not_a_scan(tree):
    root, index = tree
    FormsIndex().save(index)
    with pytest.raises(ValueError, match="forms"):
        FormScanIndex.load(index)
    with pytest.raises(ValueError, match="forms"):
        check_drift(root, index)


@pytest.mark.parametrize(("field", "value"), [
    ("object_name", None), ("bsl_path", []), ("elem_json_path", 0),
    ("elem_sha256", {}), ("bsl_sha256", []), ("bsl_mtime", True),
    ("bsl_mtime", float("inf")), pytest.param("bsl_mtime", 10**400, id="overflow"),
])
def test_invalid_common_field_rejected_before_comparison(tree, field, value):
    root, index = tree
    data = scan_forms(root).to_dict()
    data["forms"][0][field] = value
    index.write_bytes(json.dumps(data).encode("utf-8"))
    with pytest.raises(ValueError):
        FormScanIndex.load(index, root=root)
    with pytest.raises(ValueError):
        check_drift(root, index)
