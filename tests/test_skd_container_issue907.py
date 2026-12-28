"""Границы секций СКД, включая многосекционные макеты #907."""
from codecs import BOM_UTF8
from struct import pack

import pytest

from v8unpack_agent.skd_extractor import extract_all_skd_queries, extract_skd_queries


def _section(name):
    return BOM_UTF8 + (
        f"<SchemaFile><dataSet><name>{name}</name>"
        f"<query>SELECT '{name}'</query></dataSet></SchemaFile>"
    ).encode()


def _container(n):
    parts = [_section("Схема")] + [_section(f"Settings{i}") for i in range(n)]
    return pack(f"<II{n + 1}Q", 0, n, *map(len, parts)) + b"".join(parts) + _section("Tail")


@pytest.mark.parametrize("count", [1, 2, 3, 4])
def test_read_only_first_section(tmp_path, count):
    (tmp_path / "Template.bin").write_bytes(_container(count))
    result = extract_skd_queries(tmp_path, write_json=False)
    assert result.datasets == [{"name": "Схема", "query": "SELECT 'Схема'"}]
    assert not result.warnings


@pytest.mark.parametrize("bad", [
    _container(1)[:32],
    _container(1)[:8] + pack("<Q", 0) + _container(1)[16:],
    _container(1)[:8] + pack("<Q", len(_section("Схема")) + 1) + _container(1)[16:],
    _container(2)[:-len(_section("Tail"))],
])
def test_invalid_boundaries_do_not_hide_next_template(tmp_path, bad):
    for name, data in [("A", bad), ("B", _container(2))]:
        folder = tmp_path / "Template" / name
        folder.mkdir(parents=True)
        (folder / "Template.bin").write_bytes(data)
    failed, good = extract_all_skd_queries(tmp_path, write_json=False).results
    assert failed.status == "error" and failed.warnings and not failed.datasets
    assert good.status == "query_extracted"


def test_short_legacy_header_without_table(tmp_path):
    (tmp_path / "Template.bin").write_bytes(pack("<II", 0, 1) + _section("A"))
    assert extract_skd_queries(tmp_path).datasets == [{"name": "A", "query": "SELECT 'A'"}]
