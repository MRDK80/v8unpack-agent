"""Form-card budget across primary and elem-only passes (#955)."""
from pathlib import Path

import pytest

from v8unpack_agent.elem_parser import parse_elem_json
from v8unpack_agent.form_context import build_form_context
from v8unpack_agent.scan_forms import (
    FormScanIndex,
    scan_forms,
    scan_warning_code,
)


def _form(root, container, name, *, module=True):
    folder = root / container / name
    folder.mkdir(parents=True)
    (folder / f"{container}.json").write_bytes(b"{}")
    (folder / f"{container}.elem.json").write_bytes(
        b'{"tree":[{"name":"Field","type":"InputField"}]}'
    )
    if module:
        (folder / f"{container}.obj.bsl").write_bytes(b"// example\n")
    return folder


def _codes(index):
    return [scan_warning_code(w) for w in index.scan_warnings]


@pytest.mark.parametrize("layout", ["config", "common", "external", "elem", "mixed"])
@pytest.mark.parametrize("limit", [None, 0, 1, 2, 3])
def test_budget_before_reading_next_form(tmp_path, layout, limit, monkeypatch):
    parent, container = {
        "config": (tmp_path / "Catalog" / "Example", "CatalogForm"),
        "external": (tmp_path / "External" / "Example", "Form"),
    }.get(layout, (tmp_path, "CommonForm"))
    mode = "external" if layout == "external" else "config"
    folders = [
        _form(parent, container, "A", module=layout != "elem"),
        _form(parent, container, "B", module=layout not in {"elem", "mixed"}),
    ]
    baseline = scan_forms(tmp_path, None, mode, True)
    assert baseline.total == 2
    opened = set()
    original = Path.open

    def track(path, *args, **kwargs):
        opened.add(path.parent.resolve())
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", track)
    saved = tmp_path / "saved.json"
    index = scan_forms(tmp_path, saved, mode, True, max_forms=limit)
    count = 2 if limit is None else min(2, limit)
    assert index.total == len(index.forms) == count
    assert index.forms == baseline.forms[:count]
    expected = ["FORM_BUDGET_EXCEEDED"] if count < 2 else []
    assert [c for c in _codes(index) if c == "FORM_BUDGET_EXCEEDED"] == expected
    restored = FormScanIndex.load(saved, root=tmp_path)
    assert restored.total == len(restored.forms) == count
    assert _codes(restored) == _codes(index)
    for entry in index.forms:
        assert parse_elem_json(entry.form_path, write_index=False).elem_index_ok
        assert build_form_context(entry, tmp_path).form_name == entry.form_name
    assert all(f.resolve() in opened for f in folders[:count])
    assert all(f.resolve() not in opened for f in folders[count:])


def test_empty_or_excluded_candidates_do_not_exhaust_budget(tmp_path):
    assert _codes(scan_forms(tmp_path, max_forms=0)) == []
    _form(tmp_path, "CommonForm", "A", module=False)
    excluded = scan_forms(tmp_path, include_elem_only=False, max_forms=0)
    assert excluded.total == 0
    assert _codes(excluded) == ["FORM_MODULE_MISSING"]


@pytest.mark.parametrize("value", [True, False, "1", 1.0, -1])
def test_invalid_budget(tmp_path, value):
    with pytest.raises(ValueError if value == -1 else TypeError, match="max_forms"):
        scan_forms(tmp_path, max_forms=value)


def test_failed_card_preserves_warning_and_does_not_consume_slot(tmp_path, monkeypatch):
    from importlib import import_module

    scanner = import_module("v8unpack_agent.scan_forms")
    original = scanner._compute_sha256

    def fail_first(path):
        if path.parent.name == "A":
            raise OSError("synthetic read failure")
        return original(path)

    monkeypatch.setattr(scanner, "_compute_sha256", fail_first)
    for name in ("A", "B", "C"):
        _form(tmp_path, "CommonForm", name)
    index = scan_forms(tmp_path, include_elem_only=False, max_forms=1)
    assert index.total == 1
    assert [entry.form_name for entry in index.forms] == ["B"]
    assert _codes(index) == ["FORM_SCAN_ERROR", "FORM_BUDGET_EXCEEDED"]
