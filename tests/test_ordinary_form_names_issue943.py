"""Полные имена кнопок и обработчиков проверяются независимо (#943)."""
import json
from copy import deepcopy

import pytest
import test_ordinary_form_data as forms

from v8unpack_agent.ordinary_form_cli import main
from v8unpack_agent.ordinary_form_data import OrdinaryFormDataError
from v8unpack_agent.ordinary_form_edits import add_ordinary_form_button

extraction = forms.extraction
button_data = forms.button_data


@pytest.mark.parametrize(("existing", "name", "handler", "error"), [
    ("OnCheckAll", "Run", "OnCheck", None),
    ("OnCheckAll", "Other", "OnCheck", None),
    ("OnCheck", "Run", "OnCheckAll", None),
    ("OnCheck", "Run", "OnCheck", "handler"),
    ("OnCheck", "Run", "oNCHECK", "handler"),
    ("OnCheck", "aCTION", "Other", "button"),
    ("OnCheck", "OnCheck", "Action", None),
])
def test_distinct_names(button_data, tmp_path, capsys, existing, name, handler, error):
    data = button_data
    data["module"] = f"Процедура {existing}()\nКонецПроцедуры\n"
    original = deepcopy(data)
    bundle, body, dest = tmp_path / "form.json", tmp_path / "body.bsl", tmp_path / "out"
    source = json.dumps(data).encode("utf-8")
    bundle.write_bytes(source)
    body.write_bytes("Возврат;".encode())

    def edit():
        return add_ordinary_form_button(
            data, prototype="Main/Action", name=name, caption="Run", handler=handler,
            handler_body="Возврат;", vertical_offset=-30,
        )

    code = main(["add-ordinary-form-button", str(bundle), str(dest), "--prototype", "Main/Action",
                 "--name", name, "--caption", "Run", "--handler", handler,
                 "--handler-body", str(body), "--vertical-offset", "-30"])
    stderr = capsys.readouterr().err
    if error:
        with pytest.raises(OrdinaryFormDataError, match=error):
            edit()
        assert code == 2 and error in stderr and not dest.exists()
    else:
        edited = edit()
        assert code == 0 and not stderr
        assert edited["module"].startswith(original["module"])
        assert f"Процедура {handler}(Кнопка)" in edited["module"]
        assert (dest / "Form.obj.bsl").read_bytes() == edited["module"].encode("utf-8")
        elements = json.loads((dest / "Form.elem.json").read_bytes())
        assert elements == edited["elements"]
        assert elements["data"]["Main/" + name]["raw"][2][2][1][2][1] == f'"{handler}"'
    assert data == original and bundle.read_bytes() == source
