"""Generate a nested contract panel and a command bar for a 0-27 research form."""

from copy import deepcopy
from uuid import uuid4

from examples.ordinary_form_hello.create_from_scratch import quoted

STANDARD_ACTION_ID = "fbe38877-b914-4fd5-8540-07dde06ba2e1"


def position(left, top, right, bottom):
    """Fixed rectangle with no links to other controls."""
    free = [0, [2, -1, 6, 0], [2, -1, 6, 0]]
    return [
        8,
        left,
        top,
        right,
        bottom,
        1,
        *[deepcopy(free) for _ in range(6)],
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        2,
        3,
        1,
        1,
    ]


def localized(text):
    if isinstance(text, dict):
        return [1, len(text), *([quoted(language), quoted(caption)] for language, caption in text.items())]
    return [1, 2, ['"en"', quoted(text)], ['"ru"', quoted(text)]]


def command_bar(style, element_id):
    """Connect the command definition and the visible item by their UUID."""
    return command_bar_record(
        style,
        position(8, 160, 392, 187),
        "ContractCommands",
        element_id,
        [("PrintNumber", "Print number", "PrintContractNumber", 0)],
    )


def command_bar_record(style, placement, name, element_id, commands, *, auto_fill=False, action_source=0):
    """Make actions and menu entries in declaration order, linked by UUID."""
    bar_id = str(uuid4())
    menu_type = "b78f2e80-ec68-11d4-9dcf-0050bae2bc79"
    actions = []
    items = []
    for item_id, command in enumerate(commands, start=1):
        item_name, title, action, display = command[:4]
        override_title, action_title = command[4:] if len(command) == 6 else (True, None)
        command_id = str(uuid4())
        caption = localized(title) if title else [1, 0]
        if isinstance(action, str):
            handler = quoted(action)
            picture = [4, 0, [0], '""', -1, -1, 1, 0, '""']
            action_caption = caption
            if action_title is not None:
                action_caption = localized(action_title) if action_title else [1, 0]
            presentation = [1, handler, action_caption, caption, caption, picture, [0, 0, 0]]
            definition = [7, command_id, 1, "e1692cc2-605b-4535-84dd-28440238746c",
                          [3, handler, presentation], 0, 0]
        else:
            definition = [6, command_id, 1, STANDARD_ACTION_ID, action, 0]
        actions.append(definition)
        item = [8, quoted(item_name), 0, 1, caption, int(override_title), bar_id, item_id, "1e2", 0, display, 1, 0, 1, 0, 0]
        items.extend([command_id, item])
    menu = [5, menu_type, 4, 0, len(actions), *items, [0 if auto_fill else -1, 0, [0]]]
    commands = [5, bar_id, len(actions) + 1, 1, len(actions), *actions, 1, menu]
    # The style and placement match a horizontal bar with custom actions.
    style = deepcopy(style)
    style[9] = [3, 4, [0]]
    style[11] = [3, 0, [0], 7, 1, 0, "00000000-0000-0000-0000-000000000000"]
    properties = [
        style,
        9,
        2,
        int(auto_fill),
        2,
        0,
        1,
        commands,
        menu_type,
        4,
        "9d0a2e40-b978-11d4-84b6-008048da06df" if auto_fill else "99f41f27-42ec-4568-b813-3c76fe526d07",
        0 if auto_fill else 1,
        0,
        0,
    ]
    return [
        "e69bf21d-97b2-4f37-86db-675aea9ec2cb",
        element_id,
        [2, properties],
        placement,
        [14, quoted(name), action_source, 0, 0, 0],
        [0],
    ]


def add_contract_containers(form, elements, command=False):
    """Wrap the existing field and optionally replace the root button with a bar."""
    tree = elements["tree"]
    data = elements["data"]
    controls = [node for node in tree if node["type"] != "Button"]
    (root_page,) = data["-pages-"]
    panel = "ContractPanel"
    inner_page = "Details"
    prefix = f"{root_page}/{panel}"
    page_path = f"{prefix}/{inner_page}"
    identifiers = [
        int(entry["id"])
        for entry in data.values()
        if isinstance(entry, dict) and "id" in entry
    ]
    panel_id = str(max(identifiers) + 1)
    root_raw = form["form"][0][0][1][2]
    base = deepcopy(root_raw[1])
    raw = [
        root_raw[0],
        panel_id,
        base,
        position(8, 36, 392, 139),
        [14, f'"{panel}"', 4294967295, 0, 0, 0],
        ["Дочерние элементы отдельно"],
    ]
    data[prefix] = {"id": panel_id, "ver": 27, "page": root_page, "raw": raw}
    page = deepcopy(data[root_page])
    page["raw"][1] = localized(inner_page)
    page["raw"][6] = f'"{inner_page}"'
    page["info"] = [
        [2, 0, 1, 1, 1, 0, 0, 0, 0],
        [2, 0, 0, 1, 2, 0, 0, 0, 0],
        [2, 384, 1, 1, 3, 0, 0, 0, 0],
        [2, 103, 0, 1, 4, 0, 0, 0, 0],
    ]
    data[page_path] = page
    data[f"{prefix}/-pages-"] = [inner_page]
    for node in controls:
        name = node["name"]
        old_key = f"{root_page}/{name}"
        data[f"{page_path}/{name}"] = control = data.pop(old_key)
        control["page"] = page_path
        counterparty = "Counterparty" in name
        top = 52 if counterparty else 16
        left, right = (125, 360) if node["type"] == "Field" else (12, 118)
        control["raw"][3] = position(left, top, right, top + 22)
        node["page"] = inner_page
        tree.remove(node)
    tree.append({"type": "Panel", "name": panel, "page": root_page, "child": controls})
    if command:
        (button,) = (node for node in tree if node["type"] == "Button")
        old = data.pop(f"{root_page}/{button['name']}")
        bar = "ContractCommands"
        tree[tree.index(button)] = {
            "name": bar,
            "type": "CommandPanel",
            "page": root_page,
        }
        data[f"{root_page}/{bar}"] = {
            "id": old["id"],
            "ver": 27,
            "page": root_page,
            "raw": command_bar(base[1][0], old["id"]),
        }
