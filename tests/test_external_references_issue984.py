"""An external form needs explicit and unambiguous owner metadata (#984)."""
import json

import pytest
import test_reference_type_resolution as metadata

from v8unpack_agent.form_context import build_form_context
from v8unpack_agent.platform_reference_types import (
    PLATFORM_REFERENCE_TYPES,
    PLATFORM_TYPES_WITHOUT_XDTO_NAME,
)
from v8unpack_agent.runner import RunOptions, run_pipeline
from v8unpack_agent.scan_forms import (
    SCAN_WARNING_REFERENCE_UUID_CONFLICT,
    FormScanIndex,
    scan_forms,
    scan_warning_code,
)

KNOWN = "aaaa1111-1111-4111-8111-111111111111"
PLATFORM = "acf6192e-81ca-46ef-93a6-5a6968b78663"
UNKNOWN = metadata.UNKNOWN_UUID


@pytest.fixture(params=[("Demo.epf", "Form"), ("Demo.erf", "ReportForm")])
def external(tmp_path, request):
    artifact, container = request.param
    root = tmp_path / "external"
    folder = root / "External" / artifact
    form = folder / container / "Main"
    form.mkdir(parents=True)
    (form / f"{container}.obj.bsl").write_text("// synthetic", encoding="utf-8")
    (form / f"{container}.json").write_text("{}", encoding="utf-8")
    raw = metadata._write_object_with_types(folder, [['"#"', u] for u in (KNOWN, PLATFORM, UNKNOWN)])
    raw.rename(folder / "ExternalDataProcessor.json")
    return root


@pytest.mark.parametrize("source", ["absent", "unique", "conflict", "case-conflict"])
def test_context_and_report_use_same_evidence(tmp_path, external, source):
    config = tmp_path / "config"
    metadata._write_metadata_object(config, "Catalog", "Products", KNOWN)
    if source in ("conflict", "case-conflict"):
        other = KNOWN if source == "conflict" else KNOWN.upper()
        metadata._write_metadata_object(config, "Document", "Order", other)
    owner = scan_forms(config)
    assert owner.resolve_reference_type(KNOWN) == "CatalogRef.Products"
    kwargs = {} if source == "absent" else {"owner_index": owner}
    index = scan_forms(external, mode="external", **kwargs)
    assert index.reference_types == {}
    assert ("conflict" in source) == any(
        scan_warning_code(w) == SCAN_WARNING_REFERENCE_UUID_CONFLICT for w in index.scan_warnings
    )
    entry, = index.forms
    context = build_form_context(entry, external, type_resolver=index.resolve_reference_type)
    assert [p["Type"] for p in context.object_attributes["Properties"]] == [
        "CatalogRef.Products" if source == "unique" else "Ref#" + KNOWN,
        PLATFORM_REFERENCE_TYPES[PLATFORM],
        "Ref#" + UNKNOWN,
    ]
    outcome = run_pipeline(RunOptions(external, mode="external", include_skd=False, **kwargs))
    assert outcome.report.completed
    summary = outcome.report.reference_resolution
    resolved = 2 if source == "unique" else 1
    assert (summary.applicable, summary.resolved, summary.unresolved) == (3, resolved, 3 - resolved)
    assert sum(summary.by_class.values()) == summary.unresolved
    assert summary.unresolved_uuids == sum(summary.by_class_uuids.values()) == 3 - resolved


def test_owner_snapshot_is_explicit_runtime_only(tmp_path):
    root, config = tmp_path / "external", tmp_path / "config"
    root.mkdir()
    metadata._write_metadata_object(config, "Catalog", "Products", KNOWN)
    owner = scan_forms(config)
    owner.reference_types[UNKNOWN] = "CatalogRef.Forged"
    owner.reference_types[KNOWN] = "CatalogRef.Overwritten"
    config.rename(tmp_path / "moved")
    saved = tmp_path / "index.json"
    index = scan_forms(root, mode="external", owner_index=owner, save_to=saved)
    assert index.resolve_reference_type(KNOWN.upper()) == "CatalogRef.Products"
    assert index.resolve_reference_type(UNKNOWN) is None
    assert "Products" not in saved.read_text(encoding="utf-8")
    assert FormScanIndex.load(saved).resolve_reference_type(KNOWN) is None
    assert scan_forms(root, mode="external").resolve_reference_type(KNOWN) is None
    with pytest.raises(ValueError, match="owner_index"):
        scan_forms(root, owner_index=owner)
    with pytest.raises(ValueError, match="owner_index"):
        RunOptions(root, owner_index=owner)


def test_platform_collision_and_empty_identifier_are_not_owner_proofs(tmp_path):
    hidden, = PLATFORM_TYPES_WITHOUT_XDTO_NAME
    metadata._write_identity_block(
        tmp_path, "Catalog", "Unexpected", ["identity", PLATFORM, hidden, metadata.NULL_UUID],
    )
    metadata._write_identity_block(tmp_path, "Catalog", "Valid", ["identity", KNOWN, KNOWN, KNOWN.upper()])
    metadata._write_metadata_object(tmp_path, "InformationRegister", "Other", UNKNOWN)
    owner = scan_forms(tmp_path)
    assert owner.resolve_reference_type(PLATFORM) == "CatalogRef.Unexpected"
    index = scan_forms(tmp_path, mode="external", owner_index=owner)
    for key in (PLATFORM, hidden, metadata.NULL_UUID, UNKNOWN):
        assert index.resolve_reference_type(key) is None
    assert index.resolve_reference_type(KNOWN) == "CatalogRef.Valid"


def test_reject_unverifiable_indices(tmp_path):
    config = tmp_path / "config"
    metadata._write_metadata_object(config, "Catalog", "Products", KNOWN)
    metadata._write_metadata_object(config, "Document", "Other", KNOWN)
    owner = scan_forms(config)
    payload = owner.to_dict()
    payload["scan_warnings"] = []
    saved = tmp_path / "owner.json"
    saved.write_text(json.dumps(payload), encoding="utf-8")
    form = config / "Catalog" / "Products" / "CatalogForm" / "Main"
    form.mkdir(parents=True)
    (form / "CatalogForm.obj.bsl").write_text("// synthetic", encoding="utf-8")
    partial = scan_forms(config, max_forms=0)
    assert partial.reference_types[KNOWN] == "CatalogRef.Products"
    (config / "Enum" / "Incomplete").mkdir(parents=True)
    missing = scan_forms(config)
    metadata._write_identity_block(config, "Enum", "Incomplete", [])
    for unverified in (
        partial,
        missing,
        scan_forms(config),
        scan_forms(config, mode="external"),
        FormScanIndex.load(saved, root=config),
        FormScanIndex(reference_types=owner.reference_types),
    ):
        with pytest.raises(ValueError, match="owner_index"):
            scan_forms(tmp_path, mode="external", owner_index=unverified)
        with pytest.raises(ValueError, match="owner_index"):
            RunOptions(tmp_path, mode="external", owner_index=unverified)
