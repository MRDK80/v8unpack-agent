"""Проверка двухфайловой публикации рядом с каждой из целей."""
from pathlib import Path

import pytest
from test_search_fusion_issue423 import FILES

from v8unpack_agent import search_api, search_cli
from v8unpack_agent.search_index import SearchIndexError, load_index


def build(root, a, b, fmt):
    return search_cli.main(["build", str(root), "--snapshot", str(a),
                            "--object-snapshot", str(b), "--embedder", "hashed-bow-demo",
                            "--snapshot-format", fmt])


def files(path: Path):
    return {p.relative_to(path): p.read_bytes() for p in path.rglob("*") if p.is_file()}


@pytest.fixture
def pair(tmp_path):
    root, dest = tmp_path / "source", tmp_path / "out"
    for name, body in FILES.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body.encode("utf-8"))
    a, b = dest / "a" / "same", dest / "b" / "same"
    for target in (a, b):
        target.parent.mkdir(parents=True)
    return root, a, b


@pytest.mark.parametrize("fmt", ["1", "2"])
def test_failed_second_build_preserves_both(pair, monkeypatch, fmt):
    root, a, b = pair
    assert build(root, a, b, fmt) == 0
    before = files(a.parent.parent)
    (root / next(iter(FILES))).write_bytes(b"// update")
    original = search_api.build_index
    calls = 0

    def fail_second(result, embedder):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise SearchIndexError("embedder_failed", "test")
        return original(result, embedder)

    monkeypatch.setattr(search_api, "build_index", fail_second)
    assert build(root, a, b, fmt) == 4
    assert before == files(a.parent.parent)


@pytest.mark.parametrize("fmt", ["1", "2"])
def test_destination_unavailable_preserves_first_level(pair, fmt):
    root, a, b = pair
    assert build(root, a, b, fmt) == 0
    before = files(a.parent.parent)
    (root / next(iter(FILES))).write_bytes(b"// update")
    assert build(root, a, b.parent / "missing" / "index", fmt) == 5
    assert before == files(a.parent.parent)


@pytest.mark.parametrize("fmt", ["1", "2"])
def test_rebuild_keeps_unrelated_files_and_removes_old_vectors(pair, fmt):
    root, a, b = pair
    assert build(root, a, b, "2") == 0
    unrelated = a.with_name(a.name + ".0123456789abcdef.vec")
    unrelated.write_bytes(b"other")
    (root / next(iter(FILES))).write_bytes(b"// update")
    for _ in range(2):
        assert build(root, a, b, fmt) == 0
        assert unrelated.read_bytes() == b"other"
        assert load_index(a).entries and load_index(b).entries
        assert len(list(a.parent.parent.rglob("*.vec"))) == (3 if fmt == "2" else 1)
        assert not any(p.is_dir() for folder in (a.parent, b.parent) for p in folder.iterdir())
