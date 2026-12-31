"""Profile one sequential run and an independent drift check (#968).

Run as python -m scripts.profile_pipeline_issue968 ROOT. Only aggregates go to stdout.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
from collections import Counter
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from v8unpack_agent import elem_parser, form_context, runner
from v8unpack_agent.drift_checker import check_drift


def _peak_kib():
    if not sys.platform.startswith("linux"):
        return None
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


def _digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def measure(root: Path, mode: str = "config") -> dict:
    """Single-threaded instrumentation. Never write into the export."""
    root = root.resolve()
    elapsed = Counter()
    operations = Counter()
    prompts = hashlib.sha256()
    phase = "pipeline"
    original_open = Path.open
    captured = []

    def counted_open(path, mode="r", *args, **kwargs):
        stream = original_open(path, mode, *args, **kwargs)
        if "r" in mode and path.is_relative_to(root):
            kind = "elem" if path.name.endswith(".elem.json") else {".bsl": "bsl", ".json": "json"}.get(path.suffix, "other")
            operations[f"{phase}.{kind}"] += 1
        return stream

    @contextmanager
    def timer(name):
        start = perf_counter()
        try:
            yield
        finally:
            elapsed[name] += perf_counter() - start

    def timed(name, function):
        def call(*args, **kwargs):
            key = name
            if name == "parse":
                key = f"{phase}.parse"
                operations[key] += 1
            with timer(key):
                result = function(*args, **kwargs)
            if name == "scan":
                captured.append(result)
            if name == "prompt":
                prompts.update(hashlib.sha256(result.encode()).digest())
            return result
        return call

    with TemporaryDirectory() as work, ExitStack() as stack:
        baseline = Path(work) / "baseline.json"
        stack.enter_context(patch.object(Path, "open", counted_open))
        for module in (elem_parser, form_context, runner):
            if hasattr(module, "parse_elem_json"):
                stack.enter_context(patch.object(module, "parse_elem_json", timed("parse", module.parse_elem_json)))
        # Один измеритель для исходного и оптимизированного runner.
        scan = "_discover_forms" if hasattr(runner, "_discover_forms") else "scan_forms"
        context = "_build_form_context" if hasattr(runner, "_build_form_context") else "build_form_context"
        for name, attr in (("scan", scan), ("context", context),
                           ("prompt", "to_llm_prompt_fragment")):
            stack.enter_context(patch.object(runner, attr, timed(name, getattr(runner, attr))))
        with timer("pipeline"):
            outcome = runner.run_pipeline(runner.RunOptions(root, mode=mode, include_skd=False))
        if not outcome.completed or not captured or not captured[0].forms:
            raise RuntimeError("expected a completed run with forms")
        index, = captured
        with timer("report"):
            report = outcome.report.to_json()
        peak = _peak_kib()
        with timer("save"):
            index.save(baseline)
        phase = "drift"
        with timer("drift"):
            drift = check_drift(root, baseline, mode=mode)
        total_peak = _peak_kib()

    normalized = json.loads(report)
    for field in ("started_at", "finished_at"):
        normalized["run"].pop(field)
    snapshot = index.to_dict()
    snapshot.pop("scanned_at")
    changes = asdict(drift)
    changes.pop("checked_at")
    return {
        "forms": index.total, "summary": outcome.report.summary.to_dict(),
        "prompt_chars": outcome.prompt_chars,
        "digests": {"report": _digest(normalized), "scan": _digest(snapshot),
                    "warnings": _digest(outcome.scan_warnings), "prompts": prompts.hexdigest(),
                    "drift": _digest(changes)},
        "operations": dict(operations), "seconds": dict(elapsed),
        "pipeline_peak_kib": peak, "total_peak_kib": total_peak,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--mode", choices=("config", "external"), default="config")
    options = parser.parse_args()
    logging.disable(logging.CRITICAL)
    print(json.dumps(measure(options.root, options.mode), sort_keys=True))
