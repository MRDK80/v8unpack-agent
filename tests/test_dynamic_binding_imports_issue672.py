"""Public binding results and import direction for dynamic forms (#672)."""
import subprocess
import sys

from v8unpack_agent.dynamic_forms import ResolutionStatus
from v8unpack_agent.dynamic_forms_binding import (
    BindingDiagnostic,
    BindingReason,
    CandidateEffect,
    DynamicBindingIndex,
    DynamicCandidate,
    DynamicRelation,
    RelationKind,
    bind_form_operations,
    candidate_id,
)


def test_internal_imports_do_not_load_public_entry_point():
    code = """
import sys
import v8unpack_agent._dynamic_forms_binding
import v8unpack_agent._dynamic_form_candidates
print('v8unpack_agent.dynamic_forms_binding' in sys.modules)
"""
    result = subprocess.run(
        [sys.executable, "-c", code], check=True, capture_output=True, text=True,
    )
    assert result.stdout.strip() == "False"


def test_public_types_identify_bound_results():
    result = bind_form_operations(
        'Procedure Build()\nX=Items.Add("Demo",Type("FormField")); X.Width=8; X.Width=9;\nEndProcedure',
        "CommonForm/Demo/Module.bsl",
    )
    assert isinstance(result, DynamicBindingIndex)
    assert result.to_dict()["schema"] == "dynamic_form_bindings/1"
    candidate, = result.candidates
    assert isinstance(candidate, DynamicCandidate)
    assert candidate.effect is CandidateEffect.CREATE
    assert candidate.resolution is ResolutionStatus.EXACT
    source = result.bound.operations[0].source
    assert candidate.candidate_id == candidate_id(
        source.relative_path, source.snapshot_sha256, candidate.procedure, candidate.reference,
    )
    relation, = candidate.relations
    assert isinstance(relation, DynamicRelation)
    assert relation.kind is RelationKind.TYPE
    diagnostic, = candidate.diagnostics
    assert isinstance(diagnostic, BindingDiagnostic)
    assert diagnostic.reason is BindingReason.MULTIPLE_VALUES
