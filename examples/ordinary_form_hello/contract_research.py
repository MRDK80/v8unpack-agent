"""Исследование #591. Генерация тестовой карточки договора по этапам."""

import json
from argparse import ArgumentParser
from pathlib import Path

from v8unpack.v8unpack import build, extract  # type: ignore[import-untyped]

from examples.ordinary_form_hello.contract_containers import add_contract_containers
from examples.ordinary_form_hello.contract_field import (
    add_contract_field,
    add_field_labels,
)
from examples.ordinary_form_hello.create_from_scratch import (
    local,
    wire,
    write,
    write_source,
)


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def create(output, stage):
    root = write_source(output)
    folder = root / "Form" / "MainForm"
    form = read(folder / "Form.json")
    elements = read(folder / "Form.elem.json")
    form["form"][0][0][1][1][0] = local("Contract card", "en")
    (button_node,) = elements["tree"]
    button_node["name"] = "PrintNumber"
    button = elements["data"].pop("MainPage/HelloButton")
    elements["data"]["MainPage/PrintNumber"] = button
    raw = button["raw"]
    raw[4][1] = '"PrintNumber"'
    raw[2][1][2] = local("Print number", "en")
    raw[2][2][1][2][1] = '"PrintContractNumber"'

    add_contract_field(elements, form)
    add_field_labels(elements)
    if stage in ("panel", "command"):
        add_contract_containers(form, elements, command=stage == "command")
    write(folder / "Form.json", form)
    write(folder / "Form.elem.json", elements)
    module = """Процедура PrintContractNumber(Кнопка)
    Если ЗначениеЗаполнено(Counterparty) Тогда
        Сообщить(ContractNumber + " / " + Counterparty);
    Иначе
        Сообщить(ContractNumber);
    КонецЕсли;
КонецПроцедуры
"""
    (folder / "Form.obj.bsl").write_text(module, encoding="utf-8")
    artifact = output / "contract.epf"
    repeat = output / "repeat"
    options = {"auto_include": False}
    build(str(root), str(artifact), processes=1, options=options)
    extract(str(artifact), str(repeat), processes=1, options=options)
    recovered = repeat / "Form" / "MainForm"
    actual = read(recovered / "Form.elem.json")
    assert wire(actual) == wire(elements), "Расхождение в Form.elem.json"
    layout = read(recovered / "Form.json")["form"][0][0]
    assert layout[2][3] == form["form"][0][0][2][3], "Связи полей с реквизитами"
    if stage == "command":
        bar = actual["data"]["MainPage/ContractCommands"]["raw"]
        commands = bar[2][1][7]
        definition, menu = commands[5], commands[7]
        assert definition[1] == menu[5], "Пункт должен ссылаться на UUID команды"
        assert definition[4][1] == '"PrintContractNumber"'
    if stage in ("panel", "command"):
        panel_key = "MainPage/ContractPanel"
        assert actual["data"][f"{panel_key}/-pages-"] == ["Details"]
        auto_dir = output / "repeat-auto"
        extract(
            str(artifact), str(auto_dir), processes=1, options={"auto_include": True}
        )
        auto = read(auto_dir / "Form" / "MainForm" / "Form.elem.json")
        panel = next(
            node for node in auto["tree"][0]["child"] if node["type"] == "Panel"
        )
        (page,) = panel["child"]
        assert (page["type"], page["name"]) == ("Page", "Details")
        for prop in ("ContractNumber", "Counterparty"):
            assert auto["data"][f"{panel_key}/Details/{prop}Field"]["prop"] == prop
    assert read(recovered / "Form.id.json") == read(folder / "Form.id.json")
    assert (recovered / "Form.obj.bsl").read_text(encoding="utf-8-sig") == module
    print(json.dumps(actual["tree"], ensure_ascii=False))
    print(artifact)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("field", "panel", "command"))
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    create(args.output, args.stage)
