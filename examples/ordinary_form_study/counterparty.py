"""Generate a standalone ordinary counterparty card with three tab pages."""

import json
from argparse import ArgumentParser
from copy import deepcopy
from pathlib import Path

from v8unpack.v8unpack import build, extract  # type: ignore[import-untyped]

from examples.ordinary_form_hello.contract_containers import position
from examples.ordinary_form_hello.contract_field import (
    add_contract_field,
    add_field_labels,
)
from examples.ordinary_form_hello.create_from_scratch import wire, write, write_source

PAGES = {
    "Identity": (
        "Основное",
        [
            ("PartyName", "Наименование"),
            ("TaxID", "ИНН"),
            ("Registration", "КПП"),
            ("PartyKind", "Вид контрагента"),
        ],
    ),
    "Contacts": (
        "Контакты",
        [
            ("ContactName", "Контактное лицо"),
            ("Phone", "Телефон"),
            ("MailAddress", "Электронная почта"),
        ],
    ),
    "Settlement": (
        "Расчёты",
        [("Agreement", "Договор"), ("AccountNumber", "Банковский счёт")],
    ),
}
BSL = """Процедура SelectPartyKind(Кнопка)
    Виды = Новый СписокЗначений;
    Виды.Добавить("Компания");
    Виды.Добавить("ИП");
    Выбор = Виды.ВыбратьЭлемент("Вид контрагента");
    Если Выбор <> Неопределено Тогда
        PartyKind = Выбор.Значение;
    КонецЕсли;
КонецПроцедуры

Процедура ShowCard(Кнопка)
    Если ПустаяСтрока(PartyName) Или ПустаяСтрока(TaxID) Тогда
        Сообщить("Введите наименование и ИНН");
        Возврат;
    КонецЕсли;
    Роли = ?(IsCustomer, "Покупатель", "") + ?(IsSupplier, " Поставщик", "");
    Сообщить(PartyName + " | " + TaxID + " | " + PartyKind + " | " + СокрЛП(Роли)
        + " | " + ContactName + " | " + Phone + " | " + Agreement + " | " + AccountNumber);
КонецПроцедуры
"""


def caption(text):
    return [1, 2, ['"ru"', f'"{text}"'], ['"en"', f'"{text}"']]


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def create(output):
    root = write_source(output)
    folder = root / "Form" / "MainForm"
    form = read(folder / "Form.json")
    e = read(folder / "Form.elem.json")
    layout = form["form"][0][0]
    layout[1][1][0] = caption("Карточка контрагента")
    data = e["data"]
    # Construct reusable widget records with the same programmatic builders as #591.
    add_contract_field(e, form)
    add_field_labels(e)
    button = data["MainPage/HelloButton"]["raw"]
    field = data["MainPage/ContractNumberField"]["raw"]
    label = data["MainPage/ContractNumberLabel"]["raw"]
    e["props"] = e["props"][:1]
    e["data"] = {"MainPage": data["MainPage"], "-pages-": ["MainPage"]}
    e["tree"] = []
    links = []
    next_id = 2
    panel_path = "MainPage/PartyPages"
    children = []

    def store(name, kind, page, raw, rect, prop_type=None):
        nonlocal next_id
        elem_id = str(next_id)
        next_id += 1
        raw = deepcopy(raw)
        raw[1] = elem_id
        raw[3] = position(*rect)
        raw[4][1] = f'"{name}"'
        node = {"name": name, "page": page, "type": kind}
        base = page
        if page == "MainPage":
            e["tree"].append(node)
        else:
            children.append(node)
            raw[3][-5] = list(PAGES).index(page)
            base = f"{panel_path}/{page}"
        entry = {"id": elem_id, "ver": 27, "page": base, "raw": raw}
        if prop_type:
            pid = str(len(e["props"]) + 1)
            e["props"].append(
                {
                    "id": pid,
                    "name": name,
                    "raw": [
                        [pid],
                        0,
                        0,
                        1,
                        f'"{name}"',
                        ['"Pattern"', [f'"{prop_type}"']],
                    ],
                }
            )
            entry["prop"] = name
            links.append([elem_id, [1, [pid]]])
        e["data"][f"{base}/{name}"] = entry
        return node

    panel = layout[1][2]
    base = deepcopy(panel[1])
    style = base[1]
    style[9] = 1  # show tab strip
    style[8][1] = 0
    style[17:17] = [4294967295] * (len(PAGES) - 1)
    raw = [
        panel[0],
        0,
        base,
        [],
        [14, '""', 4294967295, 0, 0, 0],
        ["Дочерние элементы отдельно"],
    ]
    store("PartyPages", "Panel", "MainPage", raw, (6, 6, 394, 238))["child"] = children
    e["data"][panel_path + "/-pages-"] = list(PAGES)
    for tab, (title, fields) in PAGES.items():
        page = deepcopy(data["MainPage"])
        page["raw"][1] = caption(title)
        page["raw"][6] = f'"{tab}"'
        page["info"] = [
            [2, 0, 1, 1, 1, 0, 0, 0, 0],
            [2, 0, 0, 1, 2, 0, 0, 0, 0],
            [2, 388, 1, 1, 3, 0, 0, 0, 0],
            [2, 232, 0, 1, 4, 0, 0, 0, 0],
        ]
        e["data"][panel_path + "/" + tab] = page
        for i, (name, fullname) in enumerate(fields):
            y = 16 + i * 30
            lbl = deepcopy(label)
            lbl[2][1][2] = caption(fullname)
            store(name + "Title", "Label", tab, lbl, (8, y, 137, y + 21))
            store(
                name,
                "Field",
                tab,
                field,
                (143, y, 376 if name != "PartyKind" else 275, y + 22),
                "S",
            )
    for num, (name, txt) in enumerate(
        [("IsCustomer", "Покупатель"), ("IsSupplier", "Поставщик")]
    ):
        face = deepcopy(button[2][1][0])
        face[12] = caption(txt)
        face[16] = 0
        cfg = [1, [[face, 6, caption(txt), 1, 0, 1, 0, 100, 1], 4, 0, 0, 0, 0, 0], [0]]
        raw = [
            "35af3d93-d7c7-4a2e-a8eb-bac87a1a3f26",
            0,
            cfg,
            [],
            [14, '""', 4294967295, 0, 0, 0],
            [0],
        ]
        x = 25 + 160 * num
        store(name, "CheckBox", "Identity", raw, (x, 148, x + 125, 171), "B")
    for name, txt, page, rect in [
        ("SelectPartyKind", "Выбрать…", "Identity", (281, 106, 375, 128)),
        ("ShowCard", "Сводка по контрагенту", "MainPage", (184, 249, 389, 277)),
    ]:
        raw = deepcopy(button)
        raw[2][1][2] = caption(txt)
        raw[2][2][1][2][1] = f'"{name}"'
        store(name + "Button", "Button", page, raw, rect)
    layout[2][3] = [len(links), *links]
    layout[2][1] = len(e["props"]) + 1
    write(folder / "Form.json", form)
    write(folder / "Form.elem.json", e)
    (folder / "Form.obj.bsl").write_text(BSL, encoding="utf-8")
    artifact = output / "party.epf"
    options = {"auto_include": False}
    build(str(root), str(artifact), processes=1, options=options)
    extract(str(artifact), str(output / "repeat"), processes=1, options=options)
    recovered = output / "repeat" / "Form" / "MainForm"
    assert wire(read(recovered / "Form.elem.json")) == wire(e)
    assert read(recovered / "Form.json")["form"][0][0][2][3] == wire(layout[2][3])
    assert (recovered / "Form.obj.bsl").read_text(encoding="utf-8-sig") == BSL
    print("Roundtrip passed", len(links), "bindings;", next_id - 2, "elements")


if __name__ == "__main__":
    p = ArgumentParser()
    p.add_argument("output", type=Path)
    create(p.parse_args().output)
