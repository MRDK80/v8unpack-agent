"""Матрица переходов для форм конфигурации, EPF и ERF."""
import json
import os
from dataclasses import asdict
from datetime import datetime

import pytest

from v8unpack_agent.drift_checker import DriftReport, check_drift
from v8unpack_agent.scan_forms import scan_forms


@pytest.mark.parametrize(("mode", "directory", "key"), [
    ("config", "Catalog/A/CatalogForm/F", "Catalog/A/CatalogForm/F"),
    ("config", "CommonForm/F", "CommonForm//CommonForm/F"),
    ("external", "A.epf/Form/F", "ExternalDataProcessor/A.epf/Form/F"),
    ("external", "A.erf/ReportForm/F", "ExternalReport/A.erf/ReportForm/F"),
])
@pytest.mark.parametrize(("initial", "action", "signals"), [
    ("both", "none", ()),
    ("layout", "none", ()),
    ("module", "none", ()),
    ("both", "code", ("modified",)),
    ("both", "edit", ("structure_modified",)),
    ("both", "cosmetic", ()),
    ("both", "both", ("modified", "structure_modified")),
    ("both", "drop-code", ("removed", "stale_extractions")),
    ("both", "drop-layout", ("structure_modified",)),
    ("both", "drop-all", ("removed", "stale_extractions", "structure_modified")),
    ("layout", "add-code", ("added",)),
    ("layout", "edit", ("structure_modified",)),
    ("layout", "drop-layout", ("structure_modified",)),
    ("module", "add-layout", ("structure_modified",)),
    ("legacy", "none", ()),
    ("legacy", "edit", ()),
    ("legacy", "touch", ("modified",)),
])
def test_transition(tmp_path, mode, directory, key, initial, action, signals):
    root, index = tmp_path / "source", tmp_path / "forms.json"
    folder = root / directory
    folder.mkdir(parents=True)
    bsl = folder / (folder.parent.name + ".obj.bsl")
    layout = folder / (folder.parent.name + ".elem.json")
    if initial != "layout":
        bsl.write_bytes(b"// original")
    if initial != "module":
        layout.write_bytes(b'{"elements":[{"name":"Field","guid":"1"}]}')
    data = scan_forms(root, mode=mode).to_dict()
    row, = data["forms"]
    if initial == "legacy":
        del data["schema_version"], row["bsl_sha256"], row["elem_sha256"], row["elem_json_path"]
        row["bsl_path"] = str(bsl)
    index.write_text(json.dumps(data), encoding="utf-8")

    if action in ("code", "both", "touch"):
        t = bsl.stat().st_mtime_ns
        if action == "touch":
            t += 3_000_000_000
        else:
            bsl.write_bytes(b"// modified")
        os.utime(bsl, ns=(t, t))
    if action in ("edit", "both", "add-layout"):
        layout.write_bytes(b'{"elements":[{"name":"New"}]}')
    if action == "cosmetic":
        layout.write_bytes(b'{"elements":[{"guid":"2","name":"Field"}]}')
    if action == "add-code":
        bsl.write_bytes(b"// new")
    if action in ("drop-code", "drop-all"):
        bsl.unlink()
    if action in ("drop-layout", "drop-all"):
        layout.unlink()

    actual = asdict(check_drift(root, index, mode=mode))
    assert datetime.fromisoformat(actual["checked_at"]).tzinfo
    expected = asdict(DriftReport(has_drift=bool(signals), checked_at=actual["checked_at"]))
    for field in signals:
        expected[field] = [key]
    assert actual == expected
