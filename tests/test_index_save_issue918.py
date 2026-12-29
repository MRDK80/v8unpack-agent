"""Сохранение обоих индексов и состояние Router после неудачной записи (#918)."""
import json
import os
from dataclasses import replace
from pathlib import Path

import pytest

from v8unpack_agent import FormsIndex, FormsIndexEntry
from v8unpack_agent.form_router import FormRouter
from v8unpack_agent.scan_forms import FormEntry, FormScanIndex


def _entry(name):
    folder = Path("Catalog") / "Demo" / "Form" / name
    return FormEntry(
        "Catalog", "Demo", "Form", name, folder, folder / "module.bsl", folder / "form.json"
    )


def _index(kind, name):
    if kind is FormScanIndex:
        return FormScanIndex(forms=[_entry(name)], total=1)
    return FormsIndex({"id": FormsIndexEntry("Form.bin", "unpacked", 1.0, 2.0, form_name=name)})


@pytest.mark.parametrize("kind", [FormsIndex, FormScanIndex])
def test_first_save_and_update_preserve_json_format(tmp_path, kind):
    target = tmp_path / "nested" / "index.json"
    for name in ("Первая", "Вторая"):
        updating = target.exists()
        if updating and os.name == "posix":
            target.chmod(0o640)
        index = _index(kind, name)
        assert index.save(target) == target
        expected = json.dumps(index.to_dict(), indent=2, ensure_ascii=False)
        assert target.read_text(encoding="utf-8") == expected
        assert kind.load(target).to_dict() == index.to_dict()
        assert list(target.parent.iterdir()) == [target]
        if updating and os.name == "posix":
            assert target.stat().st_mode & 0o777 == 0o640


@pytest.mark.parametrize("kind", [FormsIndex, FormScanIndex])
@pytest.mark.parametrize("existing", [False, True], ids=["create", "update"])
@pytest.mark.parametrize("stage", ["serialize", "write", "fsync", "replace"])
def test_failed_save_keeps_previous_file(tmp_path, monkeypatch, kind, existing, stage):
    target = tmp_path / "index.json"
    original = _index(kind, "Исходная")
    if existing:
        original.save(target)
    before = target.read_bytes() if existing else None
    changed = _index(kind, "Новая")

    def fail_sync(fd):
        raise OSError("fsync failed")

    def fail_replace(source, destination):
        assert Path(destination) == target
        assert Path(source).parent == target.parent
        assert Path(source) != target
        assert json.loads(Path(source).read_bytes()) == changed.to_dict()
        assert (target.read_bytes() if target.exists() else None) == before
        raise OSError("replace failed")

    if stage == "serialize":
        monkeypatch.setattr(changed, "to_dict", lambda: {"invalid": object()})
        error = TypeError
    elif stage == "write":
        # Одиночный суррогат допустим в str, но не кодируется в UTF-8.
        monkeypatch.setattr(changed, "to_dict", lambda: {"invalid": chr(0xD800)})
        error = UnicodeEncodeError
    else:
        monkeypatch.setattr(os, stage, fail_sync if stage == "fsync" else fail_replace)
        error = OSError

    with pytest.raises(error, match=f"{stage} failed" if error is OSError else None):
        changed.save(target)

    assert list(tmp_path.iterdir()) == ([target] if existing else [])
    if existing:
        assert target.read_bytes() == before
        assert kind.load(target).to_dict() == original.to_dict()


@pytest.mark.parametrize("existing", [False, True], ids=["create", "update"])
def test_failed_reindex_does_not_publish_in_memory(tmp_path, monkeypatch, existing):
    target = tmp_path / "index.json"
    initial = _entry("Первый")
    if existing:
        FormScanIndex(forms=[initial], total=1).save(target)
    router = FormRouter(target)
    updated = replace(initial, bsl_mtime=20.0)
    added = _entry("Другой")

    def fail_save(self, out_path):
        raise OSError("save failed")

    with monkeypatch.context() as patch:
        patch.setattr(FormScanIndex, "save", fail_save)
        with pytest.raises(OSError, match="save failed"):
            router.reindex([updated, added])

    assert router.route(initial.form_name).matched == ([initial] if existing else [])
    assert not router.route(added.form_name).matched
    assert target.exists() == existing
    assert FormScanIndex.load(target).forms == ([initial] if existing else [])

    router.reindex([updated])
    assert router.route(initial.form_name).matched == [updated]
    assert FormScanIndex.load(target).forms == [updated]


def test_save_preserves_link_and_returns_original_path(tmp_path):
    target = tmp_path / "data" / "index.json"
    _index(FormsIndex, "First").save(target)
    link = tmp_path / "current.json"
    try:
        link.symlink_to(target.relative_to(tmp_path))
    except OSError:
        pytest.skip("symlinks unavailable")
    updated = _index(FormsIndex, "Second")
    assert updated.save(link) == link
    assert link.is_symlink()
    assert FormsIndex.load(target).entries() == updated.entries()
