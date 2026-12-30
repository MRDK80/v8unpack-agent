"""Audit one locally built distribution pair in a dedicated Python 3.12 venv."""

import argparse
import hashlib
import json
import platform
import sys
import tarfile
import zipfile
from collections import Counter, deque
from email.parser import BytesHeaderParser
from importlib.metadata import distribution
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name


def package_headers(path: Path) -> bytes:
    if path.suffix == ".whl":
        with zipfile.ZipFile(path) as wheel:
            (entry,) = [n for n in wheel.namelist() if n.count("/") == 1
                        and n.endswith(".dist-info/METADATA")]
            return wheel.read(entry)
    with tarfile.open(path, "r:gz") as sdist:
        (member,) = [m for m in sdist if m.isfile() and m.name.count("/") == 1
                     and m.name.endswith("/PKG-INFO")]
        with sdist.extractfile(member) as info:
            return info.read()


def mismatches(project: dict, data: bytes) -> list[str]:
    headers = BytesHeaderParser().parsebytes(data)
    errors = []
    for field in ("Name", "Version", "Requires-Python"):
        if headers.get_all(field, []) != [project[field.lower()]]:
            errors.append(field)

    extras = project["optional-dependencies"]
    if Counter(headers.get_all("Provides-Extra", [])) != Counter(extras.keys()):
        errors.append("Provides-Extra")

    expected = Counter(map(Requirement, project["dependencies"]))
    for extra, requirements in extras.items():
        for requirement in requirements:
            base, _, marker = requirement.partition(";")
            condition = f"({marker}) and " if marker else ""
            expected[Requirement(f'{base}; {condition}extra == "{extra}"')] += 1
    if Counter(map(Requirement, headers.get_all("Requires-Dist", []))) != expected:
        errors.append("Requires-Dist")
    return errors


def dependencies(group: str, requirements: list[str], source: str) -> list[dict]:
    """Record each active edge once per parent, expanding declared extras only."""
    pending = deque(
        (source, req) for req in map(Requirement, requirements)
        if req.marker is None or req.marker.evaluate({"extra": ""})
    )
    seen = set()
    rows = []
    while pending:
        parent, req = pending.popleft()
        if (parent, req) in seen:
            continue
        seen.add((parent, req))
        name = canonicalize_name(req.name)
        if req.url:
            raise ValueError(f"Unsupported direct URL for {name}")
        package = distribution(name)
        if package.version not in req.specifier:
            raise ValueError(f"Installed version mismatch in {group} for {name}")
        rows.append({
            "group": group,
            "source": parent,
            "kind": "direct" if parent == source else "transitive",
            "requirement": str(req),
            "name": name,
            "version": package.version,
        })
        for item in package.requires or ():
            child = Requirement(item)
            if child.marker is None or any(
                child.marker.evaluate({"extra": extra}) for extra in {""} | req.extras
            ):
                pending.append((name, child))
    return rows


def inventory(config: dict, dist: Path, tools: list[str]) -> dict:
    project = config["project"]
    artifacts = {}
    for kind, pattern in (("wheel", "*.whl"), ("sdist", "*.tar.gz")):
        (path,) = dist.glob(pattern)
        errors = mismatches(project, package_headers(path))
        artifacts[kind] = {
            "name": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "mismatches": errors,
        }
    extras = project["optional-dependencies"]
    declared = {k: v for k, v in extras.items() if k not in ("test", "dev")}
    if any(Requirement(item).url for items in declared.values() for item in items):
        raise ValueError("Unsupported optional direct URL")
    groups = {
        "runtime": project["dependencies"],
        "build": config["build-system"]["requires"],
        "test": extras["test"], "dev": extras["dev"],
    }
    packages = []
    # A missing requirement in a wheel may also be absent in its environment.
    # Preserve the metadata failure in that case, without claiming resolution.
    if not any(item["mismatches"] for item in artifacts.values()):
        for group, requirements in groups.items():
            packages.extend(dependencies(group, requirements, "pyproject.toml"))
        packages.extend(dependencies("tools", tools, "release-tools.txt"))
        packages.extend(dependencies("tools", ["pip"], "venv"))
    return {
        "name": project["name"], "version": project["version"],
        "python": platform.python_version(), "platform": sys.platform,
        "artifacts": artifacts, "packages": packages,
        "declared_only": declared,
    }


def main() -> int:
    import tomllib

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    output = parser.parse_args().directory
    config = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    tools = Path(__file__).with_name("release-tools.txt").read_text(encoding="utf-8")
    result = inventory(config, output / "dist", tools.splitlines())
    (output / "inventory.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    status = 0
    for kind, artifact in result["artifacts"].items():
        if errors := artifact["mismatches"]:
            print(kind, "metadata mismatch", *errors, file=sys.stderr)
            status = 1
        else:
            print(kind, "metadata OK", artifact["sha256"])
    return status


if __name__ == "__main__":
    raise SystemExit(main())
