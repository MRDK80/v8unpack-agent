"""Transfer the native hint for the UT report command confirmed in #1057."""

from argparse import ArgumentParser
from io import StringIO
from pathlib import Path
from shutil import copytree

from v8unpack.container_reader import detect_format
from v8unpack.json_container_decoder import JsonContainerDecoder

from scripts.transfer_ut_menu_hints_issue1052 import (
    PANEL,
    ROOT_MENU,
    controls,
    read,
    write,
)
from scripts.transfer_ut_static_menu_issue1051 import decode, localized

COMMAND = "Заголовок"
HANDLER = "ДействияФормыЗаголовок"
PANEL_TYPE = "e69bf21d-97b2-4f37-86db-675aea9ec2cb"
BSL_ACTION_TYPE = "e1692cc2-605b-4535-84dd-28440238746c"


def native_hint(form_bin: Path) -> tuple[dict[str, str], dict[str, str]]:
    with form_bin.open("rb") as stream:
        container = detect_format(stream, 0)
        container.read(stream)
        form_text = b"".join(container.files["form"].data).decode("utf-8-sig")
    decoder = JsonContainerDecoder(src_dir=str(form_bin.parent), file_name="form")
    form, = decoder.decode_file(StringIO(form_text, newline=""))
    children = form[1][2][-1]
    panel, = (node for node in children[1:1 + int(children[0])]
              if node[0] == PANEL_TYPE and decode(node[-2][1]) == PANEL)
    properties = panel[2][1]
    if properties[3] != "0":
        raise ValueError(f"Expected a static {PANEL} panel")
    section = properties[7]
    end = 5 + int(section[4])
    menu, = (menu for menu in section[end + 1:] if tuple(menu[1:3]) == ROOT_MENU)
    (action_id, item), = ((key, item) for key, item in zip(menu[5:-1:2], menu[6:-1:2], strict=True)
                         if decode(item[1]) == COMMAND)
    action, = (action for action in section[5:end] if action[1] == action_id)
    version, _, _, action_type, payload, *overrides = action
    if (item[5] != "0" or item[9] != "0" or version != "6" or overrides != ["0"]
            or action_type != BSL_ACTION_TYPE or payload[:2] != ["3", f'"{HANDLER}"']):
        raise ValueError(f"Unexpected native command record at {PANEL}/{COMMAND}")
    # This native v6 action has no explicit override and all three texts agree.
    action_title, button_title, hint = payload[2][2:5]
    if action_title != button_title or button_title != hint:
        raise ValueError(f"Native action texts differ at {PANEL}/{COMMAND}")
    title = localized(item[4])
    tooltip = localized(hint)
    if not title or not tooltip or not tooltip.get("ru"):
        raise ValueError(f"Missing native caption or Russian hint at {PANEL}/{COMMAND}")
    return title, tooltip


def transfer(form_bin: Path, source: Path, output: Path) -> None:
    title, tooltip = native_hint(form_bin)
    declaration = read(source)
    panel, = (node for node in controls(declaration["pages"])
              if node.get("kind") == "commandPanel" and node.get("name") == PANEL)
    command, = (item for item in panel["commands"] if item["name"] == COMMAND)
    if (panel.get("autoFill") is not False or command.get("handler") != HANDLER
            or command.get("title") != title or command.get("overrideTitle") is not False
            or "tooltip" in command):
        raise ValueError(f"Unexpected declaration at {PANEL}/{COMMAND}")
    command["tooltip"] = tooltip
    if output.resolve().is_relative_to(source.parent.resolve()):
        raise ValueError("The output directory must be outside the input directory")
    copytree(source.parent, output)
    write(output / source.name, declaration)


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("form_bin", type=Path, help="Designer export of the report drill-down form")
    parser.add_argument("description", type=Path, help="existing generator input")
    parser.add_argument("output", type=Path, help="new directory for the declaration and its assets")
    args = parser.parse_args()
    transfer(args.form_bin, args.description, args.output)


if __name__ == "__main__":
    main()
