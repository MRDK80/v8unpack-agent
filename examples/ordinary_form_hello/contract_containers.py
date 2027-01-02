"""Generate a nested contract panel and a command bar for a 0-27 research form."""

from copy import deepcopy
from dataclasses import dataclass
from uuid import uuid4

from examples.ordinary_form_hello.create_from_scratch import quoted

STANDARD_ACTION_ID = "fbe38877-b914-4fd5-8540-07dde06ba2e1"
_BSL_ACTION_ID = "e1692cc2-605b-4535-84dd-28440238746c"
DEFAULT_MENU_NAMESPACE = "b78f2e80-ec68-11d4-9dcf-0050bae2bc79"
ROOT_MENU_ID = 4
AUTO_ACTIONS_MENU_ID = 55
AUTO_GOTO_MENU_NAMESPACE = "875faa24-ba4b-4731-9f11-7a7cea99ef16"
AUTO_GOTO_MENU_ID = 6
_MENU_ID = DEFAULT_MENU_NAMESPACE
_SUBMENU_ACTION_ID = "c93a51ed-b2d1-47f1-948d-38373f8710af"
_SEPARATOR_ACTION_ID = "abde0c9a-18a6-4e0c-bbaa-af26b911b3e6"
_SEPARATOR_STYLE_ID = "9d0a2e40-b978-11d4-84b6-008048da06df"
_BUTTON_MENU_ROOT = ("31946946-0a9b-40a2-95cf-82f200778341", 0)


@dataclass(frozen=True)
class Command:
    name: str
    title: str | dict[str, str]
    action: str | list | None = None
    display: int = 0
    kind: str = "action"
    commands: tuple["Command", ...] = ()
    override_title: bool = True
    action_title: str | dict[str, str] | None = None
    menu_id: int | None = None
    menu_namespace: str = DEFAULT_MENU_NAMESPACE
    auto_menu: str | None = None
    tooltip: str | dict[str, str] | None = None
    picture: list | None = None
    go_to_item_type: int = 7
    bsl_caption_records: tuple[str | dict[str, str], str | dict[str, str]] | None = None
    bsl_auxiliary: tuple[int, int, int] | None = None
    bsl_trailer: int = 0
    platform_fill_after: int | None = None
    platform_go_to_placement: bool = False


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
        (Command("PrintNumber", "Print number", "PrintContractNumber"),),
    )


def command_bar_record(style, placement, name, element_id, commands: tuple[Command, ...], *,
                       auto_fill=False, action_source=0, button_alignment=2, button_frame_flags=7, secondary=False,
                       leading_commands=0):
    """Make actions and menu entries in declaration order, linked by UUID."""
    commands = tuple(
        command if isinstance(command, Command) else Command(
            *command[:4],
            override_title=command[4] if len(command) == 6 else True,
            action_title=command[5] if len(command) == 6 else None,
        )
        for command in commands
    )
    command_records = _command_records(commands, auto_fill=auto_fill, leading_commands=leading_commands)
    # The style and placement match a horizontal bar with custom actions.
    style = deepcopy(style)
    style[9] = [3, 4, [0]]
    style[11] = [3, 0, [0], button_frame_flags, 1, 0, "00000000-0000-0000-0000-000000000000"]
    properties = [
        style,
        9,
        2,
        int(auto_fill),
        button_alignment,
        int(secondary),
        1,
        command_records,
        _MENU_ID,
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


def button_menu_records(commands: tuple[Command, ...]) -> list:
    """Make the command collection stored in a button with a dropdown menu."""
    return _command_records(commands, button_menu=True)


def _command_records(commands: tuple[Command, ...], *, auto_fill: bool = False,
                     leading_commands: int = 0, button_menu: bool = False) -> list:
    bar_id = str(uuid4())
    actions: list[list] = []
    menus: list[list] = []
    written_menus: set[tuple[str, int]] = set()
    root = _BUTTON_MENU_ROOT if button_menu else (DEFAULT_MENU_NAMESPACE, ROOT_MENU_ID)
    allocated = {root}
    if auto_fill:
        allocated.add((DEFAULT_MENU_NAMESPACE, AUTO_ACTIONS_MENU_ID))

    def reserve_ids(entries: tuple[Command, ...]) -> None:
        for command in entries:
            if command.menu_id is not None:
                allocated.add((command.menu_namespace, command.menu_id))
            reserve_ids(command.commands)

    reserve_ids(commands)

    def add_menu(entries: tuple[Command, ...], namespace: str, menu_id: int, *, automatic_group: bool = False,
                 go_to_group: bool = False, platform_fill_after: int | None = None,
                 platform_go_to_placement: bool = False) -> None:
        key = namespace, menu_id
        if key in written_menus:
            return
        written_menus.add(key)
        menu = [5, namespace, menu_id, int(automatic_group or go_to_group or platform_fill_after is not None), len(entries)]
        menus.append(menu)
        is_root = key == root
        position = leading_commands if is_root and auto_fill else -1
        if platform_fill_after is not None:
            position = platform_fill_after
        elif go_to_group:
            position = len(entries)
        elif automatic_group:
            position = 0
        tail = [position, 0, [0]]
        for command in entries:
            command_id = str(uuid4())
            item_id = len(actions) + 1
            caption = localized(command.title) if command.title else [1, 0]
            role = 0
            child_id = None
            link_to_actions = command.auto_menu == "actions"
            link_to_go_to = command.auto_menu == "goTo"
            if command.kind == "submenu":
                role = 1
                child_namespace = command.menu_namespace
                if link_to_actions:
                    child_id = AUTO_ACTIONS_MENU_ID
                elif command.menu_id is not None:
                    child_id = command.menu_id
                else:
                    child_id = ROOT_MENU_ID + len(menus)
                    while (child_namespace, child_id) in allocated:
                        child_id += 1
                    allocated.add((child_namespace, child_id))
                payload = [4, child_namespace, child_id, [1, 99, namespace, menu_id, 1], 0, 0]
                definition = [6, command_id, 1, _SUBMENU_ACTION_ID, payload, 0]
            elif command.kind == "separator":
                role = 2
                definition = [6, command_id, 1, _SEPARATOR_ACTION_ID, [1, _SEPARATOR_STYLE_ID, 0], 0]
            elif isinstance(command.action, str):
                handler = quoted(command.action)
                picture = [4, 0, [0], '""', -1, -1, 1, 0, '""']
                action_caption = caption
                if command.action_title is not None:
                    action_caption = localized(command.action_title) if command.action_title else [1, 0]
                presentation = [1, handler, action_caption, caption, caption, picture, [0, 0, 0]]
                flags = 0
                overrides: list = []
                if command.bsl_caption_records is not None:
                    flags |= 6
                    overrides.extend(localized(record) if record else [1, 0]
                                     for record in command.bsl_caption_records)
                elif command.tooltip is not None:
                    flags |= 2  # Use the explicit tooltip, including an empty one.
                    overrides.append(localized(command.tooltip) if command.tooltip else [1, 0])
                if command.picture is not None:
                    flags |= 1
                    overrides.append(command.picture)
                if command.bsl_auxiliary is not None:
                    flags |= 8
                    overrides.append(list(command.bsl_auxiliary))
                definition = [7, command_id, 1, _BSL_ACTION_ID, [3, handler, presentation],
                              flags, *overrides, command.bsl_trailer]
            else:
                definition = [6, command_id, 1, STANDARD_ACTION_ID, command.action, 0]
            item = [8, quoted(command.name), 0, 1, caption, int(role != 2 and command.override_title), bar_id, item_id, "1e2",
                    role, command.display, 1, 0, int(not button_menu), 0, 0]
            if automatic_group:
                item[2], item[5], item[13] = 1, 0, 0
            if link_to_actions:
                item[3], item[5], item[8], item[13] = 0, 0, "99", 0
                tail = [leading_commands, 1, bar_id, item_id, [1, bar_id, item_id, 0]]
            static_go_to_anchor = platform_go_to_placement and (
                child_id == AUTO_GOTO_MENU_ID and command.menu_namespace == AUTO_GOTO_MENU_NAMESPACE
            )
            if link_to_go_to or static_go_to_anchor:
                if static_go_to_anchor or command.go_to_item_type == 8:
                    item[3], item[8], item[13] = 0, "99", 0
                else:
                    item = [7, quoted(command.name), 0, 0, caption, 0, bar_id, item_id, "99", 1,
                            command.display, 1, 0]
                tail = [position if static_go_to_anchor else leading_commands,
                        1, bar_id, item_id, [1, bar_id, item_id, 1]]
            actions.append(definition)
            menu.extend([command_id, item])
            if child_id is not None:
                add_menu(command.commands, child_namespace, child_id, automatic_group=link_to_actions,
                         go_to_group=link_to_go_to, platform_fill_after=command.platform_fill_after,
                         platform_go_to_placement=command.platform_go_to_placement)
        menu.append(tail)

    add_menu(commands, *root)
    return [5, bar_id, len(actions) + 1, 1, len(actions), *actions, len(menus), *menus]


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
