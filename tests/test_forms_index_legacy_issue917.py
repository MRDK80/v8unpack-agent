"""Имена форм в плоском индексе могут совпадать с ключами схемы 2."""
import json

import pytest

from v8unpack_agent import FormsIndex


def _row(name):
    return {
        "bin_path": f"{name}/Form.bin",
        "unpacked_root": f"output/{name}",
        "bin_mtime": 10.25,
        "unpacked_mtime": 12.5,
    }


@pytest.mark.parametrize("names", [("forms",), ("forms", "Other"), ("schema_version", "forms")])
def test_legacy_form_names_survive_migration(tmp_path, names):
    path = tmp_path / "forms_index.json"
    flat = {key: _row(key) for key in names}
    path.write_text(json.dumps(flat), encoding="utf-8")

    migrated = FormsIndex.load(path)
    assert set(migrated.entries()) == set(names)
    for name in names:
        entry = migrated.get(name)
        assert entry.form_id == entry.form_name == name
        assert entry.bin_path == flat[name]["bin_path"]
        assert entry.unpacked_root == flat[name]["unpacked_root"]
        assert entry.bin_mtime == flat[name]["bin_mtime"]
        assert entry.unpacked_mtime == flat[name]["unpacked_mtime"]

    migrated.save(path)
    assert json.loads(path.read_text(encoding="utf-8"))["schema_version"] == 2
    assert FormsIndex.load(path).entries() == migrated.entries()


def test_legacy_numeric_times_are_read_as_before(tmp_path):
    path = tmp_path / "forms_index.json"
    flat = {"forms": {**_row("forms"), "bin_mtime": "10.25"}}
    path.write_text(json.dumps(flat), encoding="utf-8")
    assert FormsIndex.load(path).get("forms").bin_mtime == 10.25


@pytest.mark.parametrize("legacy", [True, False])
@pytest.mark.parametrize("bad_row", [
    None,
    {},
    {"Other": _row("Other")},
    {**_row("F"), "bin_path": None},
    {**_row("F"), "bin_mtime": "oops"},
    {**_row("F"), "bin_mtime": "NaN"},
    {**_row("F"), "bin_mtime": None},
    {**_row("F"), "form_id": 12},
    {**_row("F"), "unpacked_mtime": True},
    {**_row("F"), "warnings": "text"},
    {**_row("F"), "extraction_ok": "false"},
])
def test_malformed_row_gives_a_format_error(tmp_path, legacy, bad_row):
    path = tmp_path / "forms_index.json"
    rows = {"Item": _row("Item"), "forms": bad_row}
    data = rows if legacy else {"schema_version": 2, "forms": rows}
    original = json.dumps(data).encode()
    path.write_bytes(original)

    with pytest.raises(ValueError, match="FormsIndex entry"):
        FormsIndex.load(path)
    assert path.read_bytes() == original
