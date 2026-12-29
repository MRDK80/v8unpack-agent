"""Метаданные индекса при замене и добавлении форм (#913)."""
from dataclasses import replace
from pathlib import Path

import pytest

from v8unpack_agent.form_router import FormRouter
from v8unpack_agent.scan_forms import FormEntry, FormScanIndex


@pytest.mark.parametrize("with_types", [False, True])
@pytest.mark.parametrize("action", ["update", "add", "both"])
def test_incremental_update_preserves_index_metadata(tmp_path, with_types, action):
    path = tmp_path / "scan.json"
    first = FormEntry("Catalog", "A", "Form", "List", Path("A"), Path("a.bsl"), Path("a.json"))
    uuid = "00000000-0000-0000-0000-000000000123"
    types = {uuid: "CatalogRef.A", "other": "DocumentRef.B"} if with_types else {}
    index = FormScanIndex([first], 1, "date", ["ignored"], types)
    index.save(path)
    router = FormRouter(path)
    assert router._index.resolve_reference_type(uuid) == types.get(uuid)

    changed = replace(first, bsl_mtime=20)
    added = replace(first, form_name="New")
    router.reindex({"update": [changed], "add": [added], "both": [changed, added]}[action])

    for result in (router._index, FormScanIndex.load(path)):
        assert result.resolve_reference_type(uuid) == types.get(uuid)
        assert result.reference_types == types
        assert result.scanned_at == "date"
        assert result.scan_warnings == ["ignored"]
        assert result.forms == ([first if action == "add" else changed]
                                + ([] if action == "update" else [added]))
        assert result.total == len(result.forms)
