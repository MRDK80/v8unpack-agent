"""Exercise both installed console scripts on synthetic forms."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import sysconfig
from pathlib import Path
from tempfile import TemporaryDirectory


def _restore_form(root: Path, editor: Path, env: dict[str, str]) -> None:
    module = "// Тест\r\n"
    capture = {
        "schema_version": "ordinary-form/1",
        "owner_kind": "epf",
        "owner_uuid": "1071d08d-a9c9-4e2e-a01d-853560cda419",
        "form_dir": "Form/Main",
        "stem": "Form",
        "metadata": {
            "Тип формы": "0", "Версия элементов формы": "0-27", "code_info_obj": 1,
            "header": [["header"]], "form": [[["layout"]]],
        },
        "identity": {"uuid": "ba5641c6-e3bd-4945-b092-25d0b620dff9"},
        "elements": {
            "tree": [{"name": "Action", "type": "Button"}],
            "data": {"Action": {"raw": ["node"], "id": "1"}},
            "props": [], "params": [], "commands": [],
        },
        "module": module,
    }
    (root / "capture.json").write_text(json.dumps(capture), encoding="utf-8")
    subprocess.run(
        [editor, "restore-ordinary-form", "capture.json", "restored"],
        cwd=root, env=env, check=True,
    )
    restored = root / "restored"
    sources = {"Form.json": "metadata", "Form.id.json": "identity", "Form.elem.json": "elements"}
    assert {path.name for path in restored.iterdir()} == {*sources, "Form.obj.bsl"}
    for filename, field in sources.items():
        assert json.loads((restored / filename).read_bytes()) == capture[field], filename
    assert (restored / "Form.obj.bsl").read_bytes() == module.encode("utf-8")
    print("ordinary form restore smoke passed")


def main() -> None:
    with TemporaryDirectory(prefix="v8unpack-release-smoke-") as directory:
        root = Path(directory).resolve()
        if root.is_relative_to(Path(__file__).resolve().parents[1]):
            raise RuntimeError("Set the temporary directory outside the checkout for install smoke")
        # Use the current interpreter's launchers, without a checkout on PYTHONPATH.
        env = os.environ.copy()
        env.pop("PYTHONPATH", None)
        scripts = Path(sysconfig.get_path("scripts"))
        suffix = ".exe" if os.name == "nt" else ""
        runner = scripts / f"v8unpack-agent-run{suffix}"
        editor = scripts / f"v8unpack-agent{suffix}"
        for command in (runner, editor):
            subprocess.run([command, "--help"], cwd=root, env=env, check=True, stdout=subprocess.PIPE)
        _restore_form(root, editor, env)

        form = root / "export" / "Catalog" / "SampleObject" / "ItemForm" / "Variant1"
        form.mkdir(parents=True)
        (form / "ItemForm.obj.bsl").write_bytes(
            "\ufeff// SOURCE TEXT\n## BSL\nПроцедура Тест()\n"
            '    Сообщить("a\u200bb");\nКонецПроцедуры\n'.encode("utf-8")
        )
        reports = []
        prompt_sizes = []
        for representation in ("legacy", "framed"):
            report_path = root / f"{representation}.json"
            result = subprocess.run(
                [
                    sys.executable, "-m", "v8unpack_agent.cli", "export", "--json",
                    "--report-path", str(report_path), "--representation", representation,
                ],
                cwd=root,
                env=env,
                capture_output=True,
                check=False,
            )
            # This fixture supplies BSL without an element index.
            assert result.returncode == 3, (result.stdout, result.stderr)
            envelope = json.loads(result.stdout)
            assert envelope["data"]["report"]["written"]
            prompt_sizes.append(envelope["data"]["prompt_chars"])
            report = json.loads(report_path.read_text(encoding="utf-8"))
            assert report["schema_version"] == 2
            assert report["summary"]["partial"] == 1
            assert report["objects"][0]["reason_code"] == "elem_index_unavailable"
            del report["run"]["started_at"]
            del report["run"]["finished_at"]
            reports.append(report)
        assert reports[0] == reports[1]
        assert 0 < prompt_sizes[0] < prompt_sizes[1], prompt_sizes
        print("legacy and framed smoke passed")


if __name__ == "__main__":
    main()
