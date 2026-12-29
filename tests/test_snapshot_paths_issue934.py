"""Проверка путей CLI до чтения корпуса, обе схемы хранения (#934)."""
import json
import os

import pytest
from test_search_fusion_issue423 import FILES

from v8unpack_agent import search_cli
from v8unpack_agent.search_index import load_index


@pytest.fixture
def root(tmp_path):
    root = tmp_path / "source"
    for relative, text in FILES.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))
    return root


def args(command, root, target, other, fmt):
    flags = ["--snapshot-format", fmt] if command == "build" else ["--query", "Цена", "--rank-fusion"]
    return [command, str(root), "--snapshot", str(target), "--object-snapshot", str(other),
            "--embedder", "hashed-bow-demo", *flags]


@pytest.mark.parametrize("fmt", ["1", "2"])
def test_distinct_then_same_path(tmp_path, root, capsys, monkeypatch, fmt):
    target, other = tmp_path / "index", tmp_path / "objects"
    assert search_cli.main(args("build", root, target, other, fmt)) == 0
    data = json.loads(capsys.readouterr().out)
    assert (data["snapshot"]["entries"], data["object_snapshot"]["entries"]) == (6, 4)
    assert (len(load_index(target).entries), len(load_index(other).entries)) == (6, 4)
    original = {p: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(search_cli, "_fragmentation", lambda *a: pytest.fail("corpus accessed"))
    for command in ("build", "query"):
        for alias in (target, "index", os.path.join("source", "..", "index")):
            assert search_cli.main(args(command, root, target, alias, fmt)) == 2
            out, err = capsys.readouterr()
            assert not out and "--object-snapshot" in err and str(tmp_path) not in err
    assert {p: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == original


@pytest.mark.parametrize("alias", ["same", "hardlink", "symlink", "vector"])
def test_aliases_do_not_write(tmp_path, root, capsys, alias):
    target = tmp_path / "index"
    other = tmp_path / "alias"
    if alias == "same":
        other = target
    elif alias == "vector":
        other = tmp_path / "index.0123456789abcdef.vec"
    else:
        target.write_bytes(b"keep")
        try:
            if alias == "hardlink":
                other.hardlink_to(target)
            else:
                other.symlink_to(target)
        except OSError:
            pytest.skip("links not supported")
    for a, b in ((target, other), (other, target)):
        assert search_cli.main(args("build", root, a, b, "2")) == 2
        assert not capsys.readouterr().out
    if alias in ("same", "vector"):
        assert not target.exists() and not other.exists()
    else:
        assert target.read_bytes() == other.read_bytes() == b"keep"
