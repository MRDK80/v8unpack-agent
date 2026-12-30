"""One owner snapshot per attribute map, including the standard fields."""

import json
import os
from pathlib import Path

import pytest

from v8unpack_agent.elem_parser import load_owner_attribute_map

NAME = "11111111-1111-1111-1111-111111111111"
CODE = "22222222-2222-2222-2222-222222222222"


@pytest.fixture
def owner(tmp_path, monkeypatch, request):
    kind = request.param
    directory = tmp_path / kind / "Owner"
    form = directory / f"{kind}Form" / "F"
    form.mkdir(parents=True)
    metadata = directory / f"{kind}.json"
    reads = []
    original = Path.open

    def counted(path, mode="r", *args, **kwargs):
        if path == metadata and "r" in mode:
            reads.append(mode)
        return original(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", counted)
    return form, metadata, reads


@pytest.mark.parametrize("owner", ["Catalog", "ChartOfCharacteristicType"], indirect=True)
def test_one_snapshot_per_call_even_when_size_and_mtime_match(owner):
    form, metadata, reads = owner
    warnings = []
    for name, code in ((NAME, CODE), (CODE, NAME)):
        header = [["1", ["0"] * 7 + [name, code]]]
        metadata.write_bytes(json.dumps({"header": header}).encode("utf-8-sig"))
        os.utime(metadata, ns=(1_600_000_000_000_000_000,) * 2)
        assert load_owner_attribute_map(form, warnings) == {name: "Наименование", code: "Код"}
        assert warnings == []
    assert len(reads) == 2


@pytest.mark.parametrize("owner", ["Catalog"], indirect=True)
@pytest.mark.parametrize(("payload", "message"), [
    ("{", "JSON_PARSE_ERROR"),
    ("{}", "HEADER_MISSING"),
    ('{"header": false}', "VERSION_UNSUPPORTED"),
    ('{"header": [[]]}', "layout ne raspoznan dekoderom"),
])
def test_bad_owner_preserves_warning(owner, payload, message):
    form, metadata, reads = owner
    metadata.write_text(payload, encoding="utf-8")
    warnings = []
    assert load_owner_attribute_map(form, warnings) == {}
    assert len(warnings) == 1 and message in warnings[0]
    assert len(reads) == 1


def test_repeat_reads_changed_module_even_when_stat_matches(tmp_path, monkeypatch):
    import hashlib
    import importlib

    runner = importlib.import_module("v8unpack_agent.runner")
    context = importlib.import_module("v8unpack_agent.form_context")
    folder = tmp_path / "CommonForm" / "F"
    folder.mkdir(parents=True)
    (folder / "CommonForm.json").write_bytes(b"{}")
    (folder / "CommonForm.elem.json").write_bytes(b'{"tree":[{"name":"Field","type":"InputField"}]}')
    module = folder / "CommonForm.obj.bsl"
    seen = []

    def capture(value, limit):
        seen.append((value.metadata["bsl_sha256"], value.bsl_text))
        return context.to_llm_prompt_fragment(value, limit)

    monkeypatch.setattr(runner, "to_llm_prompt_fragment", capture)
    for version in (b"one", b"two"):
        contents = b"// " + version + b"\r\n"
        module.write_bytes(contents)
        os.utime(module, ns=(1_600_000_000_000_000_000,) * 2)
        outcome = runner.run_pipeline(runner.RunOptions(tmp_path, include_skd=False))
        assert outcome.completed and not outcome.degraded
        assert seen.pop() == (hashlib.sha256(contents).hexdigest(), "// " + version.decode() + "\n")
