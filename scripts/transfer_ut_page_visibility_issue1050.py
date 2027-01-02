"""Transfer initial visibility and optionally availability to an isolated UT declaration."""

import argparse
import json
from io import StringIO
from pathlib import Path
from shutil import copytree

from v8unpack.container_reader import detect_format
from v8unpack.json_container_decoder import JsonContainerDecoder
from v8unpack.MetaDataObject.Form.FormElements27.Panel import Panel

PANEL_TYPE = "09ccdc77-ea1a-4a6d-ab1c-3435eada2433"


def native_panel_rows(form_bin, panel_name):
    with form_bin.open("rb") as stream:
        container = detect_format(stream, 0)
        container.read(stream)
        form_text = b"".join(container.files["form"].data).decode("utf-8-sig")
    decoder = JsonContainerDecoder(src_dir=str(form_bin.parent), file_name="form")
    form, = decoder.decode_file(StringIO(form_text, newline=""))

    def find_panels(panel):
        children = panel[-1]
        for control in children[1:1 + int(children[0])]:
            if control[0].lower() == PANEL_TYPE:
                if control[-2][1] == f'"{panel_name}"':
                    yield control
                yield from find_panels(control)

    panel, = find_panels(form[1][2])
    style = panel[2][1]
    pages = style[Panel.pages_offset(style)]
    return pages[2:2 + int(pages[1])]


def declaration_panels(container):
    for page in container["pages"]:
        for control in page["controls"]:
            if control["kind"] == "panel":
                yield control
                yield from declaration_panels(control)


def transfer(form_bin, panel_name, page_name, description, output, *, include_availability=False):
    document = json.loads(description.read_bytes())
    panel, = (panel for panel in declaration_panels(document) if panel["name"] == panel_name)
    pages = panel["pages"]
    native_pages = native_panel_rows(form_bin, panel_name)
    if [row[6] for row in native_pages] != [f'"{page["name"]}"' for page in pages]:
        raise ValueError(f"Page order differs in panel {panel_name!r}")
    (page, row), = (
        (page, row) for page, row in zip(pages, native_pages, strict=True) if page["name"] == page_name
    )
    # Page record v3 stores visibility in field 4 and availability in field 5.
    if row[0] != "3" or row[4] not in {"0", "1"}:
        raise ValueError(f"Unknown visibility record for {panel_name}/{page_name}")
    page["visible"] = row[4] == "1"
    if include_availability:
        if row[5] not in {"0", "1"}:
            raise ValueError(f"Unknown availability record for {panel_name}/{page_name}")
        page["enabled"] = row[5] == "1"

    if output.resolve().is_relative_to(description.parent.resolve()):
        raise ValueError("The output directory must be outside the input directory")
    copytree(description.parent, output)
    (output / description.name).write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    return page["visible"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("form_bin", type=Path, help="Designer form export")
    parser.add_argument("description", type=Path, help="existing generator input")
    parser.add_argument("panel", help="unambiguous name of a nested panel")
    parser.add_argument("page", help="name of the page in that panel")
    parser.add_argument("output", type=Path, help="new directory for the declaration and its assets")
    parser.add_argument("--include-availability", action="store_true", help="also transfer initial availability")
    args = parser.parse_args()
    visible = transfer(
        args.form_bin, args.panel, args.page, args.description, args.output,
        include_availability=args.include_availability,
    )
    print(f"{args.panel}/{args.page}: visible={str(visible).lower()}")


if __name__ == "__main__":
    main()
