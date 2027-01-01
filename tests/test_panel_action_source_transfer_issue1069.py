"""The transfer resolves native sources against the full control inventory."""

import pytest

from examples.ordinary_form_generator import action_source_transfer


@pytest.mark.parametrize(
    ("source_id", "auto_fill", "expected"),
    [
        (0, True, "form"),
        (4294967295, True, None),
        (11, False, None),
        (6, True, {"control": "Rows"}),
        (8, True, {"control": "Preview"}),
    ],
)
def test_resolve_native_panel_source(source_id, auto_fill, expected):
    actual = action_source_transfer.resolve_panel_action_source(
        source_id,
        panel="Main/Commands",
        auto_fill=auto_fill,
        native_controls={6: "Rows", 7: None, 8: "Preview"},
    )
    assert actual == expected


@pytest.mark.parametrize(
    ("source_id", "auto_fill", "reason"),
    [
        (11, True, r"missing source with autoFill enabled \(source ID 11\)"),
        (7, False, "source ID 7 does not name a transferred table or HTML field"),
        (9, False, "source ID 9 does not name a transferred table or HTML field"),
    ],
)
def test_panel_source_rejection_preserves_path_and_id(source_id, auto_fill, reason):
    # ID 7 belongs to the panel itself. ID 9 belongs to an omitted control.
    with pytest.raises(ValueError, match=r"Main/Commands.actionSource: " + reason):
        action_source_transfer.resolve_panel_action_source(
            source_id,
            panel="Main/Commands",
            auto_fill=auto_fill,
            native_controls={6: "Rows", 7: None, 8: "Preview", 9: None},
        )
