"""Compare the five ordinary forms in two Designer XML dumps of button.cf."""

import argparse
from pathlib import Path

from scripts.verify_ordinary_form_roundtrip_issue569 import (
    normalized_module,
    read_designer_streams,
)

TARGET = Path("Catalogs/Справочник1/Forms/ФормаЭлемента1/Ext/Form.bin")


def verify(original: Path, rebuilt: Path, expected_module: Path) -> None:
    paths = {path.relative_to(original) for path in original.rglob("Form.bin")}
    actual = {path.relative_to(rebuilt) for path in rebuilt.rglob("Form.bin")}
    if paths != actual or TARGET not in paths or len(paths) != 5:
        raise ValueError("Expected the same five ordinary forms in both configurations")
    for path in sorted(paths):
        before, old_module = read_designer_streams(original / path)
        after, new_module = read_designer_streams(rebuilt / path)
        if path == TARGET:
            # This fixture has a 0-27 form with all three initial buttons at the root.
            controls = after[0][1][2][2]
            if len(controls) != 5 or controls[0] != "4":
                raise ValueError("Expected four controls after inserting the button")
            inserted = controls.pop()
            if (
                inserted[4][1] != '"ProbeButton"'
                or inserted[2][1][2][2][1] != '"Probe button"'
                or inserted[2][2][1][2][1] != '"ProbeClick"'
            ):
                raise ValueError("Button name, caption or click handler differs")
            controls[0] = "3"
            wanted = normalized_module(expected_module.read_bytes())
        else:
            wanted = normalized_module(old_module)
        if before != after or wanted != normalized_module(new_module):
            raise ValueError(f"Unexpected layout or module in {path}")
    print("ProbeButton -> ProbeClick; expected module; four other forms unchanged")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("rebuilt", type=Path)
    parser.add_argument("expected_module", type=Path)
    args = parser.parse_args()
    verify(args.original, args.rebuilt, args.expected_module)
