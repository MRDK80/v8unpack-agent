"""Prepare isolated UT declarations with form captions read from the Designer export.

Run from the checkout with `python -m scripts.transfer_ut_form_titles_issue1048`.
The input manifest maps form UUIDs to the Designer XML path and the existing
declaration. The output contains copies of the chosen inputs and their manifest.
"""

import argparse
import json
import shutil
from io import StringIO
from pathlib import Path
from uuid import UUID

from v8unpack.container_reader import detect_format
from v8unpack.json_container_decoder import JsonContainerDecoder

from examples.ordinary_form_generator.native_locales import localized_text


def read_title_record(binary: Path) -> list:
    with binary.open("rb") as stream:
        container = detect_format(stream, 0)
        container.read(stream)
        serialized = b"".join(container.files["form"].data)

    text = serialized.decode("utf-8-sig")
    root, = JsonContainerDecoder().decode_file(StringIO(text, newline=""))
    return root[1][1][0]


def transfer_title(description: dict, record: list) -> dict:
    wire_title, = (text for language, text in record[2:] if language == '"ru"')
    title = localized_text(record)
    if description["title"] not in (title, wire_title[1:-1]):
        raise ValueError("declaration title differs from the native title and its escaped spelling")
    return description | {"title": title}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("export", type=Path, help="root of the Designer XML export")
    parser.add_argument("destination", type=Path, help="new directory for the copied declarations")
    parser.add_argument("forms", type=UUID, nargs="+")
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_bytes())
    destination = args.destination.resolve()
    cases = {}
    for uid in dict.fromkeys(map(str, args.forms)):
        row = manifest["forms"][uid]
        source = Path(row["source"])
        form_binary = args.export / Path(row["form"]).with_suffix("") / "Ext/Form.bin"
        declaration = json.loads(source.read_bytes())
        try:
            updated = transfer_title(declaration, read_title_record(form_binary))
        except ValueError as exc:
            raise ValueError(f"{uid} {source}: {exc}") from exc
        cases[uid] = (row, source, updated)

    destination.mkdir()
    forms = {}
    for uid, (row, source, updated) in cases.items():
        copied = destination / uid / source.name
        shutil.copytree(source.parent, copied.parent)
        copied.write_text(json.dumps(updated, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        forms[uid] = row | {"source": str(copied)}
    (destination / "inputs.json").write_text(
        json.dumps(manifest | {"forms": forms}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
