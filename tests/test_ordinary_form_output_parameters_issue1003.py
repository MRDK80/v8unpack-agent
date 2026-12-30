"""Preserve the BP composer path and keep its selectors scoped to the source."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_COMPOSER = "cab0d12b-3c88-4993-8edc-8c3827cadc7d"
_STRUCTURE = "3c72ff56-7e04-4385-bc03-92d4bd6c351c"
_OUTPUT_PARAMETERS = "3300f132-2b00-4f2d-a0bc-a1495d02d706"
_DATA_PARAMETERS = "6217eee1-6289-49d2-9315-d87888cd2d62"
_SELECTION = "a549d202-3b0a-420b-ab2b-6b396fd38da2"
_REPORT = "90c74a46-fc50-4867-8f88-fabb3a785a93"
_REPORT_COMPOSER = "b9754f01-29e9-11d6-a3c7-0050bae0a776"
_PARAMETERS_PROVIDER = ["b803753d-24b9-46e1-8a96-74cc73cb1b5d", ["2", "0"]]


def _source(folder, binding):
    metadata = folder / "metadata"
    metadata.mkdir()
    (metadata / "Probe.xml").write_text(f"""
    <MetaDataObject>
      <Report>
        <InternalInfo>
          <GeneratedType name="ReportObject.Probe"><TypeId>{_REPORT}</TypeId></GeneratedType>
        </InternalInfo>
        <Properties><Name>Probe</Name></Properties>
      </Report>
    </MetaDataObject>
    """, encoding="utf-8")
    source = folder / "description.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Output parameters", "size": [240, 150],
        "module": "module.bsl",
        "attributes": [
            {"name": "Composer", "type": "dcsset:SettingsComposer"},
            {"name": "Report", "type": {"kind": "reference", "name": "ReportObject.Probe"}},
        ],
        "pages": [{"name": "Main", "title": "", "controls": [
            {"kind": "table", "name": "Grid", "attribute": binding, "rect": [10, 10, 210, 135]},
            {"kind": "table", "name": "Structure", "attribute": {"root": "Composer", "path": [0]},
             "rect": [10, 10, 210, 135]},
        ]}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text("", encoding="utf-8")
    return source, metadata


@pytest.mark.parametrize(("binding", "selectors", "parents", "type_id", "provider"), [
    ({"root": "Composer", "path": [0, 0]}, [["0"], ["0"]],
     [_COMPOSER, _STRUCTURE], _DATA_PARAMETERS, _PARAMETERS_PROVIDER),
    ({"root": "Composer", "path": [0, 1]}, [["0"], ["1"]],
     [_COMPOSER, _STRUCTURE], "f6841c6b-6c71-4c82-ae9e-d08b49db326c",
     ["44c6793c-98d3-4635-bbfe-58bbded2bb4e", ["3", "0", "1"]]),
    ({"root": "Composer", "path": [0, 3]}, [["0"], ["3"]],
     [_COMPOSER, _STRUCTURE], "11743ff3-2db3-4cfc-9404-90ed8209437f",
     ["ee5b5ab5-3a8d-41ae-b8a3-a18d4f7ef07c", ["1"]]),
    ({"root": "Composer", "path": [0, 5]}, [["0"], ["5"]],
     [_COMPOSER, _STRUCTURE], _OUTPUT_PARAMETERS, _PARAMETERS_PROVIDER),
    ({"root": "Composer", "path": [0, 5], "type": {"typeId": _OUTPUT_PARAMETERS},
      "parentTypeIds": [_COMPOSER, _STRUCTURE]}, [["0"], ["5"]],
     [_COMPOSER, _STRUCTURE], _OUTPUT_PARAMETERS, _PARAMETERS_PROVIDER),
    ({"currentRow": "Structure", "path": [8]}, [["8"]],
     [_STRUCTURE], _OUTPUT_PARAMETERS, _PARAMETERS_PROVIDER),
    ({"currentRow": "Structure", "path": [5]}, [["5"]],
     [_STRUCTURE], _SELECTION, ["7e0c08b7-bc6b-4422-9d63-d6cae918e5d2", ["1"]]),
    ({"root": "Report", "path": [{"uuid": _REPORT_COMPOSER}, 0, 0]},
     [["0", _REPORT_COMPOSER], ["0"], ["0"]], [_REPORT, _COMPOSER, _STRUCTURE],
     _DATA_PARAMETERS, _PARAMETERS_PROVIDER),
], ids=["data", "filter", "order", "direct-inferred", "direct-explicit", "row-output", "row-selection", "report-data"])
def test_output_parameter_paths_round_trip(tmp_path, binding, selectors, parents, type_id, provider):
    source, metadata = _source(tmp_path, binding)
    artifact = generate(source, tmp_path / "out", metadata)
    repeat = artifact.parent / "repeat"
    form = repeat / "Form/MainForm"
    elements = json.loads((form / "Form.elem.json").read_bytes())
    layout = json.loads((form / "Form.json").read_bytes())["form"][0][0]
    copyinfo = json.loads((repeat / "ExternalDataProcessor.json").read_bytes())["copyinfo"][0][3]
    table = elements["data"]["Main/Grid"]

    if "currentRow" in binding:
        source_table = elements["data"][f"Main/{binding['currentRow']}"]
        prefix = [["-2"], [source_table["id"]], ["0"]]
    else:
        root, = (prop for prop in elements["props"] if prop["name"] == binding["root"])
        prefix = [[root["id"]]]
    assert dict(layout[2][3][1:])[table["id"]] == [str(len(prefix) + len(selectors)), *prefix, *selectors]
    assert table["raw"][2][1] == ['"Pattern"', ['"#"', type_id]]
    assert table["raw"][2][3] == provider
    assert all([selector, parent, selector] in copyinfo[1:] for selector, parent in zip(selectors, parents))


@pytest.mark.parametrize(("binding", "error"), [
    ({"root": "Composer", "path": [0, 8]}, r"attribute\.type: specify the terminal domain"),
    ({"root": "Composer", "path": [0, 5], "type": "valueTable"},
     r"attribute\.type: does not match terminal metadata member"),
    ({"root": "Composer", "path": [0, 5], "parentTypeIds": [_COMPOSER, _COMPOSER]},
     r"attribute\.parentTypeIds\[1\]: does not match the property context"),
    ({"root": "Report", "path": [{"uuid": _REPORT_COMPOSER}, 0, 5]},
     r"attribute\.type: specify the terminal domain"),
    ({"root": "Report", "path": [{"uuid": _REPORT_COMPOSER}, 0, 8]},
     r"attribute\.type: specify the terminal domain"),
])
def test_output_parameter_inference_rejects_unconfirmed_paths_and_contexts(tmp_path, binding, error):
    source, metadata = _source(tmp_path, binding)
    with pytest.raises(ValueError, match=error):
        generate(source, tmp_path / "out", metadata)
    assert not (tmp_path / "out").exists()
