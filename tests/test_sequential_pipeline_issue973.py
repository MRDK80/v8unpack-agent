"""Стабильный сценарий CI. Время и RSS здесь не служат порогами."""

import os

from scripts.profile_pipeline_issue968 import measure


def test_repeated_pipeline(tmp_path):
    root = tmp_path / "export"
    for name in ("Z", "A"):
        folder = root / "CommonForm" / name
        folder.mkdir(parents=True)
        module = folder / "CommonForm.obj.bsl"
        module.write_bytes(b"// abc\r\n")
        os.utime(module, (1_600_000_000, 1_600_000_000))
        (folder / "CommonForm.json").write_bytes(b"{}")
        (folder / "CommonForm.elem.json").write_bytes(
            b'{"tree":[{"name":"Field","type":"InputField"}]}' if name == "A" else b"{invalid"
        )
    first = measure(root)
    second = measure(root)
    assert first["forms"] == 2
    assert first["digests"] == second["digests"]
    assert first["operations"] == second["operations"]
    assert first["prompt_chars"] == second["prompt_chars"]
    # Снимок 9079439. Порядок A, Z, код причины повреждённой формы и все
    # поля отчёта, кроме двух временных меток, входят в контрольную сумму.
    assert first["digests"]["report"] == "c036263aa898ab2fbbd48ad3d0df239ecb581cfa8679e1bf5e43986d36f83681"
    assert first["summary"]["complete"] == first["summary"]["partial"] == 1
    assert first["operations"] == {
        "pipeline.parse": 2, "pipeline.bsl": 5, "pipeline.elem": 3,
        "drift.parse": 2, "drift.bsl": 3, "drift.elem": 2,
    }
