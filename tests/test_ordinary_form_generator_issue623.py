"""Preserve an absent form caption across an EPF build and extraction."""

import json
from pathlib import Path

from examples.ordinary_form_generator.generate import generate


def test_absent_form_caption_round_trip(tmp_path: Path) -> None:
    example = Path(__file__).resolve().parents[1] / "examples" / "ordinary_form_generator"
    description = json.loads((example / "contract.json").read_text(encoding="utf-8"))
    description["title"] = ""
    source = tmp_path / "contract.json"
    source.write_text(json.dumps(description), encoding="utf-8")
    (tmp_path / "contract.bsl").write_bytes((example / "contract.bsl").read_bytes())

    artifact = generate(source, tmp_path / "build")
    recovered = artifact.parent / "repeat" / "Form" / "MainForm" / "Form.json"
    layout = json.loads(recovered.read_text(encoding="utf-8-sig"))["form"][0][0]
    assert layout[1][1][0] == ["1", "0"]
