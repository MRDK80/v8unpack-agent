"""Public API for binding dynamic form operations to source candidates."""
from __future__ import annotations

from v8unpack_agent._dynamic_binding_model import (
    BindingDiagnostic,
    BindingReason,
    CandidateEffect,
    DynamicBindingIndex,
    DynamicCandidate,
    DynamicRelation,
    RelationKind,
    candidate_id,
)

__all__ = [
    "BindingDiagnostic",
    "BindingReason",
    "CandidateEffect",
    "DynamicBindingIndex",
    "DynamicCandidate",
    "DynamicRelation",
    "RelationKind",
    "bind_form_operations",
    "candidate_id",
]


def bind_form_operations(
    text: str, relative_path: str, *,
    declared_elements: tuple[str, ...] = (),
    declared_commands: tuple[str, ...] = (),
    declared_attributes: tuple[str, ...] = (),
    max_chars: int = 2_000_000,
) -> DynamicBindingIndex:
    """Bind only proven local identities; preserve raw records and uncertainty."""
    from v8unpack_agent._dynamic_forms_binding import _bind_form_operations
    from v8unpack_agent.bsl_facts import _Failure
    from v8unpack_agent.dynamic_forms_detector import (
        DynamicAnalysisError,
        _validate_dynamic_input,
    )

    _validate_dynamic_input(text, relative_path, declared_elements, declared_commands, max_chars,
                            declared_attributes=declared_attributes)
    try:
        return _bind_form_operations(text, relative_path, declared_elements=declared_elements,
                                     declared_commands=declared_commands, declared_attributes=declared_attributes)
    except _Failure as exc:
        raise DynamicAnalysisError(exc.status, exc.reason) from None
    except UnicodeError:
        raise DynamicAnalysisError('unsupported', 'invalid_unicode') from None
