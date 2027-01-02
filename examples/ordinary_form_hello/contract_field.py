"""Generate a bound ordinary string field for the contract-card probe."""

from copy import deepcopy

from examples.ordinary_form_hello.create_from_scratch import quoted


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
    placement = deepcopy(button[3])
    placement[1:5] = ["24", str(top), "274", str(top + 20)]
    for i in range(6, 12):
        placement[i] = ["0", ["2", "-1", "6", "0"], ["2", "-1", "6", "0"]]
    raw = field_record(button[2][1][0], placement, name, element_id, string_type)
    elements["tree"].append({"name": name, "type": "Field", "page": page})
    elements["data"][f"{page}/{name}"] = {
        "id": element_id,
        "ver": 27,
        "page": page,
        "prop": prop_name,
        "raw": raw,
    }


def input_field_style(style):
    """Build the common neutral presentation record for ordinary field editors."""
    # Foundation of the widget's version-16 appearance record.
    appearance = deepcopy(style)
    appearance[16] = "0"
    appearance[11] = ["3", "1", ["-18"], "0", "0", "0"]
    picture = ["4", "0", ["0"], '""', "-1", "-1", "1", "0", '""']
    undefined = ['"U"']
    return [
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


def field_record(
    style, placement, name, element_id, pattern, *, open_button=None, choice_button=None, clear_button=None,
    choice_from_list=False, mask="", multiline=False,
):
    """Build the input-field record with the declared value pattern."""
    style = input_field_style(style)
    # The field appearance and its text-format object both carry the mask.
    # The ordinary client reads and applies the text-format value.
    mask_wire = quoted(mask)
    style[21] = mask_wire
    undefined = ['"U"']
    if any(atom[0] == '"#"' for atom in pattern[1:]):
        style[7], style[8], style[10], style[17] = "1", str(int(len(pattern) > 2)), "1", "4"
        if len(pattern) > 2:
            style[17] = "0"
    if len(pattern) == 2 and pattern[1][0] == '"N"':
        qualifiers = pattern[1][1:]
        style[4], style[7], style[22] = "0", "1", "1"
        style[14:18] = [*(qualifiers or [15, 0, 0]), 2]
    if len(pattern) == 2 and pattern[1][0] == '"D"':
        style[4], style[7], style[22] = "0", "1", "2"
    if choice_button is not None:
        style[7] = str(int(choice_button))
    if clear_button is not None:
        style[8] = str(int(clear_button))
    if open_button is not None:
        style[10] = str(int(open_button))
    text_format = [
        "1",
        [
            "9a7643d2-19e9-45e2-8893-280bc9195a97",
            ["4", undefined, undefined, str(int(multiline)), mask_wire, "0", "0"],
        ],
    ]
    config = [
        "9",
        pattern,
        [style],
        text_format,
        ["0"],
        "0",
        "1",
        "0",
        ["1", "0"],
        str(int(choice_from_list)),
    ]
    return [
        "381ed624-9217-4e63-85db-c4c3cb87daae",
        element_id,
        config,
        placement,
        ["14", quoted(name), "4294967295", "0", "0", "0"],
        ["0"],
    ]


def add_field_labels(elements):
    """Populate captions in the same root-page coordinates as the fields."""
    (page,) = elements["data"]["-pages-"]
    for field, elem_id, ru, en, top in (
        ("ContractNumber", "7", "Номер договора", "Contract number", 10),
        ("Counterparty", "8", "Контрагент", "Counterparty", 54),
    ):
        field_raw = elements["data"][f"{page}/{field}Field"]["raw"]
        name = field + "Label"
        placement = deepcopy(field_raw[3])
        placement[1:5] = ["24", str(top), "274", str(top + 20)]
        caption = ["1", "2", ['"ru"', quoted(ru)], ['"en"', quoted(en)]]
        raw = label_record(field_raw[2][2][0][0], placement, name, elem_id, caption)
        elements["tree"].append({"name": name, "type": "Label", "page": page})
        elements["data"][f"{page}/{name}"] = {
            "id": elem_id,
            "ver": 27,
            "page": page,
            "raw": raw,
        }


LABEL_ID = "0fc7e20d-f241-460c-bdf4-5ad88e5474a5"


def label_record(style, placement, name, element_id, caption, *, image=None, picture_position: int = 1):
    """Build a static ordinary label."""
    appearance = deepcopy(style)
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
    decoration = ["8", "0", image if image is not None else picture, picture, picture, "100", "2", "0", "0"]
    style = [
        appearance,
        "11",
        caption,
        "4",
        "1",
        "0",
        "0",
        "0",
        ["0", "0", "0"],
        "0",
        ["1", "0"],
        str(picture_position),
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
    return [
        LABEL_ID,
        element_id,
        ["3", style, ["0"]],
        placement,
        ["14", quoted(name), "4294967295", "0", "0", "0"],
        ["0"],
    ]
