"""Диагностика необязательного шага СКД при распаковке ERF (#944)."""
from codecs import BOM_UTF8
from pathlib import Path

import pytest

from v8unpack_agent import FormArtifact, SkdResult, unpack_erf
from v8unpack_agent._safe_paths import sanitize_diagnostic


@pytest.mark.parametrize(
    ("xml", "reason"),
    [
        (None, "[skd=error] Template.bin не найден"),
        (b"<Schema><dataSet/></Schema>", "[skd=schema_without_query] СКД без текстового запроса"),
        (b"<Schema/>", "[skd=schema_without_datasets] Наборы данных"),
        (b"<Other/>", "[skd=not_schema] Корень XML"),
        (b"<Schema>", "[skd=error] Некорректная схема"),
        (b"<Schema><dataSet Name='A'><query>SELECT 1</query></dataSet></Schema>", None),
    ],
    ids=["missing", "no-query", "no-datasets", "not-schema", "invalid-xml", "query"],
)
@pytest.mark.parametrize("complete", [True, False], ids=["complete", "partial"])
def test_unpack_erf_diagnostics(tmp_path: Path, xml, reason, complete):
    source = tmp_path / "report.erf"
    source.write_bytes(b"synthetic ERF")
    root = tmp_path / "text"
    module = root / "ExternalDataProcessor.obj.bsl"
    template = root / "Template" / "Schema" / "Template.bin"
    previous = [] if complete else ["Неполная распаковка", f"Источник {source}"]
    original = FormArtifact(source.stem, {"object_module": module}, complete, previous.copy())

    def unpacker(path, output):
        assert (path, output) == (source, root)
        output.mkdir()
        module.write_bytes(b"// BSL")
        if xml is not None:
            template.parent.mkdir(parents=True)
            template.write_bytes(BOM_UTF8 + xml)
        return original

    result = unpack_erf(source, root, unpacker)

    assert result.extraction_ok is complete
    assert result.skd_extracted is (reason is None)
    assert (root / "skd_queries.json").is_file() is result.skd_extracted
    assert result.extraction_warnings[:len(previous)] == list(map(sanitize_diagnostic, previous))
    extra = result.extraction_warnings[len(previous):]
    if reason is None:
        assert not extra
    else:
        (diagnostic,) = extra
        assert diagnostic.startswith(reason)
        assert str(tmp_path) not in diagnostic
    assert original.extraction_warnings == previous
    assert result.paths == original.paths
    assert module.read_bytes() == b"// BSL"
    assert source.read_bytes() == b"synthetic ERF"
    if xml is not None:
        assert template.read_bytes() == BOM_UTF8 + xml


def test_status_without_warning_replaces_stale_flag(tmp_path, monkeypatch):
    skd = SkdResult(False, status="schema_without_query")
    monkeypatch.setattr("v8unpack_agent.pipeline.extract_skd_queries", lambda root: skd)
    original = FormArtifact("Report", {}, True, skd_extracted=True)
    result = unpack_erf(tmp_path / "report.erf", tmp_path, lambda path, root: original)

    assert not result.skd_extracted
    assert result.extraction_ok
    assert result.extraction_warnings == ["[skd=schema_without_query]"]
    assert original.skd_extracted and not original.extraction_warnings
