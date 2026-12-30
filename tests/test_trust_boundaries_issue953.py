"""Keep the consumer map tied to the supported Python and CLI surfaces."""
import json
from inspect import signature
from pathlib import Path

import pytest

from v8unpack_agent import cli, ordinary_form_cli
from v8unpack_agent.action_validation import validate_report_action
from v8unpack_agent.form_context import build_form_context
from v8unpack_agent.ordinary_form_data import capture_ordinary_form
from v8unpack_agent.ordinary_form_restore import restore_ordinary_form
from v8unpack_agent.report_provenance import checked_envelope
from v8unpack_agent.scan_forms import scan_forms
from v8unpack_agent.search_api import search_with_context
from v8unpack_agent.search_index import load_index, save_index


def test_documented_inputs():
    guide = (Path(__file__).parents[1] / "docs" / "trust_boundaries.md").read_text(
        encoding="utf-8"
    )
    for func, inputs in (
        (scan_forms, "cf_export_root mode"),
        (build_form_context, "form_entry unpacked_root"),
        (search_with_context, "fragmentation text index representation"),
        (load_index, "path"),
        (save_index, "index path schema"),
        (capture_ordinary_form, "extraction_root form_dir"),
        (restore_ordinary_form, "data destination"),
        (validate_report_action, "contract arguments current_bytes"),
        (checked_envelope, "contract report producer_request"),
    ):
        assert func.__name__ in guide
        assert set(inputs.split()) <= signature(func).parameters.keys()


def test_entry_points(capsys):
    assert cli.main(["--describe-cli"]) == 0
    catalog = json.loads(capsys.readouterr().out)
    assert {"v8unpack-agent-run", "search_cli build", "search_cli query"} <= {
        item["name"] for item in catalog["commands"]
    }
    with pytest.raises(SystemExit) as result:
        ordinary_form_cli.main(["--help"])
    assert result.value.code == 0
    help_text = capsys.readouterr().out
    for command in ("restore-ordinary-form", "add-ordinary-form-button",
                    "remove-ordinary-form-menu-item", "replace-skd-query"):
        assert command in help_text
