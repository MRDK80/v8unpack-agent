"""Структура XML и границы схемы при чтении СКД."""
from codecs import BOM_UTF8

import pytest

from v8unpack_agent.skd_extractor import extract_all_skd_queries, extract_skd_queries


@pytest.mark.parametrize("prefix", [b"", bytes(8), bytes(24), bytes(40)])
def test_only_schema_queries_with_namespaces(tmp_path, prefix):
    path = tmp_path / "Template.bin"
    xml = """<?xml version="1.0"?>
    <SchemaFile xmlns:s="http://v8.1c.ru/8.1/data-composition-system/schema">
      <!-- ВЫБРАТЬ 1 КАК Комментарий -->
      <s:dataCompositionSchema>
        <s:description>ВЫБРАТЬ 2 КАК Описание</s:description>
        <s:dataSet Name="A">
          <s:query>ВЫБРАТЬ 3 КАК Поле</s:query>
        </s:dataSet>
      </s:dataCompositionSchema>
    </SchemaFile>"""
    path.write_bytes(prefix + BOM_UTF8 + xml.encode())
    single = extract_skd_queries(tmp_path, write_json=False)
    assert single.status == "query_extracted"
    assert single.datasets == [{"name": "A", "query": "ВЫБРАТЬ 3 КАК Поле"}]
    assert extract_all_skd_queries(tmp_path, write_json=False).results == [single]
    assert list(tmp_path.iterdir()) == [path]


@pytest.mark.parametrize(("xml", "status"), [
    ("<root><q>ВЫБРАТЬ Ссылка ИЗ Таблица</q></root>", "not_schema"),
    ("<SchemaFile><info>ВЫБРАТЬ 1 КАК Поле</info></SchemaFile>", "schema_without_datasets"),
    ("<SchemaFile><dataSet><query>ВЫБРАТЬ 1 КАК Поле</query>", "error"),
    ("<SchemaFile><dataSet><query>ВЫБРАТЬ 1 КАК Поле<x/></query></dataSet></SchemaFile>", "error"),
])
def test_unsuitable_or_incomplete_xml(tmp_path, xml, status):
    (tmp_path / "Template.bin").write_bytes(BOM_UTF8 + xml.encode())
    result = extract_skd_queries(tmp_path)
    assert result.status == status
    assert not result.skd_extracted and not result.datasets
    assert not (tmp_path / "skd_queries.json").exists()
