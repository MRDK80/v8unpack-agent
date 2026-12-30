"""Require successful execution of portable contracts from one pytest report."""
import os
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

REQUIRED = (
    "test_trust_boundaries_issue953",
    "test_source_delivery_issue954",
    "test_fragment_framed_issue460",
    "test_search_context_framed_issue459",
    "test_cli_representation_issue461",
    "test_form_budget_issue955",
    "test_derived_files_issue956",
    "test_snapshot_publication_issue936",
    "test_diagnostics_issue957",
    "test_output_sanitizer_issue142",
    "test_diagnostic_sanitizer_issue301",
    "test_release_inventory_issue958",
    "test_release_sbom_issue959",
    "test_verified_export_report_issue960",
    "test_action_validation_issue483",
    "test_contract_execution_issue961",
)


def summary(report: Path) -> str:
    counts = Counter()
    for case in ET.parse(report).iter("testcase"):
        module = case.get("classname", "").removeprefix("tests.").split(".")[0]
        if module not in REQUIRED:
            continue
        if any(case.find(tag) is not None for tag in ("failure", "error", "skipped")):
            raise ValueError(f"{module} did not fully pass")
        counts[module] += 1
    missing = set(REQUIRED) - counts.keys()
    if missing:
        raise ValueError("Missing tests for " + ", ".join(sorted(missing)))
    return "\n".join(f"- {name} passed {counts[name]}" for name in REQUIRED)


if __name__ == "__main__":
    result = summary(Path(sys.argv[1]))
    print(result)
    if output := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(output).open("a", encoding="utf-8") as stream:
            print("### Protective contracts", result, sep="\n\n", file=stream)
