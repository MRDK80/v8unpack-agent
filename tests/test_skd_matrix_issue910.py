"""Сквозная сверка по макету с учётом порядка и кратности (#910)."""
from codecs import BOM_UTF8
from struct import pack

from v8unpack_agent.skd_extractor import extract_all_skd_queries


def test_read_only_matrix(tmp_path):
    schema = BOM_UTF8 + b"""<DataCompositionSchema
        xmlns="http://v8.1c.ru/8.1/data-composition-system/schema"
        xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
        <dataSet xsi:type="DataSetUnion"><name>Union</name>
          <item xsi:type="DataSetQuery"><name>A</name><query>SELECT 1</query></item>
          <item xsi:type="DataSetQuery"><name>B</name><query>SELECT 1</query></item>
        </dataSet>
        <nestedSchema><schema>
          <dataSet><name>A</name><query>  SELECT 'a  b' &amp; '&amp;lt;'&#10;</query></dataSet>
        </schema></nestedSchema>
        <settings><dataSet><name>C</name><query>SELECT 2</query></dataSet></settings>
    </DataCompositionSchema>"""
    # Настройки и хвост специально содержат такие же элементы, как схема.
    framed = pack("<IIQQ", 0, 1, len(schema), len(schema)) + schema * 3
    rows = [("A", "SELECT 1"), ("B", "SELECT 1"), ("A", "  SELECT 'a  b' & '&lt;'\n")]
    cases = [
        (framed, "query_extracted", rows),
        (framed[:30], "error", []),
        (BOM_UTF8 + b"<SchemaFile><dataSet/></SchemaFile>", "schema_without_query", []),
        (BOM_UTF8 + b"<SchemaFile/>", "schema_without_datasets", []),
        (BOM_UTF8 + b"<Other><query>SELECT 1</query></Other>", "not_schema", []),
        (schema, "query_extracted", rows),
    ]
    paths = []
    for index, (raw, _, _) in enumerate(cases):
        path = tmp_path / "Template" / str(index) / "Template.bin"
        path.parent.mkdir(parents=True)
        path.write_bytes(raw)
        paths.append(path)

    batch = extract_all_skd_queries(tmp_path, write_json=False)

    assert batch.skd_extracted and len(batch.results) == len(cases)
    for result, path, (raw, status, expected) in zip(batch.results, paths, cases):
        assert result.template_path == str(path)
        assert result.status == status
        assert result.skd_extracted == bool(expected)
        assert [(row["name"], row["query"]) for row in result.datasets] == expected
        assert path.read_bytes() == raw
    assert not list(tmp_path.rglob("skd_queries.json"))
