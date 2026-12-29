"""Переход от статусов макета СКД к результату post-run report (#933)."""

from codecs import BOM_UTF8

import pytest

from v8unpack_agent.run_report import RunObjectStatus, skd_status
from v8unpack_agent.skd_extractor import extract_skd_queries


@pytest.mark.parametrize("warnings", [False, True])
@pytest.mark.parametrize("status", ["schema_without_query", "schema_without_datasets", "not_schema"])
def test_no_query_is_excluded_even_with_diagnostics(status, warnings):
    assert skd_status(False, has_warnings=warnings, status=status) == (
        RunObjectStatus.EXCLUDED, status,
    )


@pytest.mark.parametrize("status", [None, "query_extracted"])
@pytest.mark.parametrize(
    "warnings, expected",
    [
        (False, (RunObjectStatus.COMPLETE, None)),
        (True, (RunObjectStatus.PARTIAL, "skd_warning")),
    ],
)
def test_extracted_query(status, warnings, expected):
    assert skd_status(True, has_warnings=warnings, status=status) == expected


@pytest.mark.parametrize("warnings", [False, True])
@pytest.mark.parametrize(
    "extracted, status",
    [(False, "error"), (True, "error"), (False, "query_extracted")],
)
def test_failure_takes_precedence(extracted, status, warnings):
    assert skd_status(extracted, has_warnings=warnings, status=status) == (
        RunObjectStatus.FAILED, "skd_not_extracted",
    )


def test_legacy_warning_without_extraction_is_still_failed():
    assert skd_status(skd_extracted=False, has_warnings=True) == (
        RunObjectStatus.FAILED, "skd_not_extracted",
    )


@pytest.mark.parametrize(
    "extracted, status",
    [(False, "unknown value"), (True, "unknown value"), (True, "not_schema")],
)
def test_unknown_or_inconsistent_result(extracted, status):
    assert skd_status(extracted, has_warnings=False, status=status) == (
        RunObjectStatus.FAILED, "skd_unknown",
    )


@pytest.mark.parametrize("failure", ["read", "write"])
def test_extractor_failure_reaches_report(tmp_path, failure):
    template = tmp_path / "Template.bin"
    if failure == "read":
        template.mkdir()  # путь обнаружен, но чтение невозможно
    else:
        template.write_bytes(
            BOM_UTF8 + b"<SchemaFile><dataSet><name>N</name><query>SELECT 1</query></dataSet></SchemaFile>"
        )
        # Экстрактор #901 сохраняет чужой файл и сообщает об отказе публикации.
        (tmp_path / "skd_queries.json").write_bytes(b"{}")

    result = extract_skd_queries(tmp_path)

    assert bool(result.datasets) is (failure == "write")
    assert result.status == "error" and result.warnings
    assert skd_status(
        result.skd_extracted, has_warnings=bool(result.warnings), status=result.status,
    ) == (RunObjectStatus.FAILED, "skd_not_extracted")
