"""Compare the same UTF-8 input at the form, module and search boundaries."""
import json

import pytest
import test_fragment_framed_issue460 as framed
import test_output_characterization_issue456 as fixture

from v8unpack_agent import search_cli
from v8unpack_agent.form_context import build_form_context, to_llm_prompt_fragment
from v8unpack_agent.module_projection import to_llm_module_fragment
from v8unpack_agent.scan_forms import scan_forms
from v8unpack_agent.search_api import collect_search_corpus, search_with_context
from v8unpack_agent.search_fragments import fragment_corpus
from v8unpack_agent.untrusted_transport import decode_block


@pytest.mark.parametrize("newline", ["\n", "\r\n"])
@pytest.mark.parametrize("final", [True, False])
def test_same_source(tmp_path, capsys, newline, final):
    root = fixture._make_export(tmp_path)
    canonical = fixture.MODULE_BSL if final else fixture.MODULE_BSL.rstrip("\n")
    raw = fixture.BOM + canonical.replace("\n", newline).encode("utf-8")
    files = (root / fixture.MODULE_PATH, root.joinpath(*fixture.FORM_DIR, "ItemForm.obj.bsl"))
    for path in files:
        path.write_bytes(raw)

    form = build_form_context(scan_forms(root).forms[0], root)
    assert form.bsl_text == "\ufeff" + canonical
    legacy = to_llm_prompt_fragment(form)
    assert legacy == to_llm_prompt_fragment(form, representation="legacy")
    assert canonical in legacy
    prompt = to_llm_prompt_fragment(form, representation="framed")
    assert decode_block(framed._blocks(prompt)[-1]).text == form.bsl_text

    source = raw.decode("utf-8")
    entry = framed._entry()
    projection = to_llm_module_fragment(entry, source)
    assert projection == to_llm_module_fragment(entry, source, representation="legacy")
    assert projection.text.endswith(canonical)
    full = to_llm_module_fragment(entry, source, representation="framed", bsl_bytes=raw)
    assert decode_block(framed._blocks(full.text)[-1]).text == source
    tiny = to_llm_module_fragment(
        entry, source, representation="framed", bsl_bytes=raw, max_chars=1
    )
    assert tiny.truncated and not tiny.text and tiny.diagnostics == full.diagnostics
    assert tiny.original_chars == len(source)

    corpus = fragment_corpus(collect_search_corpus(root))
    query = "SharedHelpers"
    for mode, budget in (("legacy", -1), ("framed", -1), ("framed", 0)):
        args = ["query", str(root), "--query", query, "--max-chars", str(budget), "--include-text"]
        if mode == "framed":
            args.extend(["--representation", mode])
        code = search_cli.main(args)
        response = json.loads(capsys.readouterr().out)["context"]
        api = search_with_context(corpus, query, max_chars=budget, representation=mode)
        assert response == api.to_dict(include_text=True)
        if budget == 0:
            assert code == 3 and response["status"] == "insufficient_budget"
            assert not response["text"] and not response["included"]
            omission, = response["omitted"]
            assert omission["reason"] == "budget" and omission["source_document_ids"]
            assert omission["omitted_span"] == {"start_line": 1, "end_line": 5}
        else:
            assert code == 0
            if mode == "legacy":
                assert response["included"][0]["text"] == canonical
            else:
                block, = framed._blocks(response["text"])
                assert decode_block(block).text == canonical
    assert all(path.read_bytes() == raw for path in files)
