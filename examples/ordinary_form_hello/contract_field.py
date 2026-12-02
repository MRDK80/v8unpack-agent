"""Generate a bound ordinary string field for the contract-card probe."""

from copy import deepcopy


def add_contract_field(elements, form):
    """Add two editable string properties to the root page."""
    (page,) = elements["data"]["-pages-"]
    layout = form["form"][0][0]
    layout[2][3] = ["2", ["3", ["1", ["2"]]], ["6", ["1", ["3"]]]]
    layout[2][1] = "4"
    _add_string_field(elements, page, "3", "2", "ContractNumber", 32)
    _add_string_field(elements, page, "6", "3", "Counterparty", 76)


def _add_string_field(elements, page, element_id, prop_id, prop_name, top):
    name = prop_name + "Field"
    string_type = ['"Pattern"', ['"S"']]
    elements["props"].append(
        {
            "name": prop_name,
            "id": prop_id,
            "raw": [[prop_id], "0", "0", "1", f'"{prop_name}"', string_type],
        }
    )
    button_name = elements["tree"][0]["name"]
    button = elements["data"][f"{page}/{button_name}"]["raw"]
    # Foundation of the widget's version-16 appearance record.
    appearance = deepcopy(button[2][1][0])
    appearance[16] = "0"
    appearance[11] = ["3", "1", ["-18"], "0", "0", "0"]
    picture = ["4", "0", ["0"], '""', "-1", "-1", "1", "0", '""']
    undefined = ['"U"']
    style = [
        appearance,
        "30",
        "0",
        "0",
        "1",
        "0",
        "0",
        "0",
        "0",
        "0",
        "0",
        "1",
        "0",
        "0",
        "0",
        "0",
        "0",
        "4",
        "0",
        undefined,
        undefined,
        '""',
        "0",
        "1",
        "0",
        "0",
        "0",
        "0",
        picture,
        picture,
        "0",
        "0",
        "0",
        ["0", "0", "0"],
        ["1", "0"],
        "0",
        "0",
        "0",
        "0",
        "0",
        "0",
        "0",
        "16777215",
        "2",
    ]
    text_format = [
        "1",
        [
            "9a7643d2-19e9-45e2-8893-280bc9195a97",
            ["4", undefined, undefined, "0", '""', "0", "0"],
        ],
    ]
    config = [
        "9",
        string_type,
        [style],
        text_format,
        ["0"],
        "0",
        "1",
        "0",
        ["1", "0"],
        "0",
    ]
    position = deepcopy(button[3])
    position[1:5] = ["24", str(top), "274", str(top + 20)]
    for i in range(6, 12):
        position[i] = ["0", ["2", "-1", "6", "0"], ["2", "-1", "6", "0"]]
    raw = [
        "381ed624-9217-4e63-85db-c4c3cb87daae",
        element_id,
        config,
        position,
        ["14", f'"{name}"', "4294967295", "0", "0", "0"],
        ["0"],
    ]
    elements["tree"].append({"name": name, "type": "Field", "page": page})
    elements["data"][f"{page}/{name}"] = {
        "id": element_id,
        "ver": 27,
        "page": page,
        "prop": prop_name,
        "raw": raw,
    }


def add_field_labels(elements):
    """Populate captions in the same root-page coordinates as the fields."""
    (page,) = elements["data"]["-pages-"]
    for field, elem_id, ru, en, top in (
        ("ContractNumber", "7", "Номер договора", "Contract number", 10),
        ("Counterparty", "8", "Контрагент", "Counterparty", 54),
    ):
        field_raw = elements["data"][f"{page}/{field}Field"]["raw"]
        appearance = deepcopy(field_raw[2][2][0][0])
        appearance[11] = [
            "3",
            "0",
            ["0"],
            "0",
            "0",
            "0",
            "48312c09-257f-4b29-b280-284dd89efc1e",
        ]
        picture = ["4", "0", ["0"], '""', "-1", "-1", "1", "0", '""']
        decoration = ["8", "0", picture, picture, picture, "100", "2", "0", "0"]
        localized = ["1", "2", ['"ru"', f'"{ru}"'], ['"en"', f'"{en}"']]
        style = [
            appearance,
            "11",
            localized,
            "4",
            "1",
            "0",
            "0",
            "0",
            ["0", "0", "0"],
            "0",
            ["1", "0"],
            "1",
            decoration,
            "4",
            "0",
            "0",
            "0",
            "0",
            "0",
            "0",
            "0",
        ]
        name = field + "Label"
        position = deepcopy(field_raw[3])
        position[1:5] = ["24", str(top), "274", str(top + 20)]
        raw = [
            "0fc7e20d-f241-460c-bdf4-5ad88e5474a5",
            elem_id,
            ["3", style, ["0"]],
            position,
            ["14", f'"{name}"', "4294967295", "0", "0", "0"],
            ["0"],
        ]
        elements["tree"].append({"name": name, "type": "Label", "page": page})
        elements["data"][f"{page}/{name}"] = {
            "id": elem_id,
            "ver": 27,
            "page": page,
            "raw": raw,
        }
