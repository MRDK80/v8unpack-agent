"""Полнота формы, машинные коды и старые индексы без маркеров."""
import json

import pytest

from v8unpack_agent.scan_forms import (
    SCAN_WARNING_CODES,
    FormScanIndex,
    _format_scan_warning,
    scan_forms,
    scan_warning_code,
)

LEGACY = "elem-only: no .obj.bsl found"


@pytest.fixture
def entry(tmp_path):
    folder = tmp_path / "Catalog" / "A" / "Form" / "F"
    folder.mkdir(parents=True)
    (folder / "Form.elem.json").write_bytes(b'{"elements":[{"name":"Field"}]}')
    return scan_forms(tmp_path).forms[0]


def test_scanner_keeps_information(entry):
    assert len(entry.warnings) == 1
    assert scan_warning_code(entry.warnings[0]) == "FORM_MODULE_MISSING"
    assert entry.warnings[0].startswith(LEGACY)


@pytest.mark.parametrize("code", sorted(SCAN_WARNING_CODES))
def test_codes_only_informational_for_expected_missing_module(entry, code):
    from v8unpack_agent.scan_forms import _first_incomplete_warning

    warning = _format_scan_warning(code, "diagnostic")
    entry.warnings = [warning]
    assert _first_incomplete_warning(entry) == (None if code == "FORM_MODULE_MISSING" else warning)
    entry.bsl_mtime = 1.0
    assert _first_incomplete_warning(entry) == warning


@pytest.mark.parametrize("warning", [
    "missing Form.json", "unknown [code=FUTURE]", "broken [code=X",
    LEGACY + " (changed)", "failure [code=FORM_SCAN_ERROR]",
])
def test_first_substantial_warning_kept_in_order(entry, warning):
    from v8unpack_agent.scan_forms import _first_incomplete_warning

    entry.warnings.extend(["", LEGACY, warning, "later"])
    before = list(entry.warnings)
    assert _first_incomplete_warning(entry) == warning
    assert entry.warnings == before


def test_legacy_index_keeps_original_warning(entry, tmp_path):
    from v8unpack_agent.scan_forms import _first_incomplete_warning

    raw = scan_forms(tmp_path).to_dict()
    del raw["schema_version"]
    row = raw["forms"][0]
    row["warnings"] = [LEGACY]
    del row["bsl_sha256"]
    path = tmp_path / "index.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    restored = FormScanIndex.load(path, root=tmp_path).forms[0]
    assert scan_warning_code(LEGACY) is None
    assert _first_incomplete_warning(restored) is None
    assert restored.warnings == [LEGACY]
    restored.elem_json_path = None
    assert _first_incomplete_warning(restored) == LEGACY
