"""Два уровня сверяются с разными проекциями одной версии корпуса."""
import json
from dataclasses import replace

import pytest
from test_search_fusion_issue423 import FILES

from v8unpack_agent import search_api, search_cli
from v8unpack_agent.search_fragments import fragment_corpus
from v8unpack_agent.search_index import load_index, object_level


def build(root, a, b=None):
    flags = ["--object-snapshot", str(b)] if b is not None else []
    return search_cli.main(["build", str(root), "--snapshot", str(a),
                            "--embedder", "hashed-bow-demo", *flags])


@pytest.fixture
def source(tmp_path):
    root = tmp_path / "source"
    for name, body in FILES.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body.encode("utf-8"))
    return root


@pytest.mark.parametrize("equal", [False, True])
def test_valid_pair(tmp_path, source, equal):
    if equal:
        for name in FILES:
            (source / name).write_bytes(b"// one")
    a, b = tmp_path / "a", tmp_path / "b"
    assert build(source, a, b) == 0
    full, objects = load_index(a), load_index(b)
    result = fragment_corpus(search_api.collect_search_corpus(source))
    assert full.entries and (len(full.entries) == len(objects.entries)) == equal
    assert full.assess(objects.embedder, result).freshness == "fresh"
    assert objects.assess(full.embedder, object_level(result)).freshness == "fresh"


@pytest.mark.parametrize("level", [1, 2])
@pytest.mark.parametrize("fault", ["model", "dimension", "version", "source", "text"])
def test_mismatch_before_publication(tmp_path, source, capsys, monkeypatch, level, fault):
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_bytes(b"previous fragments")
    b.write_bytes(b"previous objects")
    real = search_api.build_index
    calls = 0

    def substitute(result, embedder):
        nonlocal calls
        calls += 1
        index = real(result, embedder)
        if calls != level:
            return index
        if fault == "model":
            return replace(index, embedder=replace(index.embedder, name="other"))
        if fault == "dimension":
            return replace(index, embedder=replace(index.embedder, dimension=1))
        if fault == "version":
            return replace(index, representation_version="other")
        if fault == "source":
            (source / next(iter(FILES))).write_bytes(b"// changed")
            changed = fragment_corpus(search_api.collect_search_corpus(source))
            return real(changed if level == 1 else object_level(changed), embedder)
        entry = replace(index.entries[-1], text_sha256="changed")
        return replace(index, entries=(*index.entries[:-1], entry))

    monkeypatch.setattr(search_api, "build_index", substitute)
    assert build(source, a, b) == 4
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "snapshot_pair_mismatch"
    assert (a.read_bytes(), b.read_bytes()) == (b"previous fragments", b"previous objects")


def test_single_level_uses_one_build(tmp_path, source, monkeypatch):
    original = search_api.build_index
    calls = []

    def spy(result, embedder):
        calls.append(len(result.fragments))
        return original(result, embedder)

    monkeypatch.setattr(search_api, "build_index", spy)
    assert build(source, tmp_path / "a") == 0
    assert calls == [6]
