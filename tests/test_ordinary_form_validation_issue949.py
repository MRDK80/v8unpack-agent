"""Согласованность дерева, записей страниц и элементов ordinary-form/1."""
import json
from copy import deepcopy

import pytest
import test_ordinary_form_data as fixtures

from v8unpack_agent.ordinary_form_cli import main
from v8unpack_agent.ordinary_form_data import (
    OrdinaryFormDataError,
    capture_ordinary_form,
)
from v8unpack_agent.ordinary_form_restore import restore_ordinary_form

extraction = fixtures.extraction


def page(name):
    return {"ver": 27, "page_format_version": "5", "info": [["opaque"]],
            "raw": ["5", [], "0", "0", "0", "0", f'"{name}"']}


def button(path, number, identity):
    layout = ["8", "0", "10", "20", "30"] + ["0"] * 20
    layout[-5] = number
    raw = ["6ff79819-710e-4145-97cd-1618da79e3e2", identity, [], layout,
           ["14", '"Action"', "0", "0", "0", "0"], ["0"]]
    return {"id": identity, "ver": 27, "page": path, "raw": raw}


@pytest.fixture
def form(extraction):
    root, _ = extraction
    data = capture_ordinary_form(root, "Form/Main")
    elements = data["elements"]
    elements["tree"].append({"name": "Action", "page": "Other", "type": "Button"})
    elements["data"] = {
        "-pages-": ["Main", "Other", "Empty"],
        "Main": page("Main"), "Other": page("Other"), "Empty": page("Empty"),
        "Main/Action": button("Main", "0", "1"),
        "Other/Action": button("Other", "1", "2"),
    }
    return data


@pytest.mark.parametrize("as_nodes", [False, True])
def test_pages_preserve_raw_and_service_records(extraction, form, tmp_path, as_nodes):
    root, folder = extraction
    elements = form["elements"]
    if as_nodes:
        elements["tree"] = [
            {"name": name, "type": "Page", "child": (
                [{"name": "Action", "type": "Button"}] if name != "Empty" else []
            )}
            for name in elements["data"]["-pages-"]
        ]
    (folder / "Form.elem.json").write_bytes(json.dumps(elements).encode("utf-8"))
    data = capture_ordinary_form(root, "Form/Main")
    assert data == form
    output = tmp_path / "out"
    restore_ordinary_form(data, output)
    assert json.loads((output / "Form.elem.json").read_bytes()) == elements
    assert data == form


def test_nested_page_uses_full_record_path(form, tmp_path):
    elements = form["elements"]
    elements["tree"].append({"name": "Panel", "type": "Panel", "page": "Main", "child": [
        {"name": "Action", "type": "Button", "page": "Other"},
    ]})
    records = elements["data"]
    records["Main/Panel"] = {"raw": ["opaque"], "id": "3", "page": "Main"}
    records["Main/Panel/-pages-"] = ["Other"]
    records["Main/Panel/Other"] = page("Other")
    nested = button("Main/Panel/Other", "0", "4")
    records["Main/Panel/Other/Action"] = nested
    output = tmp_path / "out"
    restore_ordinary_form(form, output)
    assert json.loads((output / "Form.elem.json").read_bytes()) == elements
    nested["page"] = "Other"
    with pytest.raises(OrdinaryFormDataError):
        restore_ordinary_form(form, tmp_path / "bad")


@pytest.mark.parametrize("fault", [
    "missing", "extra", "name", "page", "id", "duplicate_id", "missing_id",
    "duplicate_key", "duplicate_page", "missing_page", "page_name", "index", "slash",
])
def test_mismatch_refused_before_edit(form, tmp_path, fault):
    elements = form["elements"]
    records = elements["data"]
    record = records["Other/Action"]
    if fault == "missing":
        del records["Other/Action"]
    elif fault == "extra":
        records["Other/Orphan"] = button("Other", "1", "3")
    elif fault == "name":
        record["raw"][4][1] = '"OldName"'
    elif fault == "page":
        record["page"] = "Main"
    elif fault == "id":
        record["raw"][1] = "3"
    elif fault == "duplicate_id":
        record["id"] = record["raw"][1] = "1"
    elif fault == "missing_id":
        del record["id"]
    elif fault == "duplicate_key":
        elements["tree"].append(deepcopy(elements["tree"][1]))
    elif fault == "duplicate_page":
        records["-pages-"].append("Other")
    elif fault == "missing_page":
        del records["Other"]
    elif fault == "page_name":
        records["Other"]["raw"][6] = '"Main"'
    elif fault == "index":
        records["-pages-"].reverse()
    elif fault == "slash":
        elements["tree"][1].update(page=None, name="Other/Action")
    before = deepcopy(form)
    output = tmp_path / "edited"
    with pytest.raises(OrdinaryFormDataError):
        restore_ordinary_form(form, output, element="Main/Action", right_edge=42)
    assert form == before
    assert not output.exists()


def test_duplicate_ids_rejected_by_capture_and_cli(extraction, form, tmp_path, capsys):
    root, folder = extraction
    other = form["elements"]["data"]["Other/Action"]
    other["id"] = other["raw"][1] = "1"
    (folder / "Form.elem.json").write_bytes(json.dumps(form["elements"]).encode("utf-8"))
    with pytest.raises(OrdinaryFormDataError, match="duplicate element id"):
        capture_ordinary_form(root, "Form/Main")
    source = tmp_path / "capture.json"
    source.write_bytes(json.dumps(form).encode("utf-8"))
    output = tmp_path / "edited"
    assert main(["restore-ordinary-form", str(source), str(output)]) == 2
    assert "duplicate element id" in capsys.readouterr().err
    assert not output.exists()
