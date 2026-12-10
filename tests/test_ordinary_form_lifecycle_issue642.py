"""Form-level BSL assignments survive compilation independently of element actions."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

BSL_ACTION = "e1692cc2-605b-4535-84dd-28440238746c"
MODULE = """Процедура Initialize(Отказ)
КонецПроцедуры
Процедура OpenField(Элемент, СтандартнаяОбработка)
КонецПроцедуры
"""


def _source(folder, **extra):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1,
        "title": "Lifecycle",
        "size": [250, 76],
        "attributes": [{"name": "Reply", "type": "string"}],
        "pages": [{
            "name": "Main", "title": "",
            "controls": [{
                "name": "Reply", "kind": "field", "attribute": "Reply",
                "rect": [14, 14, 234, 40], "events": {"onOpen": "OpenField"},
            }],
        }],
        "module": "form.bsl",
        **extra,
    }), encoding="utf-8")
    (folder / "form.bsl").write_text(MODULE, encoding="utf-8")
    return source


def test_form_actions_reextract_without_rewriting_module(tmp_path):
    # The source contains both atypical arity and assignments to absent procedures.
    events = {
        "onExternalEvent": "OriginalExternalEvent",
        "onBeforeOpen": "BeforeOpen",
        "onOpen": "Initialize",
        "onBeforeClose": "BeforeClose",
        "onClose": "Close",
        "onChoice": "Choice",
        "onObjectActivation": "Activate",
        "onNewObjectWrite": "SaveNew",
        "onNotification": "Notify",
        "onReopen": "Reopen",
        "onRefreshDisplay": "RefreshDisplay",
    }
    artifact = generate(_source(tmp_path, events=events), tmp_path / "out")
    folder = artifact.parent / "repeat/Form/MainForm"
    layout = json.loads((folder / "Form.json").read_bytes())["form"][0][0]
    count, *actions = layout[4]
    assert count == "11"
    assert [action[0] for action in actions] == [
        "70010", "70000", "70001", "70002", "70003", "70004",
        "70005", "70006", "70007", "70008", "70009",
    ]
    for action, name in zip(actions, events.values(), strict=True):
        assert action[1] == BSL_ACTION
        handler_type, handler, presentation = action[2]
        assert [handler_type, handler] == ["3", f'"{name}"']
        assert presentation[:2] == ["1", handler]

    elements = json.loads((folder / "Form.elem.json").read_bytes())
    field_action = elements["data"]["Main/Reply"]["raw"][2][4]
    assert field_action[0] == "1"
    assert field_action[1][:2] == ["5", BSL_ACTION]
    assert field_action[1][2][1] == '"OpenField"'
    assert (folder / "Form.obj.bsl").read_text(encoding="utf-8-sig") == MODULE


@pytest.mark.parametrize("extra", [{}, {"events": {}}])
def test_unassigned_form_reextracts_empty_action_list(tmp_path, extra):
    artifact = generate(_source(tmp_path, **extra), tmp_path / "out")
    layout = artifact.parent / "repeat/Form/MainForm/Form.json"
    assert json.loads(layout.read_bytes())["form"][0][0][4] == ["0"]


@pytest.mark.parametrize(("events", "error", "message"), [
    (None, TypeError, r"description\.events: expected an object"),
    ({"onClick": "Close"}, ValueError, r"description\.events: unsupported keys: onClick"),
    ({"": "Close"}, ValueError, r"description\.events: unsupported keys:"),
    ({"onOpen": ""}, ValueError, r"description\.events\.onOpen: expected an identifier"),
    ({"onOpen": "Prime()"}, ValueError, r"description\.events\.onOpen: expected an identifier"),
    ({"onOpen": 1}, ValueError, r"description\.events\.onOpen: expected an identifier"),
])
def test_invalid_form_actions_fail_before_build(tmp_path, events, error, message):
    with pytest.raises(error, match=message):
        generate(_source(tmp_path, events=events), tmp_path / "out")
    assert not (tmp_path / "out").exists()
