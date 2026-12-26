"""Opening and the opening button are independent properties of an input field."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

OBJECT = "a18dbf9a-671e-4554-b4b5-c9589dc0d020"
REFERENCE = "0ea34bcc-c358-4d33-8965-d1566ac07d1e"
BSL_ACTION = "e1692cc2-605b-4535-84dd-28440238746c"
MODULE = """Процедура OpenValue(Элемент, СтандартнаяОбработка)
    СтандартнаяОбработка = Ложь;
КонецПроцедуры
Процедура Change(Элемент)
КонецПроцедуры
Процедура BeginChoice(Элемент, СтандартнаяОбработка)
КонецПроцедуры
Процедура Clear(Элемент, СтандартнаяОбработка)
КонецПроцедуры
"""


def _field(name, top=4, attribute="Text", **extra):
    return {"name": name, "kind": "field", "attribute": attribute,
            "rect": [4, top, 180, top + 20], **extra}


def _source(folder, controls, *, metadata=False):
    types = [{"name": "Text", "type": "string"}]
    if metadata:
        catalogs = folder / "Catalogs"
        catalogs.mkdir()
        (catalogs / "Demo.xml").write_text(
            f"""<MetaDataObject><Catalog><InternalInfo>
            <GeneratedType name="CatalogObject.Demo"><TypeId>{OBJECT}</TypeId></GeneratedType>
            <GeneratedType name="CatalogRef.Demo"><TypeId>{REFERENCE}</TypeId></GeneratedType>
            </InternalInfo><Properties><Name>Demo</Name><CodeType>String</CodeType>
            <CodeLength>8</CodeLength><CodeAllowedLength>Fixed</CodeAllowedLength>
            </Properties></Catalog></MetaDataObject>""",
            encoding="utf-8",
        )
        types.extend({"name": name, "type": {"kind": "reference", "name": kind + ".Demo"}}
                     for name, kind in [("Header", "CatalogObject"), ("Link", "CatalogRef")])
    source = folder / "open.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Open", "size": [250, 190], "module": "module.bsl", "attributes": types,
        "pages": [{"name": "Main", "title": "", "controls": controls}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text(MODULE, encoding="utf-8")
    return source


def test_opening_reextracts_with_explicit_button_and_legacy_defaults(tmp_path):
    open_event = {"onOpen": "OpenValue"}
    source = _source(tmp_path, [
        _field("Code", attribute="Header.Code", openButton=True, events={
            **open_event, "onChange": "Change", "onBeginChoice": "BeginChoice", "onClear": "Clear",
        }),
        _field("HiddenReference", 27, "Link", openButton=False, events=open_event),
        _field("DefaultReference", 50, "Link", events=open_event),
        _field("DefaultText", 73, events=open_event),
        _field("VisibleWithoutHandler", 96, openButton=True),
    ], metadata=True)
    artifact = generate(source, tmp_path / "out", tmp_path)
    repeat = artifact.parent / "repeat"
    folder = repeat / "Form/MainForm"
    recovered = json.loads((folder / "Form.elem.json").read_bytes())
    properties = {row["name"]: row["id"] for row in recovered["props"]}
    controls = recovered["data"]
    for name, button in [("Code", "1"), ("HiddenReference", "0"), ("DefaultReference", "1"), ("DefaultText", "0")]:
        raw = controls[f"Main/{name}"]["raw"]
        assert raw[2][2][0][10] == button
        assert raw[2][4][1][:2] == ["5", BSL_ACTION]
        assert raw[2][4][1][2][1] == '"OpenValue"'
    raw = controls["Main/VisibleWithoutHandler"]["raw"]
    assert raw[2][2][0][10] == "1"
    assert raw[2][4] == ["0"]
    code = controls["Main/Code"]
    assert code["raw"][2][1] == ['"Pattern"', ['"S"', "8", "0"]]
    actions = code["raw"][2][4]
    assert actions[0] == "4"
    assert [(action[0], action[2][1]) for action in actions[1:]] == [
        ("5", '"OpenValue"'), ("2147483647", '"Change"'), ("2", '"BeginChoice"'), ("3", '"Clear"'),
    ]
    form = json.loads((folder / "Form.json").read_bytes())["form"][0][0]
    assert [code["id"], ["2", [properties["Header"]], ["-2"]]] in form[2][3]
    assert (folder / "Form.obj.bsl").read_text(encoding="utf-8-sig") == MODULE


@pytest.mark.parametrize(("extra", "error"), [
    ({"openButton": 1}, r"openButton: expected a boolean"),
    ({"openButton": None}, r"openButton: expected a boolean"),
    ({"events": {"onOpen": "Missing"}}, r"events\.onOpen: procedure 'Missing' missing"),
])
def test_bad_opening_configuration_fails_before_build(tmp_path, extra, error):
    source = _source(tmp_path, [_field("Edit", **extra)])
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()
