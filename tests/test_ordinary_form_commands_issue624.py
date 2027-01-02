"""Standard ordinary actions survive packing alongside BSL and automatic commands."""

import json
from base64 import b64decode
from io import BytesIO
from struct import pack

import pytest
from PIL import Image

from examples.ordinary_form_generator.generate import generate

ZERO_UUID = "00000000-0000-0000-0000-000000000000"
STANDARD_GUID = "fbe38877-b914-4fd5-8540-07dde06ba2e1"
MENU_GUID = "b78f2e80-ec68-11d4-9dcf-0050bae2bc79"
CLOSE = [6, 4294967295, ZERO_UUID, 142, [1, 99, MENU_GUID, 55, 1], 0, 1]


def _write_source(folder, controls):
    spec = {
        "version": 1, "title": "Commands", "size": [300, 240], "module": "case.bsl",
        "attributes": [{"name": "Data", "type": "valueTable"}],
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }
    source = folder / "case.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (folder / "case.bsl").write_text("Процедура Handle(Команда)\nКонецПроцедуры\n", encoding="utf-8")
    return source


def _panel(name, top, **fields):
    return {"name": name, "kind": "commandPanel", "rect": [4, top, 260, top + 23],
            "commands": [], **fields}


def test_standard_commands_and_auto_fill_survive_reextraction(tmp_path):
    source = _write_source(tmp_path, [
        _panel("Mixed", 4, commands=[
            {"name": "Run", "title": "", "handler": "Handle"},
            {"name": "Close", "title": "", "standardAction": CLOSE},
        ]),
        _panel("FormCommands", 29, autoFill=True, actionSource="form"),
        _panel("ForTable", 54, autoFill=True, actionSource={"control": "rows"}),
        _panel("Disabled", 79, actionSource=None),
        {"name": "Quit", "kind": "button", "rect": [4, 105, 80, 129], "standardAction": CLOSE},
        {"name": "Nested", "kind": "panel", "rect": [4, 132, 285, 230],
         "pages": [{"name": "Page", "title": "", "controls": [
             {"name": "Rows", "kind": "table", "attribute": "Data", "rect": [2, 2, 268, 80]},
         ]}]},
    ])
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm"
    recovered = json.loads((repeat / "Form.elem.json").read_bytes())["data"]
    mixed = recovered["Main/Mixed"]["raw"]
    table = mixed[2][1][7]
    assert table[4] == "2"
    assert table[5][4][1] == '"Handle"'
    payload = ["6", "4294967295", ZERO_UUID, "142", ["1", "99", MENU_GUID, "55", "1"], "0", "1"]
    assert table[6][3:] == [STANDARD_GUID, payload, "0"]
    menu = table[-1]
    assert menu[5:9:2] == [table[5][1], table[6][1]]
    assert menu[6][4] == menu[8][4] == ["1", "0"]
    assert mixed[4][2] == "0"

    rows_id = recovered["Main/Nested/Page/Rows"]["id"]
    for name, auto_fill, source_id in [
        ("FormCommands", "1", "0"),
        ("ForTable", "1", rows_id),
        ("Disabled", "0", "4294967295"),
    ]:
        raw = recovered[f"Main/{name}"]["raw"]
        assert raw[2][1][3] == auto_fill
        assert raw[2][1][7][4] == "0"
        assert raw[4][2] == source_id
    standalone = recovered["Main/Quit"]["raw"]
    assert standalone[2][1][2] == ["1", "0"]
    assert standalone[2][2] == ["1", ["0", STANDARD_GUID, payload]]


def test_auto_filled_menu_keeps_leading_commands_and_links_the_actions_group(tmp_path):
    source = _write_source(tmp_path, [
        _panel("Leading", 4, autoFill=True, leadingCommands=2, commands=[
            {"name": "Select", "title": "", "standardAction": CLOSE, "overrideTitle": False},
            {"kind": "separator", "name": "Divider"},
        ]),
        _panel("Extending", 30, autoFill=True, commands=[
            {"kind": "submenu", "name": "Group", "title": "", "autoMenu": "actions", "commands": [
                {"name": "Extra", "title": "Extra caption", "handler": "Handle"},
            ]},
        ]),
    ])
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    recovered = json.loads(repeat.read_bytes())["data"]
    leading, extending = (recovered[f"Main/{name}"]["raw"][2][1][7] for name in ("Leading", "Extending"))
    assert leading[-1][-1] == ["2", "0", ["0"]]
    assert leading[-1][6][5] == "0"
    parent, children = extending[-2:]
    row = parent[6]
    assert [row[index] for index in (3, 5, 8, 9, 13)] == ["0", "0", "99", "1", "0"]
    assert parent[-1] == ["0", "1", extending[1], row[7], ["1", extending[1], row[7], "0"]]
    assert extending[5][4][2] == children[2] == "55"
    assert children[3] == "1" and children[-1] == ["0", "0", ["0"]]
    assert [children[6][index] for index in (2, 5, 9, 13)] == ["1", "0", "0", "0"]
    assert extending[6][4][2][2][2][1] == '"Extra caption"'


def test_leading_commands_do_not_move_a_namespaced_child_menu(tmp_path):
    namespace = "357c6a54-357d-425d-a2bd-22f4f6e86c87"
    source = _write_source(tmp_path, [_panel("Mixed", 4, autoFill=True, leadingCommands=1, commands=[
        {"name": "Select", "title": "", "standardAction": CLOSE},
        {"kind": "submenu", "name": "Named", "title": "Named", "menuId": 4,
         "menuNamespace": namespace, "commands": [
             {"name": "Run", "title": "Run", "handler": "Handle"},
         ]},
    ])])
    artifact = generate(source, tmp_path / "out")
    data = json.loads((artifact.parent / "repeat/Form/MainForm/Form.elem.json").read_bytes())["data"]
    records = data["Main/Mixed"]["raw"][2][1][7]
    root, child = records[-2:]
    assert root[-1] == ["1", "0", ["0"]]
    assert child[1:3] == [namespace, "4"]
    assert child[-1] == ["-1", "0", ["0"]]


def test_command_panel_frame_flags_survive_reextraction_without_changing_actions(tmp_path):
    source = _write_source(tmp_path, [
        _panel(f"Bar{index}", 4 + 30 * index, **options, commands=[
            {"name": "Run", "title": "Run", "handler": "Handle"},
        ])
        for index, options in enumerate(({}, {"buttonFrameFlags": 4}, {"buttonFrameFlags": 5},
                                         {"buttonFrameFlags": 6}, {"buttonFrameFlags": 7}))
    ])
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    data = json.loads(repeat.read_bytes())["data"]
    states = [data[f"Main/Bar{index}"]["raw"][2][1] for index in range(5)]
    assert [state[0][11][3] for state in states] == ["7", "4", "5", "6", "7"]
    assert [state[4] for state in states] == ["2"] * 5
    assert all(state[7][5][4][1] == '"Handle"' for state in states)


def test_command_tooltip_is_independent_of_visible_text(tmp_path):
    source = _write_source(tmp_path, [_panel("Mixed", 4, commands=[
        {"name": "Text", "title": "Apply", "handler": "Handle", "tooltip": {"ru": "Применить настройки"}},
        {"name": "Empty", "title": "Clear", "handler": "Handle", "tooltip": ""},
        {"name": "Default", "title": "Help", "handler": "Handle"},
    ])])
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm"
    recovered = json.loads((repeat / "Form.elem.json").read_bytes())["data"]
    table = recovered["Main/Mixed"]["raw"][2][1][7]
    text, empty, default = table[5:8]
    assert [definition[5] for definition in (text, empty, default)] == ["2", "2", "0"]
    assert [definition[6] for definition in (text, empty, default)] == [
        ["1", "1", ['"ru"', '"Применить настройки"']], ["1", "0"], "0",
    ]
    assert [definition[-1] for definition in (text, empty, default)] == ["0", "0", "0"]
    menu = table[-1]
    assert [menu[index][4][2][1] for index in (6, 8, 10)] == ['"Apply"', '"Clear"', '"Help"']
    assert default[4][2][3] == menu[10][4]


def test_bsl_command_picture_and_tooltip_survive_inside_submenu(tmp_path):
    source = _write_source(tmp_path, [_panel("Menu", 4, commands=[
        {"kind": "submenu", "name": "More", "title": "More", "commands": [
            {"name": "Run", "title": "Run", "handler": "Handle", "tooltip": "Select an item",
             "picture": {"pictureId": "00000000-0000-4000-8000-000000000001"}},
        ]},
        {"name": "Image", "title": "Image", "handler": "Handle", "picture": {"standardId": -9}},
    ])])
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    records = json.loads(repeat.read_bytes())["data"]["Main/Menu"]["raw"][2][1][7]
    linked, built_in = records[6:8]
    assert linked[5:7] == ["3", ["1", "2", ['"en"', '"Select an item"'], ['"ru"', '"Select an item"']]]
    assert linked[7][:3] == ["4", "1", ["0", "00000000-0000-4000-8000-000000000001"]]
    assert built_in[5] == "1"
    assert built_in[6][:3] == ["4", "1", ["-9"]]
    assert linked[-1] == built_in[-1] == "0"


def test_nested_bsl_command_preserves_embedded_ico(tmp_path):
    png = b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/iZk9HQAAAABJRU5ErkJggg=="
    )
    header = pack("<HHH", 0, 1, 1)
    directory = pack("<BBBBHHII", 1, 1, 0, 0, 1, 32, len(png), 22)
    ico = header + directory + png
    (tmp_path / "asset.ico").write_bytes(ico)
    source = _write_source(tmp_path, [_panel("Menu", 4, commands=[
        {"kind": "submenu", "name": "More", "title": "More", "commands": [
            {"name": "Run", "title": "Run", "handler": "Handle", "picture": {"file": "asset.ico"}},
        ]},
    ])])
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    records = json.loads(repeat.read_bytes())["data"]["Main/Menu"]["raw"][2][1][7]
    action = records[6]
    assert action[4][1] == '"Handle"'
    assert action[5] == "1"
    embedded = b64decode(action[6][7][0][0].removeprefix("#base64:"))
    with Image.open(BytesIO(embedded)) as rendered, Image.open(BytesIO(ico)) as original:
        assert rendered.format == "PNG"
        assert rendered.convert("RGBA").tobytes() == original.convert("RGBA").tobytes()


def test_secondary_command_panel_keeps_its_own_traversal_flag(tmp_path):
    source = _write_source(tmp_path, [
        _panel("Primary", 4, autoFill=True),
        _panel("Secondary", 30, autoFill=True, secondary=True),
    ])
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat/Form/MainForm"
    recovered = json.loads((repeat / "Form.elem.json").read_bytes())["data"]
    primary, secondary = (recovered[f"Main/{name}"]["raw"][2][1] for name in ("Primary", "Secondary"))
    assert primary[3:7] == ["1", "2", "0", "1"]
    assert secondary[3:7] == ["1", "2", "1", "1"]


@pytest.mark.parametrize(("control", "error"), [
    (_panel("NoAction", 4, commands=[{"name": "Close", "title": ""}]), "exactly one"),
    (_panel("TwoActions", 4, commands=[
        {"name": "Close", "title": "", "handler": "Handle", "standardAction": CLOSE},
    ]), "exactly one"),
    (_panel("StandardTooltip", 4, commands=[
        {"name": "Close", "title": "", "standardAction": CLOSE, "tooltip": "Exit"},
    ]), "requires a BSL handler"),
    (_panel("StandardPicture", 4, commands=[
        {"name": "Close", "title": "", "standardAction": CLOSE, "picture": {"standardId": -9}},
    ]), "picture: requires a BSL handler"),
    (_panel("BadSource", 4, autoFill=True, actionSource={"control": "Absent"}), "named table"),
    (_panel("BadAuto", 4, autoFill=1), "expected a boolean"),
    (_panel("PrefixTooLong", 4, autoFill=True, leadingCommands=1), "leadingCommands: expected"),
    (_panel("WithoutAutoFill", 4, commands=[
        {"kind": "submenu", "name": "More", "title": "", "autoMenu": "actions", "commands": []},
    ]), "requires an automatically filled command panel"),
    (_panel("AutoMenuWithID", 4, autoFill=True, commands=[
        {"kind": "submenu", "name": "More", "title": "", "autoMenu": "actions", "menuId": 6, "commands": []},
    ]), "cannot specify a separate menu ID"),
    (_panel("BadFrame", 4, buttonFrameFlags=3), "buttonFrameFlags: expected 4, 5, 6 or 7"),
    (_panel("BadSecondary", 4, secondary=1), "secondary: expected true or false"),
    ({"name": "Invalid", "kind": "button", "rect": [4, 4, 80, 29],
      "standardAction": [6, True, *CLOSE[2:]]}, "32-bit integer"),
    ({"name": "Both", "kind": "button", "rect": [4, 4, 80, 29],
      "standardAction": CLOSE, "events": {"onClick": "Handle"}}, "conflicts"),
])
def test_invalid_command_declarations_fail_before_build(tmp_path, control, error):
    source = _write_source(tmp_path, [control])
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()
