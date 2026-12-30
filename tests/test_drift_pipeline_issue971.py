"""Независимые обходы при сохранении снимка и двух сравнениях с ним."""
import importlib

import pytest

from v8unpack_agent.drift_checker import check_drift


@pytest.mark.parametrize(("mode", "directory", "key"), [
    ("config", "Catalog/A/CatalogForm/F", "Catalog/A/CatalogForm/F"),
    ("external", "A.erf/ReportForm/F", "ExternalReport/A.erf/ReportForm/F"),
])
@pytest.mark.parametrize("include_elem_only", [False, True])
def test_each_observation_traverses_once(tmp_path, monkeypatch, mode, directory, key, include_elem_only):
    root, baseline = tmp_path / "source", tmp_path / "baseline.json"
    folder = root / directory
    folder.mkdir(parents=True)
    layout = folder / (folder.parent.name + ".elem.json")
    module = folder / (folder.parent.name + ".obj.bsl")
    original = b'{"elements":[{"name":"Field"}]}'
    layout.write_bytes(original)

    # Считаем сами обходы, включая отдельный поиск форм без модуля.
    scanner = importlib.import_module("v8unpack_agent.scan_forms")
    visits = []

    def observe(name, label):
        scan = getattr(scanner, name)

        def counted(*args, **kwargs):
            visits.append(label)
            return scan(*args, **kwargs)

        monkeypatch.setattr(scanner, name, counted)

    observe("_scan_config", "config")
    observe("_scan_external", "external")
    observe("_collect_elem_only_forms", "elem")
    expected = [mode, "elem"] if include_elem_only else [mode]

    snapshot = scanner.scan_forms(root, mode=mode, include_elem_only=include_elem_only)
    assert snapshot.total == int(include_elem_only)
    assert visits == expected
    snapshot.save(baseline)
    saved = baseline.read_bytes()
    assert visits == expected

    # Пустой индекс без сведений о разметке отслеживает только появление BSL.
    module.write_bytes(b"// new")
    layout.write_bytes(b'{"elements":[{"name":"Other"}]}')
    first = check_drift(root, baseline, mode=mode)
    assert visits == expected * 2
    assert first.has_drift and first.added == [key]
    assert first.structure_modified == ([key] if include_elem_only else [])

    module.unlink()
    layout.write_bytes(original)
    second = check_drift(root, baseline, mode=mode)
    assert visits == expected * 3
    assert not second.has_drift
    assert baseline.read_bytes() == saved
