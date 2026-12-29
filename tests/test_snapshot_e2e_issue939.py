"""CLI и Python API видят одно дерево и одну пару на диске (#939)."""
import json
import os
import subprocess
import sys

import pytest
import test_snapshot_publication_issue936 as publication
from test_search_fusion_issue423 import FILES

from v8unpack_agent.search_api import (
    HashedBagOfWordsDemoEmbedder,
    collect_search_corpus,
    search_with_context,
)
from v8unpack_agent.search_fragments import fragment_corpus
from v8unpack_agent.search_index import load_index, object_level

pair = publication.pair


def cli(command, root, flags, *args, stale=False):
    p = subprocess.run(
        [sys.executable, "-m", "v8unpack_agent.search_cli", command, str(root),
         "--embedder", "hashed-bow-demo", *flags, *args],
        capture_output=True, check=False, env={**os.environ, "PYTHONUTF8": "1"}, timeout=60,
    )
    assert p.returncode == (3 if stale else 0), p.stderr
    data = json.loads(p.stdout)
    assert data["schema"] == "search_cli/1" and data["command"] == command
    assert data["status"] == ("degraded" if stale else "ok")
    if not stale:
        assert not p.stderr and data["error"] is None
    return data


@pytest.mark.parametrize("fmt", ["1", "2"])
@pytest.mark.parametrize("two_levels", [False, True])
def test_disk_to_query(pair, fmt, two_levels):
    root, a, b = pair
    original = publication.files(root)
    flags = ["--snapshot", str(a)]
    if two_levels:
        flags.extend(["--object-snapshot", str(b)])
    built = cli("build", root, flags, "--snapshot-format", fmt)
    assert publication.files(root) == original
    assert ("object_snapshot" in built) == two_levels == b.exists()
    full = load_index(a)
    objects = load_index(b) if two_levels else None
    embedder = HashedBagOfWordsDemoEmbedder()
    for stale in (False, True):
        if stale:
            path = root / next(iter(FILES))
            path.write_bytes(path.read_bytes().replace("Цена".encode(), "Скидка".encode()))
            assert publication.files(root) != original
        before = publication.files(root)
        corpus = collect_search_corpus(root)
        assert len(corpus.documents.documents) == 4
        fragments = fragment_corpus(corpus)
        levels = [("snapshot", full, fragments, 6)]
        if two_levels:
            levels.append(("object_snapshot", objects, object_level(fragments), 4))
        freshness = "stale" if stale else "fresh"
        for key, index, projection, size in levels:
            assert built[key]["schema"] == "search_index/" + fmt
            assert built[key]["entries"] == len(index.entries) == len(projection.fragments) == size
            state = index.assess(embedder.identity, projection)
            assert state.compatibility == "compatible" and state.freshness == freshness

        artifact = fragments.fragments[0].document.artifact.artifact_id
        cases = [("exact", artifact, False), ("semantic", "Цена Сумма", False)]
        if two_levels:
            cases.append(("semantic", "Цена Сумма", True))
        for mode, text, fusion in cases:
            extra = ["--rank-fusion"] if fusion else []
            data = cli("query", root, flags, "--query", text, "--search-mode", mode,
                       "--top-k", "2", *extra, stale=stale)
            assert ("object_snapshot" in data) == two_levels
            for key, *_ in levels:
                assert data[key]["loaded"] and data[key]["compatibility"] == "compatible"
                assert data[key]["freshness"] == freshness
            expected = search_with_context(
                fragments, text, search_mode=mode, top_k=2, index=full, embedder=embedder,
                object_index=objects, fusion=fusion, max_chars=-1,
            )
            assert data["context"] == expected.to_dict(include_text=False)
            if stale and mode == "semantic":
                assert data["error"]["code"] == "incompatible_index"
                assert not expected.dispatch.result.hits
            else:
                assert data["context"]["search_kind"] == mode and expected.dispatch.result.hits
        assert publication.files(root) == before
