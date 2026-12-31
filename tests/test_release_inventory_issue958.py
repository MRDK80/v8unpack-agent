"""Synthetic release metadata and isolated dependency graph (#958)."""

import io
import tarfile
import zipfile
from types import SimpleNamespace

import pytest

from scripts import release_inventory as audit

PROJECT = {
    "name": "sample",
    "version": "1.0",
    "requires-python": ">=3.10",
    "dependencies": ["upstream>=1"],
    "optional-dependencies": {"dev": [], "test": [], "local-model": ["encoder>=2"]},
}
HEADERS = b"""Name: sample
Version: 1.0
Requires-Python: >=3.10
Requires-Dist: upstream>=1
Provides-Extra: dev
Provides-Extra: test
Provides-Extra: local-model
Requires-Dist: encoder >= 2; extra == 'local-model'
"""


@pytest.mark.parametrize(("old", "new", "field"), [
    (b"upstream>=1", b"upstream>=2", "Requires-Dist"),
    (b"encoder >= 2", b"encoder >= 3", "Requires-Dist"),
    (b"'local-model'", b"'dev'", "Requires-Dist"),
    (b"Provides-Extra: dev", b"Provides-Extra: other", "Provides-Extra"),
    (b"1.0", b"2.0", "Version"),
])
def test_one_bad_artifact_is_reported_separately(tmp_path, old, new, field):
    with zipfile.ZipFile(tmp_path / "sample.whl", "w") as wheel:
        wheel.writestr("sample.dist-info/METADATA", HEADERS)
    with tarfile.open(tmp_path / "sample.tar.gz", "w:gz") as sdist:
        bad = HEADERS.replace(old, new)
        member = tarfile.TarInfo("sample/PKG-INFO")
        member.size = len(bad)
        sdist.addfile(member, io.BytesIO(bad))
    config = {"project": PROJECT, "build-system": {"requires": []}}
    result = audit.inventory(config, tmp_path, [])
    assert not result["artifacts"]["wheel"]["mismatches"]
    assert result["artifacts"]["sdist"]["mismatches"] == [field]
    assert not result["packages"]
    assert result["declared_only"] == {"local-model": ["encoder>=2"]}


def test_dependency_groups_extras_and_cycles(monkeypatch):
    installed = {
        "upstream": SimpleNamespace(version="1.1", requires=[
            'child; extra == "active"', 'unused; extra == "off"',
        ]),
        "child": SimpleNamespace(version="2", requires=["upstream[active]"]),
    }
    monkeypatch.setattr(audit, "distribution", installed.__getitem__)
    result = audit.dependencies("test", ["upstream[active]"], "pyproject.toml")
    assert all(row["group"] == "test" for row in result)
    assert [(row["name"], row["version"], row["kind"], row["source"]) for row in result] == [
        ("upstream", "1.1", "direct", "pyproject.toml"),
        ("child", "2", "transitive", "upstream"),
        ("upstream", "1.1", "transitive", "child"),
    ]
    with pytest.raises(ValueError, match="version mismatch"):
        audit.dependencies("runtime", ["child==1"], "pyproject.toml")
