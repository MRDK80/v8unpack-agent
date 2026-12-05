"""Lossless saby dictionary keys for ordinary pages without a native name."""
from pathlib import Path
from types import SimpleNamespace

from v8unpack import helper  # type: ignore[import-untyped]
from v8unpack.MetaDataObject.Form.FormElements27.FormElements27 import (  # type: ignore[import-untyped]
    FormElements27,
)

from examples.ordinary_form_hello.create_from_scratch import quoted


def page_key(name: str, index: int) -> str:
    # '@' cannot occur in a declared identifier. The native page keeps its name.
    return name or f"@{index}"


def recover_page_keys(raw_folder: Path, elements: dict) -> None:
    """Decode from packed bytes before same-name page records collapse to one key."""
    root, = helper.brace_file_read(str(raw_folder), "form")
    unnamed = []

    def address_pages(style: list, children: list) -> None:
        pages = style[FormElements27.Panel.pages_offset(style)]
        for index, page in enumerate(pages[2:2 + int(pages[1])]):
            if page[6] == '""':
                unnamed.append(page)
                page[6] = quoted(page_key("", index))
        for child in children[1:1 + int(children[0])]:
            if child[0] == root[1][2][0]:
                address_pages(child[2][1], child[-1])

    panel = root[1][2]
    address_pages(panel[1][1], panel[2])
    decoder = FormElements27(SimpleNamespace(props=elements["props"], options={"auto_include": False}))
    elements["tree"], elements["data"] = decoder.decode_elements(root)
    # The decoder keeps references to the original records. Restore the actual
    # serialized names while retaining the distinct dictionary keys it created.
    for page in unnamed:
        page[6] = '""'
