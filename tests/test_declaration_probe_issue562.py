"""Independent expectations for the oversized declaration experiment."""
import hashlib
import json

import pytest

from scripts import declaration_probe as study
from scripts.form_fixture_issue500 import write_fixture
from v8unpack_agent.dynamic_forms_context import analyze_dynamic_form
from v8unpack_agent.form_evidence import MAX_BYTES


def _fixture(root, names=("Code",)):
    meta, elem = write_fixture(root, list(names))
    elem.write_bytes(b" " * MAX_BYTES + elem.read_bytes())
    return meta, elem


def _source(body, params=""):
    return f"Procedure Build({params})\n{body}\nEndProcedure", "Form/Module.bsl"


def test_whitespace_is_lexical():
    raw = br'{ "name": "a  b \" c \\ d", "x": 1.0e2, "p": "\u0020" }'
    result = study._compact(raw)
    assert json.loads(result) == json.loads(raw)
    assert b"1.0e2" in result and br"\u0020" in result


@pytest.mark.parametrize("large", [0, 1])
def test_identity_and_conditional_link(tmp_path, large):
    paths = write_fixture(tmp_path, ["Code"])
    source = _source('If Flag Then\nX=Items.Add(Prefix,Type("FormField"));\nX.Width=8;\nEndIf;')
    reference = analyze_dynamic_form(*source, *paths)
    paths[large].write_bytes(b" " * MAX_BYTES + paths[large].read_bytes())
    assert analyze_dynamic_form(*source, *paths).reason == "declarations_byte_budget"
    assert analyze_dynamic_form(*source, *paths).index is None
    before = tuple(hashlib.sha256(p.read_bytes()).hexdigest() for p in paths)
    attempt = study.probe(*source, *paths)
    assert attempt.original_sha256 == before != attempt.compact_sha256
    assert attempt.result.to_dict() == reference.to_dict()
    add, setter = attempt.result.projection()["operations"]
    assert [(row["operation_kind"], row["source"]["start_line"]) for row in (add, setter)] == [
        ("element_add", 3), ("property_set", 4)
    ]
    assert setter["operation_resolution"] == setter["target"]["resolution"] == "exact"
    assert add["operation_resolution"] == "partial"
    assert add["target"]["name"]["resolution"] == "partial"
    assert setter["target"]["reference"] == add["id"]
    assert setter["conditions"] == add["conditions"] and add["conditions"]
    assert setter["source"]["snapshot_sha256"] == hashlib.sha256(source[0].encode()).hexdigest()
    assert setter["provenance"] and setter["runtime_execution"] == "unknown"


@pytest.mark.parametrize("names,params,receiver", [
    (["Items"], "", "Items"), (["Code"], "Items", "Items"), (["Code"], "", "Other.Items"),
])
def test_no_fabricated_link(tmp_path, names, params, receiver):
    result = study.probe(*_source(f'{receiver}.Add("X", Type("FormField"));', params),
                         *_fixture(tmp_path, names)).result
    assert result.status == "complete"
    assert all(row["operation_resolution"] == "unresolved" for row in result.projection()["operations"])


@pytest.mark.parametrize("invalid", ["blank", "layout", "unsupported", "duplicate", "nodes", "compact", "limit", "second"])
def test_failed_inventory_has_no_index(tmp_path, invalid):
    meta, elem = _fixture(tmp_path)
    if invalid == "blank":
        elem.write_bytes(b" " * (MAX_BYTES + 1))
    elif invalid == "layout":
        doc = json.loads(elem.read_bytes())
        del doc["tree"]
        elem.write_bytes(b" " * MAX_BYTES + json.dumps(doc).encode())
    elif invalid == "unsupported":
        meta.write_bytes(b'{"form":[]}')
    elif invalid == "duplicate":
        elem.write_bytes(b" " * MAX_BYTES + b'{"props":null,"props":[]}')
    elif invalid == "nodes":
        elem.write_bytes(b" " * MAX_BYTES + b'{"a":[' + b"0," * 200_001 + b"0]}")
    elif invalid == "compact":
        elem.write_bytes(b'{"data":"' + b" " * MAX_BYTES + b'"}')
    elif invalid == "limit":
        elem.write_bytes(b" " * (study.MAX_INPUT_BYTES + 1))
    else:
        (elem.parent / "Second.elem.json").write_bytes(b"{}")
    result = study.probe(*_source('Items.Add("X", Type("FormField"));'), meta, elem).result
    assert result.status != "complete" and result.index is None and result.reason


def test_changed_snapshot_discards_results(tmp_path, monkeypatch):
    paths = _fixture(tmp_path)
    original = study.analyze_dynamic_form

    def change(*args):
        result = original(*args)
        if result.status == "complete":
            paths[1].write_bytes(b"{}")
        return result

    monkeypatch.setattr(study, "analyze_dynamic_form", change)
    result = study.probe(*_source('Items.Add("X", Type("FormField"));'), *paths).result
    assert result.reason == "declarations_snapshot_changed" and result.index is None


def test_measured_link_is_scoped_to_creator_not_just_an_operation(tmp_path):
    paths = _fixture(tmp_path)
    source = _source('If Flag Then\nX=Items.Add("X", Type("FormField"));\nEndIf;\nX.Width=8;')
    initial = analyze_dynamic_form(*source, *paths)
    result = study.probe(*source, *paths).result
    assert initial.metrics()["operations"] == 0
    add, setter = result.projection()["operations"]
    assert add["conditional"] and add["target"]["resolution"] == "exact"
    assert setter["target"]["resolution"] == setter["operation_resolution"] == "unresolved"
    counts = result.metrics()
    assert counts["operations"] == counts["exact"] + counts["partial"] + counts["unresolved"] == 2
    assert counts["conditional"] == counts["unresolved"] == 1
