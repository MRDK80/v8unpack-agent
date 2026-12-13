"""Page and command captions retain explicit language keys after packing."""

import json

import pytest

from examples.ordinary_form_generator.description import load_description
from examples.ordinary_form_generator.generate import generate

ZERO = "00000000-0000-0000-0000-000000000000"
MENU = "b78f2e80-ec68-11d4-9dcf-0050bae2bc79"
CLOSE = [6, 4294967295, ZERO, 142, [1, 99, MENU, 55, 1], 0, 1]


def _source(folder, titles, commands=()):
    source = folder / "form.json"
    pages = [{"name": f"Page{index}", "title": title, "controls": []} for index, title in enumerate(titles)]
    if commands:
        pages[0]["controls"].append({
            "kind": "commandPanel", "name": "Actions", "rect": [0, 0, 185, 35], "commands": list(commands),
        })
    source.write_text(json.dumps({
        "version": 1, "title": "Caption localization", "size": [200, 125],
        "attributes": [], "pages": pages, "module": "form.bsl",
    }, ensure_ascii=False), encoding="utf-8")
    (folder / "form.bsl").write_text("Procedure Handle(Item)\nEndProcedure\n", encoding="utf-8")
    return source


def test_page_localizations_keep_order_and_legacy_behavior(tmp_path):
    source = _source(tmp_path, (
        {"ru_RU": 'Регион "Россия"'}, {"ru": "Русский", "en": "English"},
        {"ru": ""}, "Legacy", "",
    ))
    artifact = generate(source, tmp_path / "out")
    elements = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    actual = [elements[f"Page{i}"]["raw"][1] for i in range(5)]
    assert actual == [
        ["1", "1", ['"ru_RU"', '"Регион ""Россия"""']],
        ["1", "2", ['"ru"', '"Русский"'], ['"en"', '"English"']],
        ["1", "1", ['"ru"', '""']],
        ["1", "2", ['"en"', '"Legacy"'], ['"ru"', '"Legacy"']],
        ["1", "0"],
    ]


def test_command_localization_preserves_standard_and_bsl_actions(tmp_path):
    source = _source(tmp_path, ("Menu",), [
        {"name": "Run", "title": {"ru_RU": "Регион", "ru": "Русский"}, "handler": "Handle", "display": "text"},
        {"name": "Close", "title": {"#": "Close"}, "standardAction": CLOSE},
    ])
    artifact = generate(source, tmp_path / "out")
    elements = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    definitions = elements["Page0/Actions"]["raw"][2][1][7]
    menu = definitions[-1]
    command_caption = ["1", "2", ['"ru_RU"', '"Регион"'], ['"ru"', '"Русский"']]
    assert menu[6][4] == command_caption and menu[6][10] == "1"
    assert menu[8][4] == ["1", "1", ['"#"', '"Close"']] and menu[8][10] == "0"
    assert definitions[5][4][1] == '"Handle"'
    assert definitions[5][4][2][2] == command_caption
    assert definitions[6][4][3] == "142"
    assert menu[5] == definitions[5][1] and menu[7] == definitions[6][1]


@pytest.mark.parametrize("title", [{"": "No language"}, {"ru": None}, {"ru": "Invalid\0"}])
def test_localization_validation_reports_caption_path(tmp_path, title):
    path = _source(tmp_path, (title,))
    with pytest.raises(ValueError, match=r"description.pages\[0\]\.title"):
        load_description(path)
