"""Address ordinary pages by slot and colliding controls by native ID."""
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

from v8unpack import helper  # type: ignore[import-untyped]
from v8unpack.MetaDataObject.Form.FormElements27.FormElement import (  # type: ignore[import-untyped]
    FormItemTypes,
)
from v8unpack.MetaDataObject.Form.FormElements27.FormElements27 import (  # type: ignore[import-untyped]
    FormElements27,
)

from examples.ordinary_form_hello.create_from_scratch import quoted


def page_key(name: str, index: int) -> str:
    # '@' cannot occur in a declared identifier. The native page keeps its name.
    return name or f"@{index}"


def control_key(name: str, element_id: str, *, repeated: bool = False) -> str:
    return f"@{element_id}" if repeated or not name else name


def decode_addressed_elements(root: list, props: list) -> tuple[list, dict]:
    """Split a raw 0-27 form in place, keeping distinct records and native names."""
    renamed: list[tuple[list, int, str]] = []

    def address(record: list, slot: int, key: str) -> None:
        renamed.append((record, slot, record[slot]))
        record[slot] = quoted(key)

    def address_children(style: list, children: list) -> None:
        pages = style[FormElements27.Panel.pages_offset(style)]
        for index, page in enumerate(pages[2:2 + int(pages[1])]):
            if page[6] == '""':
                address(page, 6, page_key("", index))
        rows = children[1:1 + int(children[0])]
        names = Counter((child[-3][-5], child[-2][1].casefold()) for child in rows)
        for child in rows:
            name_record = child[-2]
            name = name_record[1]
            repeated = names[child[-3][-5], name.casefold()] > 1
            if repeated or (child[0] == FormItemTypes.CommandPanel.value and name == '""'):
                address(name_record, 1, control_key("", child[1]))
            if child[0] == FormItemTypes.Panel.value:
                address_children(child[2][1], child[-1])

    panel = root[1][2]
    decoder = FormElements27(SimpleNamespace(props=props, options={"auto_include": False}))
    try:
        address_children(panel[1][1], panel[2])
        tree, data = decoder.decode_elements(root)
        return tree, data
    finally:
        # The decoder retains the raw records. Restore their names after it indexes them.
        for record, slot, original in renamed:
            record[slot] = original


def recover_element_keys(raw_folder: Path, elements: dict) -> None:
    """Read the packed form before saby collapses records with the same path."""
    root, = helper.brace_file_read(str(raw_folder), "form")
    elements["tree"], elements["data"] = decode_addressed_elements(root, elements["props"])
