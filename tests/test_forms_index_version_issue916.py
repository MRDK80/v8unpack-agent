"""Явная версия карты актуальности проверяется до чтения отдельных форм."""
import json

import pytest

from v8unpack_agent import FormsIndex


@pytest.mark.parametrize("version", [3, 1, None, "2", 2.0, False, [], {}])
def test_load_rejects_unsupported_or_malformed_version(tmp_path, version):
    path = tmp_path / "forms_index.json"
    original = json.dumps({"schema_version": version, "forms": {}}).encode()
    path.write_bytes(original)

    with pytest.raises(ValueError, match="schema_version"):
        FormsIndex.load(path)
    assert path.read_bytes() == original


def test_version_checked_before_reading_any_rows(tmp_path):
    path = tmp_path / "forms_index.json"
    path.write_text('{"schema_version": 3, "forms": {"F": null}}', encoding="utf-8")
    with pytest.raises(ValueError, match="schema_version"):
        FormsIndex.load(path)


@pytest.mark.parametrize("data", [[], {"schema_version": 2}, {"schema_version": 2, "forms": []}])
def test_load_rejects_invalid_registry_structure(tmp_path, data):
    path = tmp_path / "forms_index.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="FormsIndex"):
        FormsIndex.load(path)


def test_current_and_legacy_index_round_trip(tmp_path):
    path = tmp_path / "forms_index.json"
    row = {
        "bin_path": "Item/Ext/Form.bin",
        "unpacked_root": "Item",
        "bin_mtime": 8.5,
        "unpacked_mtime": 7.5,
        "warnings": ["Проверить"],
        "extraction_ok": False,
    }
    path.write_text(json.dumps({"Item": row}), encoding="utf-8")
    migrated = FormsIndex.load(path)
    assert migrated.get("Item").form_id == "Item"
    assert migrated.get("Item").form_name == "Item"
    assert migrated.save(path) == path
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "schema_version": 2,
        "forms": {"Item": {**row, "form_id": "Item", "form_name": "Item"}},
    }
    assert FormsIndex.load(path).entries() == migrated.entries()
