"""Source sites, identity proofs and runtime are separate (#986)."""
import hashlib

import pytest

from scripts.form_fixture_issue500 import write_fixture
from v8unpack_agent.dynamic_forms_context import analyze_dynamic_form


def _analyze(tmp_path, body, *, params="", attributes=("Code",)):
    meta, elem = write_fixture(tmp_path, list(attributes))
    text = f"Procedure Build({params})\n{body}\nEndProcedure"
    analysis = analyze_dynamic_form(text, "Form/Module.bsl", meta, elem)
    assert analysis.status == "complete"
    view = analysis.projection()
    assert view["runtime_state"] == "not_reconstructed"
    for row in view["operations"]:
        assert row["runtime_execution"] == "unknown"
        assert row["source"]["snapshot_sha256"] == hashlib.sha256(text.encode()).hexdigest()
    return view["operations"]


@pytest.mark.parametrize("conditional", [True, False])
def test_local_creation_does_not_prove_identity_after_branch(tmp_path, conditional):
    create = 'X=Items.Add("X", Type("FormField"));'
    body = f"If Flag Then\n{create}\nEndIf;" if conditional else create
    add, setter = _analyze(tmp_path, body + "\nX.Width=8;")
    assert add["operation_kind"] == "element_add"
    assert add["source"]["start_line"] == (2 if conditional else 1) + 1
    assert add["target"]["resolution"] == "exact"
    assert add["conditional"] is conditional
    if conditional:
        assert setter["target"]["resolution"] == "unresolved"
    else:
        assert setter["target"]["reference"] == add["id"]
        assert setter["target"]["resolution"] == "exact"


@pytest.mark.parametrize("prefix,proof", [
    ('Items.Add("X", Type("FormField"));', True),
    ("Shared.Create(Items);", False),
    ('Other.Items.Add("X", Type("FormField"));', False),
    ('If Flag Then T=Items; Else T=Other; EndIf; T.Add("X", Type("FormField"));', False),
])
def test_only_local_receiver_proves_creation(tmp_path, prefix, proof):
    rows = _analyze(tmp_path, prefix + "\nItems.X.Visible=True;")
    assert any(o["operation_kind"] == "element_add" and o["operation_resolution"] == "exact"
               for o in rows) is proof
    assert rows[-1]["operation_kind"] == "property_set"
    assert (rows[-1]["target"]["resolution"] == "exact") is proof


@pytest.mark.parametrize("params,attributes", [("Items", ("Code",)), ("", ("Items",))])
def test_shadowing_keeps_the_unproven_call(tmp_path, params, attributes):
    call, = _analyze(tmp_path, 'Items.Add("X", Type("FormField"));', params=params, attributes=attributes)
    assert call["operation_kind"] == "element_add"
    assert call["operation_resolution"] == call["target"]["resolution"] == "unresolved"
