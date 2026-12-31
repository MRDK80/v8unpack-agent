"""Декодирование Pattern на синтетических production-wrapper (#983)."""

import json

import pytest
import test_unresolved_type_marker_issue289 as prompt

from v8unpack_agent.catalog_resolver import resolve_data_path
from v8unpack_agent.form_context import to_llm_prompt_fragment
from v8unpack_agent.object_decoder import decode_object_attributes
from v8unpack_agent.reference_resolution import ReferenceResolutionCollector

PROP = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
COLUMN = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
SECTION = "cccccccc-cccc-4ccc-8ccc-cccccccccccc"
FIRST = "11111111-1111-4111-8111-111111111111"
SECOND = "22222222-2222-4222-8222-222222222222"


def _entry(uid, name):
    return ["2", ["1", "100", uid], json.dumps(name), ["1", '"en"', json.dumps(name)]]


def _attribute(uid, *nodes):
    descriptor = ["2", _entry(uid, "Value"), ['"Pattern"', *nodes]]
    return [["8", ["27", descriptor], "0", "1", "1"], "0"]


def _write(tmp_path, *nodes, column=None):
    sections = ["sections", "0"]
    if column:
        head = ["1", ["11", "a", "b", "c", "d", ["0", _entry(SECTION, "Items")]]]
        sections = ["sections", "1", [head, "1", ["cols", "1", _attribute(COLUMN, *column)]]]
    root = ["1", [], "0", sections, "0", ["props", "1", _attribute(PROP, *nodes)]]
    path = tmp_path / "Document.json"
    path.write_text(json.dumps({"header": [root]}), encoding="utf-8")
    return path


@pytest.mark.parametrize(("node", "name", "qualifiers"), [
    (['"N"', "1", "0", "0"], "Number", {"Digits": 1, "FractionDigits": 0, "AllowedSign": "Any"}),
    (['"N"', "30", "20", "1"], "Number", {"Digits": 30, "FractionDigits": 20, "AllowedSign": "Nonnegative"}),
    (['"S"'], "String", {"Length": 0, "AllowedLength": "Variable"}),
    (['"S"', "1", "0"], "String", {"Length": 1, "AllowedLength": "Fixed"}),
    (['"S"', "1024", "1"], "String", {"Length": 1024, "AllowedLength": "Variable"}),
    (['"D"'], "Date", {"DateFractions": "DateTime"}),
    (['"D"', '"D"'], "Date", {"DateFractions": "Date"}),
    (['"D"', '"T"'], "Date", {"DateFractions": "Time"}),
])
def test_qualified_scalar_keeps_type(tmp_path, node, name, qualifiers):
    path = _write(tmp_path, node)
    result = decode_object_attributes(path)
    prop, = result.data["Properties"]
    assert result.ok and not result.warnings
    assert prop["Type"] == name and prop["TypeComplete"] is True
    assert prop["TypeVariants"] == [{"Type": name, "Qualifiers": qualifiers}]
    assert resolve_data_path("Object.Value", path).value_type == name


def test_composite_owner_and_column_remain_distinct(tmp_path):
    path = _write(
        tmp_path, ['"S"', "255", "1"], ['"#"', FIRST],
        column=[['"#"', SECOND], ['"B"'], ['"D"'], ['"N"', "15", "2", "0"]],
    )
    calls = []

    def resolve(uid):
        calls.append(uid)
        return "CatalogRef.Sample" if uid == FIRST else None

    result = decode_object_attributes(path, resolve)
    assert result.ok and not result.warnings
    assert calls == [FIRST, SECOND]
    owner, = result.data["Properties"]
    section, = result.data["TabularSections"]
    col, = section["Properties"]
    assert (owner["UUID"], section["UUID"], col["UUID"]) == (PROP, SECTION, COLUMN)
    assert owner["Type"] is col["Type"] is None
    assert owner["TypeComplete"] is col["TypeComplete"] is True
    assert owner["TypeVariants"] == [
        {"Type": "String", "Qualifiers": {"Length": 255, "AllowedLength": "Variable"}},
        {"Type": "CatalogRef.Sample"},
    ]
    assert col["TypeVariants"] == [
        {"Type": "Ref#" + SECOND}, {"Type": "Boolean"},
        {"Type": "Date", "Qualifiers": {"DateFractions": "DateTime"}},
        {"Type": "Number", "Qualifiers": {"Digits": 15, "FractionDigits": 2, "AllowedSign": "Any"}},
    ]
    for key in ("Object.Value", "Object.Items.Value"):
        binding = resolve_data_path(key, path)
        assert binding.resolved and binding.value_type is None

    fragment = to_llm_prompt_fragment(prompt.ctx(result.data))
    block = prompt.object_block(fragment)
    marked = block["TabularSections"][0]["Properties"][0]["TypeVariants"][0]
    assert marked == {"Type": "Ref#" + SECOND, "type_resolved": False}
    assert "type_resolved" not in col["TypeVariants"][0]
    collector = ReferenceResolutionCollector()
    collector.add_attributes(result.data)
    assert (collector.applicable, collector.resolved) == (2, 1)


@pytest.mark.parametrize("node", [
    ['"N"', "0", "0", "1"], ['"N"', "31", "2", "1"], ['"N"', "10", "10", "0"],
    ['"N"', "30", "21", "0"], ['"N"', "12", "-1", "0"], ['"N"', "10", "0", "2"],
    ['"N"', "2", "0"], ['"S"', "0", "1"], ['"S"', "1025", "1"], ['"S"', True, "0"],
    ['"S"', "1", []], ['"S"', "9" * 5000, "1"], ['"D"', '"?"'], ['"D"', '"D"', "0"],
])
def test_unconfirmed_qualifier_preserves_base_type_only(tmp_path, node):
    result = decode_object_attributes(_write(tmp_path, node))
    prop, = result.data["Properties"]
    assert prop["Type"] in {"Number", "String", "Date"}
    assert prop["TypeComplete"] is False
    assert prop["TypeVariants"] == [{"Type": prop["Type"]}]
    assert any("TYPE_QUALIFIERS_UNKNOWN" in w for w in result.warnings)


@pytest.mark.parametrize("unknown", [['"X"'], [], None, ['"#"', "bad"], ['"#"', FIRST, "extra"]])
def test_unknown_does_not_hide_later_alternatives(tmp_path, unknown):
    path = _write(tmp_path, ['"#"', FIRST], unknown, ['"#"', SECOND])
    calls = []

    def resolve(uid):
        calls.append(uid)
        if uid == FIRST:
            raise OSError
        return "CatalogRef.Other"

    result = decode_object_attributes(path, resolve)
    prop, = result.data["Properties"]
    assert prop["Type"] is None and prop["TypeComplete"] is False
    assert prop["TypeVariants"] == [
        {"Type": "Ref#" + FIRST}, {"Type": None}, {"Type": "CatalogRef.Other"},
    ]
    assert calls == [FIRST, SECOND]
    assert any("TYPE_UNKNOWN" in w for w in result.warnings)
    assert any("REF_RESOLVER_FAILED" in w for w in result.warnings)


def test_empty_pattern_is_incomplete(tmp_path):
    result = decode_object_attributes(_write(tmp_path))
    prop, = result.data["Properties"]
    assert prop["Type"] is None and prop["TypeComplete"] is False
    assert prop["TypeVariants"] == []
