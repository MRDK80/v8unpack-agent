"""Behavior of SKD query editing on synthetic binary layouts."""
from codecs import BOM_UTF8
from struct import pack, unpack_from

import pytest

from v8unpack_agent.ordinary_form_cli import main
from v8unpack_agent.skd_edit import replace_skd_query

_NAMESPACE = "http://v8.1c.ru/8.1/data-composition-system/schema"
_SETTINGS = BOM_UTF8 + b"<Settings/>"
_TAIL = BOM_UTF8 + b"<SchemaFile/>"


def _template(*datasets):
    nodes = "".join(
        f"<dataSet><name>{name}</name><query>{query}</query></dataSet>"
        for name, query in datasets
    )
    xml = BOM_UTF8 + (
        f'<SchemaFile><dataCompositionSchema xmlns="{_NAMESPACE}">'
        f"{nodes}</dataCompositionSchema></SchemaFile>"
    ).encode()
    return pack("<IIQQ", 0, 1, len(xml), len(_SETTINGS)) + xml + _SETTINGS + _TAIL


def test_replace_skd_query_cli_updates_length_and_only_selected_xml(tmp_path):
    source = tmp_path / "Template.bin"
    both = _template(("First", "SELECT 10"), ("Second", "SELECT 10"))
    source.write_bytes(both)
    query_file = tmp_path / "query.txt"
    query_file.write_text("SELECT 'А & Б < В > Г'", encoding="utf-8")
    output = tmp_path / "edited.bin"
    args = [
        "replace-skd-query", str(source), str(output), "--dataset", "Second", "--query-file", str(query_file),
    ]
    assert main(args) == 0
    output_bytes = output.read_bytes()
    size = unpack_from("<IIQQ", output_bytes)[2]
    assert output_bytes[24 + size:] == _SETTINGS + _TAIL
    assert output_bytes == _template(("First", "SELECT 10"), ("Second", "SELECT 'А &amp; Б &lt; В &gt; Г'"))
    assert source.read_bytes() == both
    assert main(args) == 5
    assert output.read_bytes() == output_bytes


@pytest.mark.parametrize("names", [("Other",), ("Target", "Target")])
def test_missing_or_ambiguous_dataset_leaves_no_output(tmp_path, names):
    source = tmp_path / "Template.bin"
    source.write_bytes(_template(*((name, "SELECT 10") for name in names)))
    output = tmp_path / "edited.bin"
    with pytest.raises(ValueError, match="one query"):
        replace_skd_query(source, output, dataset="Target", query="SELECT 20")
    assert not output.exists()


def test_unknown_binary_layout_leaves_no_output(tmp_path):
    source = tmp_path / "Template.bin"
    source.write_bytes(_template(("Target", "SELECT 10"))[:-len(_TAIL)])
    output = tmp_path / "edited.bin"
    with pytest.raises(ValueError, match="unsupported SKD template layout"):
        replace_skd_query(source, output, dataset="Target", query="SELECT 20")
    assert not output.exists()


@pytest.mark.parametrize("via_cli", [False, True], ids=["api", "cli"])
def test_replace_skd_query_round_trip(tmp_path, via_cli):
    from v8unpack_agent.skd_extractor import extract_skd_queries

    source = tmp_path / "source.bin"
    original = _template(("Первый", "SELECT 10"), ("Второй", "SELECT 20"))
    source.write_bytes(original)
    output = tmp_path / "Template.bin"
    query = 'ВЫБРАТЬ "А  & Б" КАК Текст\nГДЕ 1 < 2 И 3 > 2'
    if via_cli:
        query_file = tmp_path / "query.txt"
        query_file.write_bytes(query.encode("utf-8-sig"))
        assert main([
            "replace-skd-query", str(source), str(output),
            "--dataset", "Второй", "--query-file", str(query_file),
        ]) == 0
    else:
        replace_skd_query(source, output, dataset="Второй", query=query)

    assert source.read_bytes() == original
    assert output.read_bytes() == _template(
        ("Первый", "SELECT 10"),
        ("Второй", 'ВЫБРАТЬ "А  &amp; Б" КАК Текст\nГДЕ 1 &lt; 2 И 3 &gt; 2'),
    )
    result = extract_skd_queries(tmp_path, write_json=False)
    assert result.skd_extracted
    assert result.datasets == [
        {"name": "Первый", "query": "SELECT 10"},
        {"name": "Второй", "query": query},
    ]


def test_replace_skd_query_cli_ambiguous_dataset_leaves_no_output(tmp_path):
    source = tmp_path / "source.bin"
    original = _template(("Target", "SELECT 1"), ("Target", "SELECT 2"))
    source.write_bytes(original)
    output = tmp_path / "Template.bin"
    query_file = tmp_path / "query.txt"
    query_file.write_bytes(b"SELECT 3")
    assert main([
        "replace-skd-query", str(source), str(output),
        "--dataset", "Target", "--query-file", str(query_file),
    ]) == 2
    assert source.read_bytes() == original
    assert not output.exists()
