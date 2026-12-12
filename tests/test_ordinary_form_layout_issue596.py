"""Round-trip checks for nested pages, tables and page-edge attachments."""

import json
from pathlib import Path

import pytest

from examples.ordinary_form_generator.generate import generate

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "ordinary_form_generator"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def test_layout_keeps_page_order_and_edges_after_extraction(tmp_path):
    output = tmp_path / "created"
    generate(EXAMPLE / "layout_contract.json", output)
    recovered = output / "repeat" / "Form" / "MainForm"
    elements = _read(recovered / "Form.elem.json")
    data = elements["data"]
    panel = "Card/ContractDetails"
    tax = f"{panel}/Additional/Tax"
    terms = f"{panel}/TermsPage/TermsTable"

    assert data["-pages-"] == ["Card"]
    assert data[f"{panel}/-pages-"] == ["General", "TermsPage", "Additional"]
    assert data[f"{tax}/-pages-"] == ["Advance", "Agent"]
    commands, details = elements["tree"]
    assert (commands["name"], commands["type"]) == ("Actions", "CommandPanel")
    assert [(node["name"], node["type"], node["page"]) for node in details["child"]] == [
        ("IdentityGroup", "Group", "General"),
        ("NumberLabel", "Label", "General"),
        ("NumberField", "Field", "General"),
        ("PartyLabel", "Label", "General"),
        ("PartyField", "Field", "General"),
        ("TermsTable", "Table", "TermsPage"),
        ("Tax", "Panel", "Additional"),
    ]
    assert [node["page"] for node in details["child"][-1]["child"]] == ["Advance", "Agent"]
    assert data[terms]["prop"] == "Terms"
    placement = data[terms]["raw"][3]
    assert placement[7][1] == ["2", "0", "1", "-46"]
    assert placement[9][1] == ["2", "0", "3", "-18"]
    panel_style = data[panel]["raw"][2][1]
    assert panel_style[2:6] == ["0", "1", ["0", data[terms]["id"], "1"], "0"]

    root = _read(recovered / "Form.json")["form"][0][0][1][2][1][1]
    assert root[2:9] == [
        "0", "1", ["0", data[panel]["id"], "1"], "0", "2",
        ["0", data["Card/Actions"]["id"], "3"],
        ["0", data[panel]["id"], "3"],
    ]


def test_reject_cross_axis_anchor(tmp_path):
    spec = _read(EXAMPLE / "layout_contract.json")
    spec["pages"][0]["controls"][1]["anchors"]["right"]["edge"] = "bottom"
    source = tmp_path / "layout_contract.json"
    source.write_text(json.dumps(spec), encoding="utf-8")
    (tmp_path / "layout_contract.bsl").write_bytes((EXAMPLE / "layout_contract.bsl").read_bytes())
    output = tmp_path / "created"
    with pytest.raises(ValueError, match=r"anchors\.right\.edge: expected a page edge on the same axis"):
        generate(source, output)
    assert not output.exists()
