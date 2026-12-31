"""Rebuild UT forms with the submenu identities and hint records audited in #1052."""

from __future__ import annotations

import json
import shutil
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from v8unpack.v8unpack import build, extract

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_generator.page_keys import recover_element_keys
from examples.ordinary_form_hello.create_from_scratch import write as write_wire

ROOT_MENU = ("b78f2e80-ec68-11d4-9dcf-0050bae2bc79", "4")
SUBMENU = "c93a51ed-b2d1-47f1-948d-38373f8710af"
PANEL = "ДействияФормы"


def read(path):
    return json.loads(path.read_bytes())


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def controls(nodes):
    for node in nodes:
        yield node
        for field in ("pages", "controls"):
            yield from controls(node.get(field, ()))


def submenus(commands, path=()):
    for item in commands:
        if item.get("kind") == "submenu":
            item_path = (*path, item["name"])
            yield "/".join(item_path), item
            yield from submenus(item["commands"], item_path)


def prepare_declaration(source, destination, menu_targets):
    document = read(source)
    panel, = (
        node for node in controls(document["pages"])
        if node.get("name") == PANEL and node["kind"] == "commandPanel"
    )
    if panel.get("autoFill") is not False:
        raise ValueError(f"{source}: expected a static {PANEL} panel")
    menus = list(submenus(panel["commands"]))
    for path, (namespace, number) in menu_targets.items():
        item, = (item for name, item in menus if name == path)
        item["menuId"] = int(number)
        if namespace != ROOT_MENU[0]:
            item["menuNamespace"] = namespace
        else:
            item.pop("menuNamespace", None)
    destination.mkdir()
    for path in source.parent.iterdir():
        if path.is_file() and path != source:
            shutil.copyfile(path, destination / path.name)
    declaration = destination / source.name
    write(declaration, document)
    return declaration


def menu_definitions(elements):
    panel, = (
        value["raw"] for key, value in elements["data"].items()
        if key.rsplit("/", 1)[-1] == PANEL
    )
    properties = panel[2][1]
    if panel[0] != "e69bf21d-97b2-4f37-86db-675aea9ec2cb" or properties[3] != "0":
        raise ValueError(f"expected a static {PANEL} panel in the generated form")
    section = properties[7]
    end = 5 + int(section[4])
    definitions = {action[1]: action for action in section[5:end]}
    menus = {(menu[1], menu[2]): menu for menu in section[end + 1:]}

    def visit(key, path, ancestors):
        if key in ancestors:
            raise ValueError(f"cyclic menu at {'/'.join(path)}")
        menu = menus[key]
        for action_id, item in zip(menu[5:-1:2], menu[6:-1:2], strict=True):
            if item[9] != "1":
                continue
            action = definitions[action_id]
            if action[3] != SUBMENU or action[4][0] != "4":
                raise ValueError(f"unsupported submenu action at {'/'.join(path)}")
            name = item[1][1:-1].replace('""', '"')
            item_path = (*path, name)
            yield "/".join(item_path), action
            target = tuple(action[4][1:3])
            if target in menus:
                yield from visit(target, item_path, (*ancestors, key))

    return list(visit(ROOT_MENU, (), ()))


def apply_caption_records(elements, hints):
    menus = menu_definitions(elements)
    patched = 0
    for path, entry in hints.items():
        action, = (action for name, action in menus if name == path)
        if action[4][1:3] != entry["target"]:
            raise ValueError(f"generated submenu identity differs at {path}")
        override = entry.get("captionOverride")
        if override is None:
            continue
        flags, *records, trailer = override["tail"]
        if flags not in ("2", "6") or len(records) != {"2": 1, "6": 2}[flags]:
            raise ValueError(f"unsupported submenu caption override at {path}")
        if override["tag"] != "7" or trailer not in ("0", "1", "2") or action[5:] != ["0"]:
            raise ValueError(f"unsupported submenu definition at {path}")
        # The audited caption fields belong to the action, separate from the item text.
        action[0] = override["tag"]
        action[5:] = override["tail"]
        patched += 1
    return patched


def transfer(source, output, metadata_root, hints, preserved_menu_ids):
    output.mkdir()
    if hints.keys() & preserved_menu_ids.keys():
        raise ValueError(f"{source}: menu cannot be both corrected and preserved")
    menu_targets = {name: entry["target"] for name, entry in hints.items()} | preserved_menu_ids
    declaration = prepare_declaration(source, output / "input", menu_targets)
    scratch = output / "generation"
    artifact = generate(declaration, scratch, metadata_root)
    final = output / "form.epf"
    # Preserve the generated declaration and its first round trip for comparison.
    original_source = scratch / "source"
    original_repeat = scratch / "repeat"
    element_file, = original_source.glob("Form/*/Form.elem.json")
    element_path = element_file.relative_to(original_source)
    elements = read(element_file)
    patched = apply_caption_records(elements, hints)
    if not patched:
        shutil.copyfile(artifact, final)
        return patched

    stage = output / "source"
    shutil.copytree(original_source, stage)
    write(stage / element_path, elements)
    repeat = output / "repeat"
    options = {"auto_include": False}
    build(str(stage), str(final), processes=1, options=options)
    if any("@" in key for key in elements["data"]):
        with TemporaryDirectory() as work:
            extract(str(final), str(repeat), processes=1, options=options, temp_dir=work)
            form_id = read((repeat / element_path).with_name("Form.id.json"))["uuid"]
            recovered = read(repeat / element_path)
            recover_element_keys(Path(work) / "decode_stage_1" / "0" / f"{form_id}.0", recovered)
            write_wire(repeat / element_path, recovered)
    else:
        extract(str(final), str(repeat), processes=1, options=options)
    expected = read(original_repeat / element_path)
    apply_caption_records(expected, hints)
    if read(repeat / element_path) != expected:
        raise ValueError("the submenu caption records did not round-trip")
    for path in original_repeat.rglob("*"):
        relative = path.relative_to(original_repeat)
        if path.is_file() and relative != element_path and path.read_bytes() != (repeat / relative).read_bytes():
            raise ValueError(f"the submenu caption transfer changed {relative}")
    return patched


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("metadata_root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = read(args.manifest)
    for uid, case in cases.items():
        if str(UUID(uid)) != uid:
            raise ValueError(f"invalid form identity: {uid}")
        source_hash = sha256(Path(case["designer"]).read_bytes()).hexdigest()
        if source_hash != case["designerSha256"]:
            raise ValueError(f"the audited Designer form changed: {uid}")
    args.output.mkdir()
    for uid, case in cases.items():
        patched = transfer(
            Path(case["source"]), args.output / uid, args.metadata_root, case["hints"],
            case.get("preservedMenuIds", {}),
        )
        print(f"{uid}: {len(case['hints'])} submenu references, {patched} explicit captions", flush=True)


if __name__ == "__main__":
    main()
