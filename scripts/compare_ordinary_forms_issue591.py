"""Compare structural inventories of two extracted 0-27 ordinary forms."""

import argparse
import json
from collections import Counter
from pathlib import Path


def inventory(path: Path) -> dict:
    elements = json.loads(path.read_text(encoding="utf-8-sig"))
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("generated", type=Path)
    args = parser.parse_args()
    print(
        json.dumps(
            {
                "reference": inventory(args.reference),
                "generated": inventory(args.generated),
            },
            indent=2,
        )
    )
