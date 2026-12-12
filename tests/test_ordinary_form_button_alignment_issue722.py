"""Round-trip ordinary command panel alignment independently of its actions."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, settings):
    commands = [{"name": "Run", "title": "Run", "handler": "RunCommand"}]
    controls = [
        {"kind": "commandPanel", "name": f"Bar{index}", "rect": [4, 25 * index, 158, 25 * index + 20],
         "autoFill": True, "commands": commands, **options}
        for index, options in enumerate(settings)
    ]
    doc = {
        "version": 1, "title": "Sample", "size": [165, 115], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": controls}],
    }
    source = tmp_path / "description.json"
    source.write_text(json.dumps(doc), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("Процедура RunCommand()\nКонецПроцедуры\n", encoding="utf-8")
    return source


def test_command_panel_alignment_preserves_actions_and_flags(tmp_path):
    source = _source(tmp_path, [{"buttonAlignment": item} for item in ("left", "center", "right")] + [{}])
    artifact = generate(source, tmp_path / "out")
    elements = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(elements.read_bytes())["data"]
    bars = [data[f"Main/Bar{index}"]["raw"] for index in range(4)]
    properties = [bar[2][1] for bar in bars]
    assert [bar[4][2] for bar in bars] == ["0"] * 4
    assert [item[3:7] for item in properties] == [
        ["1", "0", "0", "1"],
        ["1", "1", "0", "1"],
        ["1", "2", "0", "1"],
        ["1", "2", "0", "1"],
    ]
    for item in properties:
        actions = item[7]
        assert actions[4] == "1"
        assert actions[5][4][1] == '"RunCommand"'


@pytest.mark.parametrize("value", ["justify", 0, None, []])
def test_command_panel_rejects_unknown_alignment(tmp_path, value):
    with pytest.raises(ValueError, match="buttonAlignment: expected left, center or right"):
        generate(_source(tmp_path, [{"buttonAlignment": value}]), tmp_path / "out")
    assert not (tmp_path / "out").exists()
