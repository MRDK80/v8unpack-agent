"""После отказа публикации читаем состояние только новым процессом CLI."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import test_snapshot_publication_issue936 as publication
from test_search_fusion_issue423 import FILES

pair = publication.pair


def query(root, a, b, *, complete):
    p = subprocess.run(
        [sys.executable, "-m", "v8unpack_agent.search_cli", "query", str(root),
         "--snapshot", str(a), "--object-snapshot", str(b), "--embedder", "hashed-bow-demo",
         "--rank-fusion", "--search-mode", "semantic", "--query", "Цена Сумма"],
        check=False, capture_output=True, env={**os.environ, "PYTHONUTF8": "1"}, timeout=60,
    )
    assert p.returncode == (0 if complete else 3), p.stderr
    data = json.loads(p.stdout)
    if complete:
        assert data["status"] == "ok"
        for key in ("snapshot", "object_snapshot"):
            assert data[key]["loaded"] and data[key]["compatibility"] == "compatible"
            assert data[key]["freshness"] == "fresh"
    else:
        assert data["status"] == "degraded"
        assert data["snapshot"]["error_code"] == "snapshot_not_found"


def update(root):
    path = root / next(iter(FILES))
    before = path.read_bytes()
    after = before.replace("Цена".encode(), "Скидка".encode())
    assert before != after
    path.write_bytes(after)
    return path, before, after


@pytest.mark.parametrize("existing", [False, True])
@pytest.mark.parametrize(("fmt", "failure"), [
    ("1", "prepare"), ("2", "prepare"), ("2", "vector"),
    ("1", "publish"), ("2", "publish"),
])
def test_rollback(pair, monkeypatch, capsys, existing, fmt, failure):
    root, a, b = pair
    if existing:
        assert publication.build(*pair, fmt) == 0
    neighbor = b.with_name(b.name + ".0123456789abcdef.vec")
    neighbor.write_bytes(b"other")
    saved = publication.files(a.parent.parent)
    path, before, after = update(root)
    replace = os.replace
    failed = False

    def fail_once(src, dst):
        nonlocal failed
        target = Path(dst)
        if not failed and (
            (failure == "prepare" and target.name == b.name and target != b and b.parent in target.parents)
            or (failure == "vector" and target.parent == b.parent and target.suffix == ".vec")
            or (failure == "publish" and target == a)
        ):
            failed = True
            raise OSError("test")
        replace(src, dst)

    capsys.readouterr()
    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", fail_once)
        assert publication.build(*pair, fmt) == 5
    assert failed and json.loads(capsys.readouterr().out)["error"]["code"] == "snapshot_write_failed"
    assert publication.files(a.parent.parent) == saved
    assert not list(a.parent.parent.rglob(".search-*"))
    path.write_bytes(before)
    query(*pair, complete=existing)
    path.write_bytes(after)
    assert publication.build(*pair, fmt) == 0
    query(*pair, complete=True)
    assert neighbor.read_bytes() == b"other"


@pytest.mark.parametrize("fmt", ["1", "2"])
@pytest.mark.parametrize("existing", [False, True])
def test_abrupt_exit_after_second_level(pair, existing, fmt):
    root, a, b = pair
    if existing:
        assert publication.build(*pair, fmt) == 0
    update(root)
    neighbor = a.parent / "other"
    neighbor.write_bytes(b"keep")
    p = subprocess.run(
        [sys.executable, "-c", """
import os, sys
from pathlib import Path
from v8unpack_agent.search_cli import main
replace = os.replace
def interrupt(src, dst):
    replace(src, dst)
    if Path(dst) == Path(sys.argv[1]):
        os._exit(73)
os.replace = interrupt
sys.exit(main(sys.argv[2:]))
""", str(b), "build", str(root), "--snapshot", str(a), "--object-snapshot", str(b),
         "--embedder", "hashed-bow-demo", "--snapshot-format", fmt],
        check=False, capture_output=True, timeout=60,
    )
    assert p.returncode == 73 and not p.stdout, p.stderr
    assert b.is_file()
    query(*pair, complete=False)
    assert publication.build(*pair, fmt) == 0
    query(*pair, complete=True)
    assert neighbor.read_bytes() == b"keep"


def test_failed_rollback_reports_recovery(pair, monkeypatch, capsys):
    root, a, _ = pair
    assert publication.build(*pair, "2") == 0
    update(root)
    replace = os.replace

    def deny_restore(src, dst):
        if Path(dst) == a:
            raise OSError("test")
        replace(src, dst)

    capsys.readouterr()
    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", deny_restore)
        assert publication.build(*pair, "2") == 5
    assert json.loads(capsys.readouterr().out)["error"]["code"] == "snapshot_recovery_required"
    assert list(a.parent.rglob("previous"))
    query(*pair, complete=False)
    assert publication.build(*pair, "2") == 0
    query(*pair, complete=True)
