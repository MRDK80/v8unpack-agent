"""FormRouter и штатный загрузчик индекса должны видеть одни и те же записи."""
import json
from pathlib import Path

import pytest

from v8unpack_agent.form_router import FormRouter
from v8unpack_agent.scan_forms import FormEntry, FormScanIndex


@pytest.mark.parametrize("legacy", [False, True])
@pytest.mark.parametrize("with_root", [False, True])
def test_load_matches_scan_index(tmp_path, legacy, with_root):
    root = tmp_path / "moved" if with_root else None
    path = tmp_path / "index.json"
    entry = FormEntry(
        "Catalog", "A", "CatalogForm", "List", Path("A"), Path("A/module.bsl"),
        Path("A/form.json"), ["note"], 12.5, Path("A/Form.elem"), "b", "e",
        Path("A/form.elem.json"),
    )
    data = FormScanIndex([entry], 1, "date", ["warning"], {"id": "type"}).to_dict()
    if legacy:
        data.pop("schema_version")
        row = data["forms"][0]
        for field in ("form_path", "bsl_path", "json_path", "form_elem_path"):
            row[field] = (tmp_path / "original" / row[field]).as_posix()
        row.pop("elem_sha256")
        row.pop("elem_json_path")
        data.pop("reference_types")
    path.write_text(json.dumps(data), encoding="utf-8")
    expected = FormScanIndex.load(path, root=root)
    router = FormRouter(path, scan_root=root)
    assert router.route("List").matched == expected.forms
    assert router._index == expected


def test_missing_index_stays_absent_until_write(tmp_path):
    path = tmp_path / "unknown.json"
    router = FormRouter(path, scan_root=tmp_path)
    assert router._index == FormScanIndex.load(path, root=tmp_path)
    assert not router.route("List").matched
    assert not path.exists()


def test_unknown_version_is_rejected_by_both_loaders(tmp_path):
    path = tmp_path / "future.json"
    path.write_text('{"schema_version": 99, "forms": []}', encoding="utf-8")
    for loader in (FormScanIndex.load, FormRouter):
        with pytest.raises(ValueError, match="unsupported FormScanIndex schema version"):
            loader(path)
