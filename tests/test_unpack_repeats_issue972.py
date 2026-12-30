"""Повторная распаковка и явный отбор источников вызывающей стороной."""

import os
import subprocess
import sys
from pathlib import Path

from v8unpack_agent import (
    FormArtifact,
    FormsIndex,
    discover_form_sources,
    is_form_stale,
    unpack_all_forms,
    update_forms_index,
)


def test_same_source_and_changed_bytes_with_same_mtime(tmp_path):
    dump, root = tmp_path / "dump", tmp_path / "out"
    binary = dump / "Catalog" / "A" / "Forms" / "Main" / "Ext" / "Form.bin"
    binary.parent.mkdir(parents=True)
    calls = []

    def unpack(source, target):
        calls.append(source.bin_path.read_bytes())
        artifact = FormArtifact.for_source(target, source)
        module = artifact.paths["object_module"]
        module.parent.mkdir(parents=True, exist_ok=True)
        module.write_bytes(calls[-1])
        return artifact

    stamp = (1_600_000_000, 1_600_000_000)
    binary.write_bytes(b"first")
    os.utime(binary, stamp)
    first, = unpack_all_forms(dump, root, unpack)
    os.utime(first.paths["object_module"].parent, stamp)
    index = update_forms_index(dump, root, [first])
    entry = index.get(first.form_id)
    assert entry.bin_mtime == entry.unpacked_mtime
    assert not is_form_stale(entry)

    again, = unpack_all_forms(dump, root, unpack)
    assert calls == [b"first", b"first"]
    assert again == first

    binary.write_bytes(b"other")
    os.utime(binary, stamp)
    changed, = unpack_all_forms(dump, root, unpack)
    assert calls == [b"first", b"first", b"other"]
    assert changed.source == first.source
    assert changed.paths["object_module"].read_bytes() == b"other"


def test_caller_retries_only_partial_result_and_keeps_other_entry(tmp_path):
    dump, root = tmp_path / "dump", tmp_path / "out"
    for owner in ("A", "B"):
        ext = dump / "Catalog" / owner / "Forms" / "Main" / "Ext"
        ext.mkdir(parents=True)
        binary = ext / "Form.bin"
        binary.write_bytes(b"unchanged")
        os.utime(binary, (1_600_000_000, 1_600_000_000))
    a, b = discover_form_sources(dump)
    calls = []

    def unpack(source, target):
        calls.append(source.form_id)
        partial = source == b and calls.count(b.form_id) == 1
        artifact = FormArtifact.for_source(
            target, source, extraction_ok=not partial,
            extraction_warnings=["incomplete"] if partial else [],
        )
        module = artifact.paths["object_module"]
        module.parent.mkdir(parents=True, exist_ok=True)
        module.write_bytes(b"module")
        return artifact

    artifacts = unpack_all_forms(dump, root, unpack)
    index = update_forms_index(dump, root, artifacts)
    retained = index.get(a.form_id)
    assert not index.get(b.form_id).extraction_ok
    assert not is_form_stale(index.get(b.form_id))
    pending = [key for key, entry in index.entries().items() if not entry.extraction_ok]
    retry = unpack_all_forms(dump, root, unpack, form_ids=pending)
    assert calls == [a.form_id, b.form_id, b.form_id]
    assert [art.source for art in retry] == [b]
    updated = update_forms_index(dump, root, retry, index=index)
    assert updated.get(a.form_id) == retained
    assert updated.get(b.form_id).extraction_ok
    assert unpack_all_forms(dump, root, unpack, form_ids=[]) == []
    assert len(calls) == 3


def test_documented_stub_does_not_accept_old_module(tmp_path):
    """Старый модуль на диске не подтверждает успех нового извлечения."""
    repo = Path(__file__).resolve().parents[1]
    doc = (repo / "docs" / "pipeline.md").read_text(encoding="utf-8")
    example = doc.split("## Канонический вызов", 1)[1].split("```python", 1)[1].split("```", 1)[0]
    dump = tmp_path / "unpacked_cf"
    ext = dump / "Catalog" / "A" / "Forms" / "Main" / "Ext"
    ext.mkdir(parents=True)
    (ext / "Form.bin").write_bytes(b"synthetic")
    source, = discover_form_sources(dump)
    old = FormArtifact.for_source(tmp_path / "text_layer", source).paths["object_module"]
    old.parent.mkdir(parents=True)
    old.write_bytes(b"old")
    script = tmp_path / "example.py"
    script.write_text(example, encoding="utf-8")
    subprocess.run(
        [sys.executable, str(script)], cwd=tmp_path, check=True,
        env={**os.environ, "PYTHONPATH": str(repo)},
    )
    index = FormsIndex.load(tmp_path / "forms_index.json")
    assert not index.get(source.form_id).extraction_ok
    assert old.read_bytes() == b"old"
