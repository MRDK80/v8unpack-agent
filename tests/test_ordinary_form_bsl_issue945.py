"""Имена обработчиков определяются по объявлениям, без запуска BSL (#945)."""
from copy import deepcopy

import pytest
import test_ordinary_form_data as forms

from v8unpack_agent.ordinary_form_data import OrdinaryFormDataError
from v8unpack_agent.ordinary_form_edits import add_ordinary_form_button

extraction = forms.extraction
button_data = forms.button_data


def edit(data):
    return add_ordinary_form_button(
        data, prototype="Main/Action", name="Run", caption="Run", handler="OnCheck",
        handler_body="Возврат;", vertical_offset=-30,
    )


@pytest.mark.parametrize("text", [
    "// Процедура OnCheck(Кнопка)",
    'Текст = "Function OnCheck()";',
    'Текст = "Первая строка\n|""OnCheck""\n|Процедура OnCheck()";',
    "OnCheck(Кнопка);",
    "Объект.OnCheck();",
])
def test_mentions_are_not_declarations(button_data, text):
    module = f"Процедура OnCheckAll(Кнопка)\n{text}\nКонецПроцедуры\n"
    button_data["module"] = module
    assert edit(button_data)["module"].startswith(module + "\n\nПроцедура OnCheck(Кнопка)")


@pytest.mark.parametrize("module", [
    "пРоцедура OnCHeck(Кнопка) Экспорт\nКонецПроцедуры",
    "Функция oncheck()\nВозврат 1;\nКонецФункции",
    "Async PROCEDURE ONCHECK(Val Button) Export\nEndProcedure",
    "#Region Handlers\nFunction // note\nOnCheck()\nReturn 1;\nEndFunction\n#EndRegion",
])
def test_declaration_conflicts(button_data, module):
    button_data["module"] = module
    original = deepcopy(button_data)
    with pytest.raises(OrdinaryFormDataError, match="handler name already"):
        edit(button_data)
    assert button_data == original


@pytest.mark.parametrize(("module", "reason"), [
    ("#Если Клиент Тогда\n#КонецЕсли", "conditional_or_unknown_directive"),
    ('Значение = "unfinished', "unclosed_string"),
    ("Процедура Run()", "unclosed_declaration"),
    ("Function Other()\nEndProcedure", "mismatched_end"),
    ("Procedure Run()\nEndProcedure\nProcedure RUN()\nEndProcedure", "duplicate_declaration"),
])
def test_unsupported_syntax_is_explicit(button_data, module, reason):
    button_data["module"] = module
    original = deepcopy(button_data)
    with pytest.raises(OrdinaryFormDataError, match="BSL.*" + reason):
        edit(button_data)
    assert button_data == original


def test_cli_rejects_conditional_declaration_before_write(button_data, tmp_path, capsys):
    import json

    from v8unpack_agent.ordinary_form_cli import main

    button_data["module"] = "#If Client Then\nProcedure OnCheck()\nEndProcedure\n#EndIf"
    bundle, body, dest = tmp_path / "bundle.json", tmp_path / "body.bsl", tmp_path / "out"
    bundle.write_bytes(json.dumps(button_data).encode("utf-8"))
    body.write_bytes(b"Return;")
    assert main(["add-ordinary-form-button", str(bundle), str(dest), "--prototype", "Main/Action",
                 "--name", "Run", "--caption", "Run", "--handler", "OnCheck",
                 "--handler-body", str(body), "--vertical-offset", "-30"]) == 2
    error = capsys.readouterr().err
    assert "conditional_or_unknown_directive" in error and "OnCheck" not in error
    assert not dest.exists()
