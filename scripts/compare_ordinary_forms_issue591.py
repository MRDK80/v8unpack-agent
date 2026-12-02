"""Compare structural inventories of two extracted 0-27 ordinary forms."""

import argparse
import json
from collections import Counter
from pathlib import Path


def inventory(path: Path | dict) -> dict:
    elements = json.loads(path.read_text(encoding="utf-8-sig")) if isinstance(path, Path) else path
    counts: Counter[str] = Counter()

    def visit(nodes: list[dict]) -> None:
        for node in nodes:
            counts[node["type"]] += 1
            visit(node.get("child", []))

    visit(elements["tree"])
    page_lists = [
        v for k, v in elements["data"].items() if k.split("/")[-1] == "-pages-"
    ]
    return {
        "element_count": sum(counts.values()),
        "types": dict(sorted(counts.items())),
        "pages": sum(map(len, page_lists)),
        "field_bindings": sum(
            isinstance(record, dict) and bool(record.get("prop"))
            for record in elements["data"].values()
        ),
    }


def structure(elements: dict) -> tuple:
    def children(nodes: list[dict]) -> list:
        return [
            (n["name"], n["type"], n.get("page"), children(n.get("child", [])))
            for n in nodes
        ]

    pages = {
        key: value
        for key, value in elements["data"].items()
        if key.split("/")[-1] == "-pages-"
    }
    return children(elements["tree"]), pages


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("generated", type=Path)
    parser.add_argument(
        "--require-same-structure",
        action="store_true",
        help="Also compare the ordered named hierarchy and the pages of every panel",
    )
    args = parser.parse_args()
    reference, generated = (
        json.loads(path.read_text(encoding="utf-8-sig"))
        for path in (args.reference, args.generated)
    )
    report = {"reference": inventory(reference), "generated": inventory(generated)}
    matches = True
    if args.require_same_structure:
        expected_tree, expected_pages = structure(reference)
        actual_tree, actual_pages = structure(generated)
        comparison = {
            "ordered_elements_match": actual_tree == expected_tree,
            "ordered_pages_per_panel_match": actual_pages == expected_pages,
        }
        report["structure"] = comparison
        matches = all(comparison.values())
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if matches else 1)
