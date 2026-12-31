"""Совпадение одиночного и последовательного пути (#969)."""
import importlib

import pytest


@pytest.mark.parametrize("layout", ["config", "external", "elem_only"])
@pytest.mark.parametrize("payload", [
    b'{"tree":[{"name":"Field","type":"InputField","data_path":"Field"}]}',
    b'{}', b'{invalid', None,
])
def test_one_structure_for_hash_summary_and_status(tmp_path, monkeypatch, layout, payload):
    root = tmp_path / "source"
    external = layout == "external"
    folder = root / ("A.epf/Form/F" if external else "Catalog/A/CatalogForm/F")
    folder.mkdir(parents=True)
    name = folder.parent.name
    (folder / f"{name}.json").write_bytes(b"{}")
    if layout != "elem_only":
        (folder / f"{name}.obj.bsl").write_bytes(b"// text\r\n")
    if payload is not None:
        (folder / f"{name}.elem.json").write_bytes(payload)

    runner = importlib.import_module("v8unpack_agent.runner")
    parser = importlib.import_module("v8unpack_agent.elem_parser")
    context = importlib.import_module("v8unpack_agent.form_context")
    scan = importlib.import_module("v8unpack_agent.scan_forms")
    mode = "external" if external else "config"
    index = scan.scan_forms(root, mode=mode)
    if layout == "elem_only" and payload is None:
        assert not index.forms
        assert not runner.run_pipeline(runner.RunOptions(root, include_skd=False)).report.objects
        return
    entry, = index.forms
    expected = context.build_form_context(entry, root, type_resolver=index.resolve_reference_type)
    ok, reason = runner._probe_elem_index(expected, root)
    calls, contexts = [], []
    parse = parser.parse_elem_json

    def counted(path, *, write_index=True):
        calls.append((path, write_index))
        return parse(path, write_index=write_index)

    def fragment(value, limit):
        contexts.append(value)
        return context.to_llm_prompt_fragment(value, limit)

    for module in (parser, runner, context):
        monkeypatch.setattr(module, "parse_elem_json", counted)
    monkeypatch.setattr(runner, "to_llm_prompt_fragment", fragment)
    outcome = runner.run_pipeline(runner.RunOptions(root, mode=mode, include_skd=False))
    assert outcome.completed
    row, = outcome.report.to_dict()["objects"]
    assert row["status"] == ("complete" if ok else "partial")
    assert row.get("reason_code", "") == reason
    assert contexts == [expected]
    assert outcome.prompt_chars == len(context.to_llm_prompt_fragment(expected))
    assert calls == [(folder, False)]
