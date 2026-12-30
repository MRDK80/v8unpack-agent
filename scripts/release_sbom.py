"""Generate or verify a CycloneDX 1.6 JSON BOM for a checked distribution pair."""

import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path


def build_bom(directory: Path, sha: str) -> dict:
    if not re.fullmatch(r"[a-f0-9]{40}", sha):
        raise ValueError("Expected the full checkout Git SHA")
    raw = (directory / "inventory.json").read_bytes()
    inventory = json.loads(raw)
    properties = [
        {"name": "build:git-sha", "value": sha},
        {"name": "build:inventory-sha256", "value": hashlib.sha256(raw).hexdigest()},
        {"name": "build:python", "value": inventory["python"]},
        {"name": "build:platform", "value": inventory["platform"]},
    ]
    for extra, requirements in inventory["declared_only"].items():
        properties.append({"name": f"extra:declared-only:{extra}", "value": json.dumps(requirements)})

    components = []
    for kind, pattern in (("wheel", "*.whl"), ("sdist", "*.tar.gz")):
        (path,) = (directory / "dist").glob(pattern)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        artifact = inventory["artifacts"][kind]
        if artifact["mismatches"] or path.name != artifact["name"] or digest != artifact["sha256"]:
            raise ValueError(f"{kind} does not match the checked inventory")
        components.append({
            "type": "file", "name": path.name, "version": inventory["version"],
            "hashes": [{"alg": "SHA-256", "content": digest}],
        })

    groups = defaultdict(set)
    for row in inventory["packages"]:
        groups[(row["name"], row["version"])].add(row["group"])
    if not any("runtime" in memberships for memberships in groups.values()):
        raise ValueError("Missing runtime inventory")
    for (name, version), memberships in sorted(groups.items()):
        components.append({
            "type": "library", "name": name, "version": version,
            "purl": f"pkg:pypi/{name}@{version}",
            "scope": "required" if "runtime" in memberships else "excluded",
            "properties": [{"name": "build:group", "value": g} for g in sorted(memberships)],
        })
    return {
        "bomFormat": "CycloneDX", "specVersion": "1.6", "version": 1,
        "metadata": {
            "component": {
                "type": "library", "name": inventory["name"], "version": inventory["version"],
            },
            "properties": properties,
        },
        "components": components,
    }


def main() -> None:
    from cyclonedx.schema import SchemaVersion
    from cyclonedx.validation.json import JsonStrictValidator

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--sha", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    expected = build_bom(args.directory, args.sha)
    output = args.directory / "sbom.cdx.json"
    if args.check:
        data = output.read_text(encoding="utf-8")
    else:
        data = json.dumps(expected, indent=2) + "\n"
    validator = JsonStrictValidator(SchemaVersion.V1_6)
    if validator.validate_str(data) is not None:
        raise SystemExit("Invalid CycloneDX 1.6 JSON")
    if json.loads(data) != expected:
        raise SystemExit("SBOM does not match the expected build")
    if not args.check:
        output.write_text(data, encoding="utf-8")
    print("CycloneDX 1.6 OK", args.sha, len(expected["components"]), "components")


if __name__ == "__main__":
    main()
