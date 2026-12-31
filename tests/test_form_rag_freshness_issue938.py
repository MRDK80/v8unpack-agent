"""#938: загрузка артефактов схемы 2 и повторная сборка после изменений форм."""
from pathlib import Path

import pytest

from v8unpack_agent.form_context import build_form_context
from v8unpack_agent.form_dispatcher import FormDispatcher
from v8unpack_agent.form_rag import FormRagIndex, RagLoadError, RagQueryError
from v8unpack_agent.form_router import FormRouter
from v8unpack_agent.scan_forms import FormScanIndex, scan_forms


def _embed(text: str) -> list[float]:
    # Каждая процедура и соответствующий ей запрос дают один базисный вектор.
    return [float(word in text) for word in ("Печать", "Склад", "Расчёт", "Подбор")]


def _write_form(root: Path, name: str, procedure: str) -> None:
    folder = root / "Catalog" / "Товары" / "CatalogForm" / name
    folder.mkdir(parents=True, exist_ok=True)
    bsl = folder / "CatalogForm.obj.bsl"
    bsl.write_text(f"Процедура {procedure}()\nКонецПроцедуры\n", encoding="utf-8")


def _build(root: Path, scan: FormScanIndex) -> None:
    rag = FormRagIndex(scan)
    rag.build([build_form_context(entry, root) for entry in scan.forms], _embed)
    rag.save(root / "rag")


@pytest.fixture
def original(tmp_path: Path) -> FormScanIndex:
    _write_form(tmp_path, "Список", "Печать")
    _write_form(tmp_path, "Карточка", "Расчёт")
    scan = scan_forms(tmp_path)
    assert scan.total == 2
    _build(tmp_path, scan)
    return scan


def _make_dispatcher(root: Path, scan: FormScanIndex) -> tuple[FormRagIndex, FormDispatcher]:
    path = root / "forms_scan_index.json"
    scan.save(path)
    rag = FormRagIndex(scan)
    router = FormRouter(path, scan_root=root)
    return rag, FormDispatcher(router, rag)


def _scores(root: Path, scan: FormScanIndex, query: str) -> dict[str, float]:
    rag, dispatcher = _make_dispatcher(root, scan)
    rag.load(root / "rag", _embed)
    direct = rag.query(query)
    routed = dispatcher.dispatch(query)
    assert [r.source for r in routed] == ["rag"] * len(direct)
    assert [(r.matched, r.confidence) for r in routed] == [
        (r.matched, r.confidence) for r in direct
    ]
    entries = {entry.form_name: entry for entry in scan.forms}
    for result in direct:
        entry, = result.matched
        assert entry is entries[entry.form_name]
    return {r.matched[0].form_name: r.confidence for r in direct}


def test_unchanged(tmp_path, original):
    assert _scores(tmp_path, scan_forms(tmp_path), "Печать") == {"Список": 1, "Карточка": 0}


def test_same_key_new_bsl_keeps_old_vector_until_rebuild(tmp_path, original):
    _write_form(tmp_path, "Список", "Склад")
    current = scan_forms(tmp_path)
    old = next(e for e in original.forms if e.form_name == "Список")
    new = next(e for e in current.forms if e.form_name == "Список")
    assert old.bsl_sha256 and new.bsl_sha256 and old.bsl_sha256 != new.bsl_sha256

    assert _scores(tmp_path, current, "Печать")["Список"] == 1
    assert _scores(tmp_path, current, "Склад")["Список"] == 0
    _build(tmp_path, current)
    assert _scores(tmp_path, current, "Печать")["Список"] == 0
    assert _scores(tmp_path, current, "Склад")["Список"] == 1


def test_removed_key_rejects_load(tmp_path, original):
    removed = next(e for e in original.forms if e.form_name == "Карточка")
    removed.bsl_path.unlink()
    removed.form_path.rmdir()
    current = scan_forms(tmp_path)
    rag, dispatcher = _make_dispatcher(tmp_path, current)
    with pytest.raises(RagLoadError, match="key not found in scan_index"):
        rag.load(tmp_path / "rag", _embed)
    with pytest.raises(RagQueryError, match="not ready"):
        rag.query("Расчёт")
    with pytest.raises(RagQueryError, match="not ready"):
        dispatcher.dispatch("Расчёт")
    _build(tmp_path, current)
    assert _scores(tmp_path, current, "Расчёт") == {"Список": 0}


def test_added_form_visible_only_to_router_until_rebuild(tmp_path, original):
    _write_form(tmp_path, "Выбор", "Подбор")
    current = scan_forms(tmp_path)
    rag, dispatcher = _make_dispatcher(tmp_path, current)
    rag.load(tmp_path / "rag", _embed)
    exact, = dispatcher.dispatch("Выбор")
    assert exact.source == "router" and exact.matched[0].form_name == "Выбор"
    assert _scores(tmp_path, current, "Подбор") == {"Список": 0, "Карточка": 0}
    _build(tmp_path, current)
    assert _scores(tmp_path, current, "Подбор") == {"Список": 0, "Карточка": 0, "Выбор": 1}


def test_dimension_checked_only_on_query(tmp_path, original):
    rag, dispatcher = _make_dispatcher(tmp_path, original)
    rag.load(tmp_path / "rag", lambda text: [1.0])
    assert dispatcher.dispatch("Список")[0].source == "router"
    with pytest.raises(RagQueryError, match="embedding dimension"):
        rag.query("Печать")
    with pytest.raises(RagQueryError, match="embedding dimension"):
        dispatcher.dispatch("Печать")
