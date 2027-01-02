"""Preserve the observed extended BSL action slots in ordinary command panels."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(tmp_path, command):
    source = tmp_path / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Sample", "size": [180, 90], "module": "module.bsl",
        "attributes": [], "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "commandPanel", "name": "Bar", "rect": [4, 4, 175, 30],
             "commands": [command]},
        ]}],
    }), encoding="utf-8")
    (tmp_path / "module.bsl").write_text("Процедура Follow(Кнопка)\nКонецПроцедуры\n", encoding="utf-8")
    return source


def _action(tmp_path, command):
    artifact = generate(_source(tmp_path, command), tmp_path / "out")
    extracted = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    section = extracted["Main/Bar"]["raw"][2][1][7]
    return section[5]


@pytest.mark.parametrize(("flags", "options", "auxiliary", "trailer"), [
    (8, {}, [0, 116, 0], 1),
    (9, {"picture": {"standardId": -9}}, [0, 113, 0], 2),
    (11, {"tooltip": {"ru": "Подсказка"}, "picture": {"standardId": -9}}, [0, 70, 8], 1),
    (14, {"captionRecords": [{"ru": "Первая"}, {"ru": "Вторая"}]}, [0, 116, 0], 1),
    (15, {"captionRecords": [{"ru": "Первая"}, {"ru": "Вторая"}],
          "picture": {"standardId": -9}}, [0, 122, 0], 1),
])
def test_observed_flag_combinations_roundtrip(tmp_path, flags, options, auxiliary, trailer):
    command = {"name": "Run", "title": "Run", "handler": "Follow"}
    extension = {"auxiliary": auxiliary, "trailer": trailer}
    if "captionRecords" in options:
        extension["captionRecords"] = options["captionRecords"]
    command.update({key: value for key, value in options.items() if key != "captionRecords"})
    command["bslActionExtension"] = extension
    action = _action(tmp_path, command)
    assert action[0] == "7"
    assert action[5] == str(flags)
    assert action[-2:] == [[str(value) for value in auxiliary], str(trailer)]
    assert len(action) == 7 + int(bool(flags & 2)) + int(bool(flags & 4)) + int(bool(flags & 1)) + 1
    if flags & 4:
        assert action[6:8] == [["1", "1", ['"ru"', '"Первая"']],
                               ["1", "1", ['"ru"', '"Вторая"']]]


def test_legacy_action_keeps_zero_flag_and_trailer(tmp_path):
    action = _action(tmp_path, {"name": "Run", "title": "Run", "handler": "Follow"})
    assert action[5:] == ["0", "0"]


@pytest.mark.parametrize(("extension", "error"), [
    ({"auxiliary": [1, 2, 3], "trailer": 1}, "auxiliary"),
    ({"auxiliary": [0, True, 3], "trailer": 1}, "auxiliary"),
    ({"auxiliary": [0, -1, 3], "trailer": 1}, "auxiliary"),
    ({"auxiliary": [0, 4294967296, 3], "trailer": 1}, "auxiliary"),
    ({"auxiliary": [0, 2], "trailer": 1}, "auxiliary"),
    ({"auxiliary": [0, 2, 3]}, "trailer"),
    ({"auxiliary": [0, 2, 3], "trailer": 3}, "trailer"),
    ({"auxiliary": [0, 2, 3], "trailer": 1, "captionRecords": ["one"]}, "captionRecords"),
    ({"auxiliary": [0, 2, 3], "trailer": 1, "unknown": 4}, "unknown"),
])
def test_unverified_extension_shapes_fail_before_build(tmp_path, extension, error):
    command = {"name": "Run", "title": "Run", "handler": "Follow",
               "bslActionExtension": extension}
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, command), tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_caption_records_conflict_with_tooltip(tmp_path):
    command = {"name": "Run", "title": "Run", "handler": "Follow", "tooltip": "Tip",
               "bslActionExtension": {"captionRecords": ["one", "two"],
                                      "auxiliary": [0, 2, 3], "trailer": 1}}
    with pytest.raises(ValueError, match="conflicts with tooltip"):
        generate(_source(tmp_path, command), tmp_path / "out")


def test_extension_requires_bsl_handler(tmp_path):
    command = {"name": "Run", "title": "Run", "standardAction": [6, 4294967295,
               "00000000-0000-0000-0000-000000000000", 142,
               [1, 99, "b78f2e80-ec68-11d4-9dcf-0050bae2bc79", 55, 1], 0, 1],
               "bslActionExtension": {"auxiliary": [0, 2, 3], "trailer": 1}}
    with pytest.raises(ValueError, match="requires a BSL handler"):
        generate(_source(tmp_path, command), tmp_path / "out")


def test_extension_does_not_change_subsequent_command_diagnostics(tmp_path):
    commands = [
        {"name": "First", "title": "First", "handler": "Follow",
         "bslActionExtension": {"auxiliary": [0, 122, 0], "trailer": 1}},
        {"name": "Second", "title": "Second", "handler": "Follow", "display": "unknown"},
    ]
    source = _source(tmp_path, commands[0])
    description = json.loads(source.read_text(encoding="utf-8"))
    description["pages"][0]["controls"][0]["commands"] = commands
    source.write_text(json.dumps(description), encoding="utf-8")
    with pytest.raises(ValueError, match=r"commands\[1\]\.display: expected"):
        generate(source, tmp_path / "out")
