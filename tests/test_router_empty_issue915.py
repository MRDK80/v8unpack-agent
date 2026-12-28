"""Пустое обновление существующего индекса не переиздаёт его (#915)."""
import json
from pathlib import Path

import pytest

from v8unpack_agent.form_router import FormRouter
from v8unpack_agent.scan_forms import FormEntry, FormScanIndex


def _entry(name):
    return FormEntry("Catalog", "A", "Form", name, Path(name), Path("a.bsl"), Path("a.json"))


@pytest.mark.parametrize("legacy", [True, False])
@pytest.mark.parametrize("empty", [True, False])
def test_empty_reindex_does_not_save_existing_index(tmp_path, monkeypatch, legacy, empty):
    path = tmp_path / "index.json"
    forms = [] if empty else [_entry("Z"), _entry("A")]
    payload = FormScanIndex(forms, len(forms), "date", ["note"], {"id": "type"}).to_dict()
    if legacy:
        del payload["schema_version"]
    original = json.dumps(payload, separators=(",", ":")).encode()
    path.write_bytes(original)
    router = FormRouter(path, scan_root=tmp_path)
    before = router.route("A")

    def unexpected_save(*args):
        pytest.fail("unexpected save")

    monkeypatch.setattr(FormScanIndex, "save", unexpected_save)
    for _ in range(2):
        assert router.reindex([]) is None
        assert path.read_bytes() == original
        assert router.route("A") == before


def test_empty_reindex_initializes_missing_index_and_allows_later_add(tmp_path):
    path = tmp_path / "nested" / "index.json"
    router = FormRouter(path)
    router.reindex([])
    assert path.is_file()
    assert FormScanIndex.load(path) == FormScanIndex()
    entry = _entry("New")
    router.reindex([entry])
    assert FormRouter(path).route("New").matched == [entry]
