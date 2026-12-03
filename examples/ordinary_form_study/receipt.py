"""Generate an ordinary receipt form, own metadata and two editable value tables."""

import sys
from copy import deepcopy
from pathlib import Path

from v8unpack.v8unpack import build, extract  # type: ignore[import-untyped]

from examples.ordinary_form_hello.contract_field import (
    add_contract_field,
    add_field_labels,
)
from examples.ordinary_form_hello.contract_research import read
from examples.ordinary_form_hello.create_from_scratch import wire, write, write_source
from examples.ordinary_form_study.static_grid import add_grid


def localized(ru, en):
    return ["1", "2", ['"ru"', f'"{ru}"'], ['"en"', f'"{en}"']]


def create(out):
    root = write_source(out)
    folder = root / "Form/MainForm"
    form = read(folder / "Form.json")
    elem = read(folder / "Form.elem.json")
    add_contract_field(elem, form)
    add_field_labels(elem)
    layout = form["form"][0][0]
    layout[1][1][0] = localized(
        "Поступление товаров и услуг", "Goods and services receipt"
    )
    layout[1][3:5] = [690, 405]
    layout[1][11:13] = [690, 405]
    for i, name in [("4", "GoodsRows"), ("5", "ServiceRows")]:
        elem["props"].append(
            {
                "name": name,
                "id": i,
                "raw": [
                    [i],
                    "0",
                    "0",
                    "1",
                    f'"{name}"',
                    ['"Pattern"', ['"#"', "acf6192e-81ca-46ef-93a6-5a6968b78663"]],
                ],
            }
        )
    layout[2][1] = "7"
    warehouse = deepcopy(elem["props"][2])
    warehouse.update(name="Warehouse", id="6")
    warehouse["raw"][0] = ["6"]
    warehouse["raw"][4] = '"Warehouse"'
    elem["props"].append(warehouse)
    for typ, base_id in [("Field", "9"), ("Label", "10")]:
        k = "Counterparty" + typ
        item = deepcopy(elem["data"]["MainPage/" + k])
        name = "Warehouse" + typ
        item["id"] = base_id
        item["raw"][1] = base_id
        item["raw"][4][1] = f'"{name}"'
        if typ == "Field":
            item["prop"] = "Warehouse"
        else:
            item["raw"][2][1][2] = localized("Склад", "Warehouse")
        elem["tree"].append({"type": typ, "name": name, "page": "MainPage"})
        elem["data"]["MainPage/" + name] = item
    layout[2][3][0] = "3"
    layout[2][3].append(["9", ["1", ["6"]]])
    data = elem["data"]
    for name, left, top, right, bottom in [
        ("ContractNumberLabel", 10, 7, 125, 24),
        ("ContractNumberField", 10, 27, 178, 47),
        ("CounterpartyLabel", 200, 7, 320, 24),
        ("CounterpartyField", 200, 27, 390, 47),
        ("WarehouseLabel", 410, 7, 500, 24),
        ("WarehouseField", 410, 27, 520, 47),
        ("HelloButton", 540, 22, 670, 47),
    ]:
        pos = data["MainPage/" + name]["raw"][3]
        pos[1:5] = [left, top, right, bottom]
        for i in range(6, 12):
            pos[i] = ["0", ["2", "-1", "6", "0"], ["2", "-1", "6", "0"]]
    data["MainPage/ContractNumberLabel"]["raw"][2][1][2] = localized(
        "Номер поступления", "Receipt number"
    )
    data["MainPage/CounterpartyLabel"]["raw"][2][1][2] = localized(
        "Поставщик", "Supplier"
    )
    button = data["MainPage/HelloButton"]["raw"]
    button[2][1][2] = localized("Пересчитать итог", "Calculate total")
    button[2][2][1][2][1] = '"CalculateReceipt"'
    add_grid(elem, form, "GoodsGrid", "GoodsRows", (10, 82, 670, 190))
    add_grid(elem, form, "ServiceGrid", "ServiceRows", (10, 234, 670, 342))
    write(folder / "Form.json", form)
    write(folder / "Form.elem.json", elem)
    module = Path(__file__).with_name("receipt.bsl").read_text(encoding="utf-8")
    (folder / "Form.obj.bsl").write_text(module, encoding="utf-8")
    opts = {"auto_include": False}
    build(str(root), str(out / "receipt.epf"), processes=1, options=opts)
    extract(str(out / "receipt.epf"), str(out / "repeat"), processes=1, options=opts)
    repeat = out / "repeat/Form/MainForm"
    assert wire(read(repeat / "Form.id.json")) == read(folder / "Form.id.json")
    assert wire(read(repeat / "Form.elem.json")) == read(folder / "Form.elem.json")
    assert (repeat / "Form.obj.bsl").read_text(encoding="utf-8-sig") == module


if __name__ == "__main__":
    create(Path(sys.argv[1]))
