"""Check BOM scope and binding to local build outputs without release tools."""

import hashlib
import json

import pytest

from scripts.release_sbom import build_bom


@pytest.fixture
def pair(tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    artifacts = {}
    for kind, name in (("wheel", "sample.whl"), ("sdist", "sample.tar.gz")):
        raw = kind.encode("ascii")
        (dist / name).write_bytes(raw)
        artifacts[kind] = {
            "name": name, "sha256": hashlib.sha256(raw).hexdigest(), "mismatches": [],
        }
    inventory = {
        "artifacts": artifacts, "name": "sample", "version": "2.0",
        "platform": "linux", "python": "3.12",
        "declared_only": {"model": ["adapter>=3"]},
        "packages": [
            {"name": "core", "version": "1", "group": "test"},
            {"name": "core", "version": "1", "group": "runtime"},
            {"name": "builder", "version": "2", "group": "build"},
        ],
    }
    (tmp_path / "inventory.json").write_text(json.dumps(inventory), encoding="utf-8")
    return tmp_path


def test_bom_is_bound_to_commit_inventory_and_both_archives(pair):
    sha = "a" * 40
    bom = build_bom(pair, sha)
    assert bom["metadata"]["component"]["version"] == "2.0"
    properties = {p["name"]: p["value"] for p in bom["metadata"]["properties"]}
    assert properties["build:git-sha"] == sha
    assert properties["build:inventory-sha256"] == hashlib.sha256(
        (pair / "inventory.json").read_bytes()
    ).hexdigest()
    assert json.loads(properties["extra:declared-only:model"]) == ["adapter>=3"]
    wheel, sdist, builder, core = bom["components"]
    assert wheel["hashes"][0]["content"] == hashlib.sha256(b"wheel").hexdigest()
    assert sdist["hashes"][0]["content"] == hashlib.sha256(b"sdist").hexdigest()
    assert builder["scope"] == "excluded"
    assert core["scope"] == "required"
    assert [prop["value"] for prop in core["properties"]] == ["runtime", "test"]
    with pytest.raises(ValueError, match="SHA"):
        build_bom(pair, sha[:7])


@pytest.mark.parametrize("filename", ["sample.whl", "sample.tar.gz"])
def test_changed_artifact_rejected(pair, filename):
    (pair / "dist" / filename).write_bytes(b"changed")
    with pytest.raises(ValueError, match="inventory"):
        build_bom(pair, "a" * 40)
