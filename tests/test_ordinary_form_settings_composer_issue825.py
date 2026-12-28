"""Preserve the observed settings composer table selector and provider."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_COMPOSER = "cab0d12b-3c88-4993-8edc-8c3827cadc7d"
_STRUCTURE = "3c72ff56-7e04-4385-bc03-92d4bd6c351c"
_PROVIDER = "64bbd0e1-5ca6-4df7-aeb6-7a8e825ea9d1"


def _source(folder, binding):
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Settings composer", "size": [240, 150],
        "module": "module.bsl",
        "attributes": [{"name": "Composer", "type": "dcsset:SettingsComposer"}],
        "pages": [{"name": "Main", "title": "", "controls": [{
            "kind": "table", "name": "Structure", "attribute": binding,
            "rect": [10, 10, 210, 135],
        }]}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source


@pytest.mark.parametrize("terminal", [{}, {"type": {"typeId": _STRUCTURE}}])
def test_settings_composer_structure_round_trips(tmp_path, terminal):
    binding = {"root": "Composer", "path": [0], **terminal}
    artifact = generate(_source(tmp_path, binding), tmp_path / "out")
    repeat = artifact.parent / "repeat"
    form = repeat / "Form/MainForm"
    elements = json.loads((form / "Form.elem.json").read_bytes())
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    copyinfo = json.loads((repeat / "ExternalDataProcessor.json").read_bytes())["copyinfo"][0][3]
    composer = next(item for item in elements["props"] if item["name"] == "Composer")
    table = elements["data"]["Main/Structure"]
    assert composer["raw"][-1] == ['"Pattern"', ['"#"', _COMPOSER]]
    assert [table["id"], ["2", [composer["id"]], ["0"]]] in layout[2][3]
    assert table["raw"][2][1] == ['"Pattern"', ['"#"', _STRUCTURE]]
    assert table["raw"][2][3] == [_PROVIDER, ["3", "1", "0"]]
    assert [["0"], _COMPOSER, ["0"]] in copyinfo


@pytest.mark.parametrize(("binding", "error"), [
    ("Composer", r"attribute: no ordinary table provider"),
    ({"root": "Composer", "path": [1]}, r"attribute\.type: specify the terminal domain"),
    ({"root": "Composer", "path": [0], "type": "valueTable"},
     r"attribute\.type: does not match terminal metadata member"),
])
def test_settings_composer_requires_the_confirmed_selector_and_type(tmp_path, binding, error):
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, binding), tmp_path / "out")
    assert not (tmp_path / "out").exists()


_ROW = {
    2: ("6217eee1-6289-49d2-9315-d87888cd2d62", "b803753d-24b9-46e1-8a96-74cc73cb1b5d", ["2", "0"]),
    3: ("f6841c6b-6c71-4c82-ae9e-d08b49db326c", "44c6793c-98d3-4635-bbfe-58bbded2bb4e", ["3", "0", "0"]),
    4: ("e2e2f2e9-e309-4212-9c70-3ab32dd93b4d", "5d52334a-6752-4bd6-9544-f879216de4d9", ["1"]),
    5: ("a549d202-3b0a-420b-ab2b-6b396fd38da2", "7e0c08b7-bc6b-4422-9d63-d6cae918e5d2", ["1"]),
    6: ("11743ff3-2db3-4cfc-9404-90ed8209437f", "ee5b5ab5-3a8d-41ae-b8a3-a18d4f7ef07c", ["1"]),
    7: ("93de27ad-a2d8-4b10-a82b-483c9b0648fe", "de52c514-c814-4fe9-9ce1-6c80734b7bc2", ["2", "0"]),
    8: ("3300f132-2b00-4f2d-a0bc-a1495d02d706", "b803753d-24b9-46e1-8a96-74cc73cb1b5d", ["2", "0"]),
    9: ("58f85874-8948-4976-b0a6-b1b5fee095ba", "93c7a11a-e116-40d6-a99d-5ef45c7d3ca6", ["1"]),
}
_AVAILABLE = (
    "9d9f5b23-a154-4b09-8a43-d8f7cbcff42e", "52443d85-454a-4d26-8c5d-e0fc71a8e23b", ["2", "0"],
)


def _row_source(folder, paths, structure=None):
    source = _source(folder, structure or {"root": "Composer", "path": [0]})
    spec = json.loads(source.read_bytes())
    controls = spec["pages"][0]["controls"]
    controls[0]["key"] = "SourceGrid"
    for index, attribute in enumerate(paths):
        controls.insert(index, {
            "kind": "table", "name": f"Grid{index}", "rect": [10, 10, 120, 90],
            "attribute": {"currentRow": "SourceGrid", **attribute},
        })
    source.write_text(json.dumps(spec), encoding="utf-8")
    return source


def test_settings_row_tables_preserve_short_and_two_step_paths(tmp_path):
    paths = [[selector] for selector in _ROW] + [[selector, 0] for selector in (3, 4, 5, 6)]
    source = _row_source(tmp_path, [{"path": path} for path in paths])
    artifact = generate(source, tmp_path / "out")
    repeat = artifact.parent / "repeat"
    form = repeat / "Form/MainForm"
    data = json.loads((form / "Form.elem.json").read_bytes())["data"]
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    copyinfo = json.loads((repeat / "ExternalDataProcessor.json").read_bytes())["copyinfo"][0][3]
    source_id = data["Main/Structure"]["id"]
    expected_mappings = [[["0"], _COMPOSER, ["0"]]]
    for index, path in enumerate(paths):
        table = data[f"Main/Grid{index}"]
        row_selector = [str(path[0])]
        steps = [[str(selector)] for selector in path]
        assert [table["id"], [str(3 + len(path)), ["-2"], [source_id], ["0"], *steps]] in layout[2][3]
        type_id, provider, body = _ROW[path[0]] if len(path) == 1 else _AVAILABLE
        assert table["raw"][2][1] == ['"Pattern"', ['"#"', type_id]]
        assert table["raw"][2][3] == [provider, body]
        if len(path) == 1:
            expected_mappings.append([row_selector, _STRUCTURE, row_selector])
        else:
            expected_mappings.append([["0"], _ROW[path[0]][0], ["0"]])
    assert copyinfo[0] == str(len(expected_mappings))
    assert all(mapping in copyinfo[1:] for mapping in expected_mappings)


@pytest.mark.parametrize(("structure", "attribute", "error"), [
    ({"root": "Composer", "path": [1], "type": {"typeId": _STRUCTURE}}, {"path": [2]},
     r"attribute\.type: specify the terminal domain"),
    (None, {"path": [1]}, r"attribute\.type: specify the terminal domain"),
    (None, {"path": [2, 0]}, r"attribute\.parentTypeIds\[1\]: specify"),
    (None, {"path": [3, 0], "parentTypeIds": [None, _STRUCTURE]},
     r"attribute\.parentTypeIds\[1\]: does not match the property context"),
])
def test_settings_row_paths_require_confirmed_source_and_steps(tmp_path, structure, attribute, error):
    source = _row_source(tmp_path, [attribute], structure)
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out")
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize(("selector", "row_selector", "provider_body"), [
    (0, 2, ["2", "0"]),
    (1, 3, ["3", "0", "1"]),
    (3, 6, ["1"]),
    (4, 7, ["2", "0"]),
])
def test_report_settings_tables_keep_report_binding_and_provider(tmp_path, selector, row_selector, provider_body):
    metadata = tmp_path / "metadata"
    metadata.mkdir()
    report_type = "90c74a46-fc50-4867-8f88-fabb3a785a93"
    composer_member = "b9754f01-29e9-11d6-a3c7-0050bae0a776"
    (metadata / "Probe.xml").write_text(f"""
    <MetaDataObject>
      <Report>
        <InternalInfo>
          <GeneratedType name="ReportObject.Probe"><TypeId>{report_type}</TypeId></GeneratedType>
        </InternalInfo>
        <Properties><Name>Probe</Name></Properties>
      </Report>
    </MetaDataObject>
    """, encoding="utf-8")
    binding = {"root": "Report", "path": [{"uuid": composer_member}, 0, selector]}
    source = _source(tmp_path, binding)
    description = json.loads(source.read_text())
    description["attributes"] = [{"name": "Report", "type": {"kind": "reference", "name": "ReportObject.Probe"}}]
    source.write_text(json.dumps(description), encoding="utf-8")
    artifact = generate(source, tmp_path / "out", metadata)

    form = artifact.parent / "repeat/Form/MainForm"
    elements = json.loads((form / "Form.elem.json").read_bytes())
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    table = elements["data"]["Main/Structure"]
    report = next(item for item in elements["props"] if item["name"] == "Report")
    assert [table["id"], ["4", [report["id"]], ["0", composer_member], ["0"], [str(selector)]]] in layout[2][3]
    assert table["raw"][2][1] == ['"Pattern"', ['"#"', _ROW[row_selector][0]]]
    assert table["raw"][2][3] == [_ROW[row_selector][1], provider_body]
