"""Ошибки входа и записи при добавлении кнопки (#947)."""
import json

import pytest
import test_ordinary_form_data as forms

from v8unpack_agent.ordinary_form_cli import main

extraction = forms.extraction
button_data = forms.button_data


@pytest.fixture
def button_command(tmp_path, button_data):
    bundle = tmp_path / "capture.json"
    bundle.write_text(json.dumps(button_data), encoding="utf-8")
    body = tmp_path / "body.bsl"
    output = tmp_path / "edited"
    args = [
        "add-ordinary-form-button", str(bundle), str(output), "--prototype", "Main/Action",
        "--name", "NewButton", "--caption", "Check", "--handler", "OnCheck",
        "--handler-body", str(body), "--vertical-offset", "-30",
    ]
    return args, body, output


@pytest.mark.parametrize("content", [None, b"\xff"], ids=["missing", "invalid_utf8"])
def test_unreadable_body_is_an_input_error(button_command, content, capsys):
    args, body, output = button_command
    if content is not None:
        body.write_bytes(content)
    assert main(args) == 2
    assert capsys.readouterr() == ("", "Could not read --handler-body as UTF-8.\n")
    assert not output.exists()


@pytest.mark.parametrize("existing", [True, False], ids=["already_exists", "missing_parent"])
def test_destination_errors_keep_write_code(button_command, existing, capsys):
    args, body, output = button_command
    body.write_bytes(b"// test")
    if existing:
        output.mkdir()
        (output / "keep").write_bytes(b"original")
    else:
        output = output / "child"
        args[2] = str(output)
    assert main(args) == 5
    assert capsys.readouterr() == ("", "Could not write ordinary form files. Destination must be new.\n")
    if existing:
        assert {p.name: p.read_bytes() for p in output.iterdir()} == {"keep": b"original"}
    else:
        assert not output.parent.exists()


def test_utf8_bom_is_not_embedded_in_module(button_command, capsys):
    args, body, output = button_command
    statement = '    Сообщить("Проверка");'
    body.write_bytes(statement.encode("utf-8-sig"))
    assert main(args) == 0
    assert capsys.readouterr() == ("", "")
    module = (output / "Form.obj.bsl").read_text(encoding="utf-8")
    assert f"Процедура OnCheck(Кнопка)\n{statement}\nКонецПроцедуры" in module
