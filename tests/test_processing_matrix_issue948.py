"""Приоритет причин и группировка результатов в полном post-run отчёте."""
import json

import pytest

from v8unpack_agent import cli


def make_export(root):
    for name in ("Dynamic", "Broken", "Scan", "NoCode"):
        folder = root / "DataProcessor" / "Example" / "Form" / name
        folder.mkdir(parents=True)
        if name != "NoCode":
            (folder / "Form.obj.bsl").write_bytes(b"Procedure Build()\nExecute(Text);\nEndProcedure")
        if name in ("NoCode", "Dynamic"):
            (folder / "Form.json").write_bytes(b"{}")
        (folder / "Form.elem.json").write_bytes(
            b"{" if name == "Broken" else b'{"elements":[{"name":"Field","type":"InputField"}]}'
        )
    common = root / "CommonModule" / "Shared"
    common.mkdir(parents=True)
    (common / "CommonModule.obj.bsl").write_bytes(b"// ok")
    module = root / "Constant" / "Broken"
    module.mkdir(parents=True)
    (module / "Constant.obj.bsl").write_bytes(b"\xff\xfe\xfa")
    template = root / "Report" / "A" / "Template" / "T"
    template.mkdir(parents=True)
    (template / "Template.bin").write_bytes(b"\xef\xbb\xbf<Schema><dataSet/></Schema>")


@pytest.mark.parametrize("representation", ["legacy", "framed"])
@pytest.mark.parametrize("extra", [True, False])
@pytest.mark.parametrize("dynamic", [True, False])
def test_pipeline_matrix(tmp_path, capsys, representation, extra, dynamic):
    root, target = tmp_path / "source", tmp_path / "post.json"
    make_export(root)
    flags = (["--include-module-index", "--module-group", "value-managers"]
             if extra else ["--skip-common-modules", "--skip-skd"])
    if dynamic:
        flags.append("--dynamic-analysis")
    prefix = "DataProcessor/Example/Form/"
    expected = [
        ("form", prefix + "Broken", "partial", "parse_elem", "elem_index_unavailable"),
        ("form", prefix + "Dynamic", "partial", "dynamic_analysis", "dynamic_analysis_incomplete")
        if dynamic else ("form", prefix + "Dynamic", "complete", None, None),
        ("form", prefix + "NoCode", "partial", "dynamic_analysis", "dynamic_analysis_unavailable")
        if dynamic else ("form", prefix + "NoCode", "complete", None, None),
        ("form", prefix + "Scan", "partial", "scan", "scan_warning_unclassified"),
    ]
    if extra:
        expected.insert(0, ("common_module", "CommonModule/Shared/CommonModule.obj.bsl", "complete", None, None))
        expected += [
            ("module_value_manager", "Constant/Broken/Constant.obj.bsl", "failed", "modules", "read_error"),
            ("skd_artifact", "skd_artifact_001", "excluded", "skd", "schema_without_query"),
        ]
    for _ in range(2):
        rc = cli.main([str(root), "--report-path", str(target), "--json", "--representation", representation, *flags])
        envelope = json.loads(capsys.readouterr().out)
        report = json.loads(target.read_bytes())
        assert rc == envelope["exit_code"] == 3
        assert report["run"]["completed"] == envelope["data"]["completed"] is True
        assert [
            (r["object_kind"], r["object"], r["status"], r.get("stage"), r.get("reason_code"))
            for r in report["objects"]
        ] == expected
        summary = report["summary"]
        assert summary["discovered"] == len(expected)
        assert ("modules" in summary) == extra
        assert ("dynamic_analysis" in summary) == dynamic
        counts = {
            "found": 6 if extra else 4,
            "complete": int(extra) + (0 if dynamic else 2),
            "partial": 4 if dynamic else 2,
            "failed": int(extra),
            "excluded": int(extra),
        }
        assert {k: summary[k] for k in counts} == envelope["data"]["summary"] == counts
