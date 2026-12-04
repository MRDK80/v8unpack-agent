"""Declarative construction of an ordinary form and verification after extraction."""

import json
from pathlib import Path

import pytest

from examples.ordinary_form_generator.generate import generate

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "ordinary_form_generator"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def test_synthetic_form_round_trip(tmp_path):
    output = tmp_path / "created"
    assert generate(EXAMPLE / "contract.json", output) == output / "form.epf"
    recovered = output / "repeat" / "Form" / "MainForm"
    elements = _read(recovered / "Form.elem.json")
    commands, panel = elements["tree"]
    assert (commands["type"], commands["name"], commands["page"]) == (
        "CommandPanel", "Actions", "Card"
    )
    assert (panel["type"], panel["name"], panel["page"]) == ("Panel", "ContractDetails", "Card")
    assert elements["data"]["Card/ContractDetails/-pages-"] == ["Details", "Notes"]
    assert [(node["name"], node["type"], node["page"]) for node in panel["child"]] == [
        ("NumberLabel", "Label", "Details"),
        ("NumberField", "Field", "Details"),
        ("PartyLabel", "Label", "Details"),
        ("PartyField", "Field", "Details"),
        ("NotesLabel", "Label", "Notes"),
    ]
    props = {prop["name"]: prop["id"] for prop in elements["props"]}
    controls = elements["data"]
    details = "Card/ContractDetails/Details"
    bindings = _read(recovered / "Form.json")["form"][0][0][2][3]
    assert bindings == [
        "2",
        [controls[f"{details}/NumberField"]["id"], ["1", [props["ContractNumber"]]]],
        [controls[f"{details}/PartyField"]["id"], ["1", [props["Counterparty"]]]],
    ]

    bar = controls["Card/Actions"]["raw"][2][1][7]
    assert bar[2] == "3"
    assert bar[4] == "2"
    assert [action[4][1] for action in bar[5:7]] == ['"ShowContract"', '"ClearNumber"']
    menu = bar[-1]
    assert menu[4] == "2"
    assert [menu[5], menu[7]] == [action[1] for action in bar[5:7]]
    assert [menu[6][7], menu[8][7]] == ["1", "2"]
    assert [menu[6][1], menu[8][1]] == ['"ShowContract"', '"ClearNumber"']
    assert (recovered / "Form.obj.bsl").read_text(encoding="utf-8-sig") == (
        EXAMPLE / "contract.bsl"
    ).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("attribute", "Missing", "undeclared attribute 'Missing'"),
        ("kind", "table", "unsupported control kind 'table'"),
        ("rect", [1, 1, 1, 20], "right and bottom must exceed"),
        ("name", "numberlabel", "duplicate name 'numberlabel'"),
    ],
)
def test_invalid_controls_rejected_before_starting_build(tmp_path, field, value, message):
    spec = _read(EXAMPLE / "contract.json")
    panel = spec["pages"][0]["controls"][1]
    panel["pages"][0]["controls"][1][field] = value
    source = tmp_path / "contract.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "contract.bsl").write_bytes((EXAMPLE / "contract.bsl").read_bytes())
    output = tmp_path / "created"
    with pytest.raises(ValueError, match=message):
        generate(source, output)
    assert not output.exists()


def test_unknown_handler_rejected_before_starting_build(tmp_path):
    spec = _read(EXAMPLE / "contract.json")
    spec["pages"][0]["controls"][0]["commands"][0]["handler"] = "Missing"
    source = tmp_path / "contract.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "contract.bsl").write_bytes((EXAMPLE / "contract.bsl").read_bytes())
    output = tmp_path / "created"
    with pytest.raises(ValueError, match="procedure 'Missing' missing from BSL module"):
        generate(source, output)
    assert not output.exists()
