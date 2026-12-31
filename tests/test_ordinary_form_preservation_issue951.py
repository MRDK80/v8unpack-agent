"""Полная сверка пакета до и после записи правок 0-27 (#951)."""
import json
from copy import deepcopy

import pytest
import test_ordinary_form_data as forms

from v8unpack_agent.ordinary_form_cli import main
from v8unpack_agent.ordinary_form_data import (
    OrdinaryFormDataError,
    capture_ordinary_form,
)
from v8unpack_agent.ordinary_form_edits import (
    add_ordinary_form_button,
    remove_ordinary_form_menu_item,
)
from v8unpack_agent.ordinary_form_restore import restore_ordinary_form

extraction = forms.extraction
button_data = forms.button_data


def _item(name):
    return ["8", f'"{name}"', "0", "1", ["caption"], "1"] + ["0"] * 10


@pytest.fixture
def package(button_data):
    elements = button_data["elements"]
    elements["tree"].append({"name": "Panel", "type": "CommandPanel", "page": "Main"})
    menu = [
        "5", "b78f2e80-ec68-11d4-9dcf-0050bae2bc79", "4", "0", "3",
        "first", _item("First"), "second", _item("Remove"), "last", _item("Last"), ["tail"],
    ]
    table = ["5", "table", "7", "1", "3", ["First"], ["Shared"], ["Shared"], "1", menu]
    elements["data"]["Main/Panel"] = {
        "id": "7", "raw": [
            "e69bf21d-97b2-4f37-86db-675aea9ec2cb", "7",
            ["2", [[], "9", "2", "0", "2", "0", "1", table]], [], [], [],
        ],
    }
    elements["commands"] = [["first", "First"], ["second", "Shared"], ["last", "Shared"]]
    elements["props"] = [["preserve"]]
    elements["params"] = [["unchanged"]]
    button_data["module"] += "Procedure Shared(Button)\r\nEndProcedure\r\n"
    return button_data


def _add(data, handler="OnCheck"):
    return add_ordinary_form_button(
        data, prototype="Main/Action", name="Run", caption="Verify",
        handler=handler, handler_body="    Return;", vertical_offset=-30,
    )


def _expected_button(data):
    # Только новая запись, корневой узел и конец модуля.
    elements = data["elements"]
    elements["tree"].append({"name": "Run", "type": "Button", "page": "Main"})
    record = deepcopy(elements["data"]["Main/Action"])
    raw = record["raw"]
    record["id"] = raw[1] = "8"
    raw[4][1] = '"Run"'
    raw[2][1][2][2][1] = '"Verify"'
    raw[3][2], raw[3][4] = "20", "45"
    raw[3][6][1][3] = raw[3][7][1][3] = "-52"
    raw[2][2] = ["1", ["0", "e1692cc2-605b-4535-84dd-28440238746c", [
        "3", '"OnCheck"', ["1", '""', ["1", "0"], ["1", "0"], ["1", "0"],
                          ["3", "0", ["0"], '""', "-1", "-1", "1", "0"], ["0", "0", "0"]],
    ]]]
    elements["data"]["Main/Run"] = record
    data["module"] += "\r\n\r\nПроцедура OnCheck(Кнопка)\r\n    Return;\r\nКонецПроцедуры\r\n"


@pytest.mark.parametrize("operations", [("add",), ("remove",), ("add", "remove"), ("remove", "add")])
def test_exact_changes_after_each_restore(package, tmp_path, operations):
    original = deepcopy(package)
    expected = deepcopy(package)
    current = package
    for operation in operations:
        previous = deepcopy(current)
        if operation == "add":
            edited = _add(current)
            _expected_button(expected)
        else:
            edited = remove_ordinary_form_menu_item(current, panel="Main/Panel", name="Remove")
            menu = expected["elements"]["data"]["Main/Panel"]["raw"][2][1][7][-1]
            # Исчезает только пара показа второго пункта, таблица команд остаётся.
            menu[4:] = ["2", "first", _item("First"), "last", _item("Last"), ["tail"]]
        assert current == previous and edited == expected
        root = tmp_path / operation
        (root / "Form").mkdir(parents=True)
        (root / "ExternalDataProcessor.json").write_bytes(
            (tmp_path / "ExternalDataProcessor.json").read_bytes()
        )
        folder = root / "Form" / "Main"
        restore_ordinary_form(edited, folder)
        assert edited == expected
        assert (folder / "Form.obj.bsl").read_bytes() == expected["module"].encode("utf-8")
        current = capture_ordinary_form(root, "Form/Main")
        assert current == expected
    assert package == original


@pytest.mark.parametrize("operation", ["add", "remove"])
def test_failed_edit_preserves_source_and_does_not_publish(package, tmp_path, operation):
    before = deepcopy(package)
    bundle, output = tmp_path / "package.json", tmp_path / "out"
    source = json.dumps(package).encode("utf-8")
    bundle.write_bytes(source)
    if operation == "add":
        with pytest.raises(OrdinaryFormDataError, match="handler"):
            _add(package, "Shared")
        body = tmp_path / "body.bsl"
        body.write_bytes(b"    Return;")
        args = ["add-ordinary-form-button", str(bundle), str(output), "--prototype", "Main/Action",
                "--name", "Run", "--caption", "Verify", "--handler", "Shared",
                "--handler-body", str(body), "--vertical-offset", "-30"]
    else:
        with pytest.raises(OrdinaryFormDataError, match="actionable"):
            remove_ordinary_form_menu_item(package, panel="Main/Panel", name="Absent")
        args = ["remove-ordinary-form-menu-item", str(bundle), str(output), "--panel", "Main/Panel",
                "--name", "Absent"]
    assert main(args) == 2
    assert package == before and bundle.read_bytes() == source
    assert not output.exists()
