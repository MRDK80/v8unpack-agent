"""Generate an original ordinary EPF for the UT 10.3 contract-card study."""

from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path

from v8unpack.v8unpack import build, extract  # type: ignore[import-untyped]

from examples.ordinary_form_hello.contract_containers import (
    add_contract_containers,
    position,
)
from examples.ordinary_form_hello.contract_field import (
    add_contract_field,
    add_field_labels,
)
from examples.ordinary_form_hello.contract_research import read
from examples.ordinary_form_hello.create_from_scratch import wire, write, write_source

# A separate UI for two areas of the catalog: identification and payment terms.
FIELDS = (
    ("Identity", "ContractNumber", "Agreement no.", "text"),
    ("Identity", "Counterparty", "Counterparty", "text"),
    ("Identity", "Organization", "Our organization", "text"),
    ("Identity", "ContractDate", "Contract date", "date"),
    ("Identity", "ContractKind", "Transaction kind", "choice"),
    ("Settlement", "Currency", "Settlement currency", "text"),
    ("Settlement", "Prepayment", "Prepayment %", "number"),
    ("Settlement", "DebtLimit", "Maximum debt", "number"),
    ("Settlement", "ControlDebt", "Check debt limit", "check"),
)
MODULE = """Процедура PrintContractNumber(Кнопка)
    Сообщить(ContractNumber + " / " + Counterparty + " / " + Organization
        + " / " + Формат(ContractDate, "ДФ=yyyy-MM-dd") + " / " + ContractKind);
    Сообщить(Currency + " / advance " + Строка(Prepayment)
        + "% / limit " + Строка(DebtLimit) + " / check " + ?(ControlDebt, "ON", "OFF"));
КонецПроцедуры

ЭлементыФормы.ContractKindField.СписокВыбора.Добавить("Sale");
ЭлементыФормы.ContractKindField.СписокВыбора.Добавить("Purchase");
ContractKind = "Sale";
ContractDate = Дата(2026, 12, 1);
Currency = "RUB";
"""


def caption(text):
    return ["1", "1", ['"en"', f'"{text}"']]


def apply_type(raw, kind, title):
    config = raw[2]
    base = config[2][0]
    types = {
        "number": ['"N"', "12", "2", "1"],
        "date": ['"D"', '"D"'],
        "check": ['"B"'],
    }
    pattern = ['"Pattern"', types.get(kind, ['"S"'])]
    config[1] = pattern
    if kind in ("date", "number"):
        base[4], base[7] = "0", "1"
        if kind == "number":
            base[14:18] = ["12", "2", "1", "2"]
        base[22] = "1" if kind == "number" else "2"
    elif kind == "choice":
        raw[0] = "64483e7f-3833-48e2-8c75-2c31aac49f6e"
        base[6], base[24] = "1", "1"
        raw[2] = ["2", base, ["0"]]
    elif kind == "check":
        raw[0] = "35af3d93-d7c7-4a2e-a8eb-bac87a1a3f26"
        toggle = [base[0], "6", caption(title), "1", "0", "1", "0", "100", "1"]
        raw[2] = ["1", [toggle, "4", "0", "0", "0", "0", "0"], ["0"]]
    return pattern


def create(output):
    root = write_source(output)
    folder = root / "Form" / "MainForm"
    form = read(folder / "Form.json")
    elem = read(folder / "Form.elem.json")
    add_contract_field(elem, form)
    add_field_labels(elem)
    add_contract_containers(form, elem, command=True)
    layout = form["form"][0][0]
    layout[1][1][0] = caption("Agreement desk")
    data = elem["data"]
    bar = data["MainPage/ContractCommands"]["raw"]
    bar[3] = position(5, 253, 395, 285)
    commands = bar[2][1][7]
    summary = caption("Show agreement")
    commands[5][4][2][2:5] = [summary] * 3
    commands[7][6][4] = summary
    prefix = "MainPage/ContractPanel"
    panel = data[prefix]["raw"]
    panel[3] = position(5, 5, 395, 250)
    panel[2][1][9] = "1"  # display the page tabs
    panel[2][1][16] = "1"
    panel[2][1].insert(18, "4294967295")
    page = data.pop(prefix + "/Details")
    field = data[prefix + "/Details/ContractNumberField"]
    label = data[prefix + "/Details/ContractNumberLabel"]
    for key in list(data):
        if key.startswith(prefix + "/Details/"):
            del data[key]
    elem["props"] = elem["props"][:1]
    panel_node = next(n for n in elem["tree"] if n["type"] == "Panel")
    panel_node["child"] = []
    sections = ["Identity", "Settlement"]
    data[prefix + "/-pages-"] = sections
    for section in sections:
        p = deepcopy(page)
        p["raw"][1], p["raw"][6] = caption(section), f'"{section}"'
        p["info"][2][1], p["info"][3][1] = 390, 245
        data[f"{prefix}/{section}"] = p
    bindings = []
    rows = dict.fromkeys(sections, 0)
    for i, (section, name, title, kind) in enumerate(FIELDS):
        page_path = f"{prefix}/{section}"
        y = 8 + rows[section] * 34
        rows[section] += 1
        prop_id = str(i + 2)
        field_id, label_id = str(10 + 2 * i), str(11 + 2 * i)
        entry = deepcopy(field)
        raw = entry["raw"]
        pattern = apply_type(raw, kind, title)
        raw[1], raw[3], raw[4][1] = (
            field_id,
            position(150, y, 367, y + 23),
            f'"{name}Field"',
        )
        raw[3][-5] = str(sections.index(section))
        entry.update(id=field_id, prop=name, page=page_path)
        data[f"{page_path}/{name}Field"] = entry
        record_type = {"choice": "SelectField", "check": "CheckBox"}.get(kind, "Field")
        panel_node["child"].append(
            {"name": name + "Field", "type": record_type, "page": section}
        )
        elem["props"].append(
            {
                "id": prop_id,
                "name": name,
                "raw": [[prop_id], 0, 0, 1, f'"{name}"', pattern],
            }
        )
        bindings.append([field_id, [1, [prop_id]]])
        if kind != "check":
            entry = deepcopy(label)
            raw = entry["raw"]
            raw[1], raw[3], raw[4][1] = (
                label_id,
                position(9, y, 145, y + 23),
                f'"{name}Label"',
            )
            raw[2][1][2] = caption(title)
            raw[3][-5] = str(sections.index(section))
            entry.update(id=label_id, page=page_path)
            data[f"{page_path}/{name}Label"] = entry
            panel_node["child"].append(
                {"name": name + "Label", "type": "Label", "page": section}
            )
    layout[2][1] = len(elem["props"]) + 1
    layout[2][3] = [len(bindings), *bindings]
    write(folder / "Form.json", form)
    write(folder / "Form.elem.json", elem)
    (folder / "Form.obj.bsl").write_text(MODULE, encoding="utf-8")
    artifact = output / "agreement.epf"
    opts = {"auto_include": False}
    build(str(root), str(artifact), processes=1, options=opts)
    extract(str(artifact), str(output / "repeat"), processes=1, options=opts)
    recovered = output / "repeat/Form/MainForm"
    actual = read(recovered / "Form.elem.json")
    assert actual["props"] == wire(elem)["props"]
    for section, name, _, kind in FIELDS:
        key = f"{prefix}/{section}/{name}Field"
        assert actual["data"][key]["prop"] == name
        assert wire(elem["data"][key]["raw"]) == actual["data"][key]["raw"]
    assert actual["data"][prefix + "/-pages-"] == sections
    assert (recovered / "Form.obj.bsl").read_text(encoding="utf-8-sig") == MODULE
    print(artifact, "roundtrip verified")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    create(parser.parse_args().output.resolve())
