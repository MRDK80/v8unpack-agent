"""Offline evaluation on private, SHA-pinned managed form manifests (#988)."""
from __future__ import annotations

import argparse
import bisect
import hashlib
import itertools
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

from scripts.declaration_probe import MAX_INPUT_BYTES, probe
from scripts.static_gold import quality, score
from v8unpack_agent.dynamic_forms_context import analyze_dynamic_form
from v8unpack_agent.dynamic_forms_detector import _dynamic_tokens
from v8unpack_agent.form_evidence import (
    MAX_BYTES,
    MAX_DOCUMENT_DEPTH,
    MAX_DOCUMENT_NODES,
)

SCHEMA = "static-measurement/1"


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def _unique(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate key")
    return result


def _read(root, name, sha):
    path = (root / name).resolve(strict=True)
    if Path(name).is_absolute() or not path.is_relative_to(root) or not path.is_file():
        raise ValueError("invalid input path")
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 128), b""):
            digest.update(chunk)
    if digest.hexdigest() != sha:
        raise ValueError("changed input")
    return path


def _sites(text, analysis):
    """Match #212 annotations at the method or assignment token, including multiline calls."""
    if analysis.index is None:
        return []
    tokens, _ = _dynamic_tokens(text)
    starts = [token.start for token in tokens]
    lines = [0] + [m.end() for m in re.finditer(r"\r\n|\r|\n", text)]
    sites = []
    for op in analysis.index.bound.operations:
        if op.operation_resolution.value == "unresolved":
            continue
        kind = op.operation_kind.value
        a, b = op.source.start_offset, op.source.end_offset
        span = tokens[bisect.bisect_left(starts, a):bisect.bisect_left(starts, b)]
        if kind == "property_set":
            anchor = next((t.start for t in span if t.kind == "symbol" and t.value == "="), a)
        else:
            anchor = next((t.start for t, n in itertools.pairwise(span)
                           if t.kind == "word" and n.kind == "symbol" and n.value == "("), a)
        sites.append((kind, bisect.bisect_right(lines, anchor)))
    return sites


def _labels(record, text):
    if set(record) != {"expected", "excluded"}:
        raise ValueError("invalid annotation fields")
    total = len(text.splitlines())

    def sites(rows):
        if not isinstance(rows, list):
            raise TypeError("invalid annotations")
        values = set()
        for kind, line in rows:
            if not isinstance(kind, str) or not kind or type(line) is not int or not 1 <= line <= total:
                raise ValueError("invalid annotation")
            values.add((kind, line))
        if len(values) != len(rows):
            raise ValueError("duplicate annotation")
        return values

    expected, excluded = sites(record["expected"]), sites(record["excluded"])
    if expected & excluded:
        raise ValueError("overlapping annotation scopes")
    return expected, excluded


def measure(manifest, labels, mode, revision):
    """Never include paths, module identifiers, names, expressions or source text in the report."""
    if mode not in {"strict", "probe"} or not re.fullmatch("[0-9a-f]{40}", revision):
        raise ValueError("invalid mode or revision")
    if not isinstance(manifest, dict) or not isinstance(labels, dict):
        raise TypeError("invalid input")
    root = Path(manifest["root"]).resolve(strict=True)
    records = manifest["modules"]
    ids = {m["id"] for m in records}
    if not records or len(ids) != len(records) or not set(labels) <= ids:
        raise ValueError("empty, duplicate or unmatched module")
    if any(not isinstance(key, str) or not key for key in ids):
        raise ValueError("invalid module id")
    seen = set()
    fingerprints = []
    keys = [("path", "sha256"), ("metadata_path", "metadata_sha256"), ("elem_path", "elem_sha256")]
    balance = Counter(labelled_complete=0, unlabelled_complete=0)
    outcomes = hashlib.sha256()
    metrics, statuses, reasons = Counter(), Counter(), Counter()
    matches = score([], [])
    for record in sorted(records, key=lambda x: x["id"]):
        fingerprints.append([record["id"], *[(record[k], record[h]) for k, h in keys]])
        module, meta, elem = [_read(root, record[k], record[h]) for k, h in keys]
        if module in seen:
            raise ValueError("duplicate source")
        seen.add(module)
        balance["modules"] += 1
        # Coarse buckets only. Never copy a source path or arbitrary directory into the report.
        container = module.relative_to(root).parts[0]
        bucket = container if container in {"Catalog", "Document", "CommonForm", "Report", "DataProcessor"} else "other"
        balance["kind_" + bucket] += 1
        with module.open("rb") as stream:
            raw = stream.read(MAX_INPUT_BYTES + 1)
        if len(raw) > MAX_INPUT_BYTES or _hash(raw) != record["sha256"]:
            raise ValueError("invalid module snapshot")
        text = raw.decode("utf-8")
        args = text, record["path"], meta, elem
        analysis = (probe(*args).result if mode == "probe" else analyze_dynamic_form(*args))
        for k, h in keys:
            _read(root, record[k], record[h])
        statuses[analysis.status] += 1
        if analysis.reason:
            reasons[analysis.reason] += 1
        values = analysis.metrics()
        if values["operations"] != sum(values[key] for key in ("exact", "partial", "unresolved")):
            raise ValueError("inconsistent operation counts")
        metrics.update(values)
        outcomes.update(_canonical(analysis.to_dict()) + b"\n")
        if record["id"] in labels:
            expected, excluded = _labels(labels[record["id"]], text)
            predicted = [site for site in _sites(text, analysis) if site not in excluded]
            matches.update(score(expected, predicted))
            balance["labelled_complete"] += int(analysis.status == "complete")
        else:
            balance["unlabelled_complete"] += int(analysis.status == "complete")
    return {
        "schema": SCHEMA, "revision": revision, "mode": mode,
        "corpus_sha256": _hash(_canonical(fingerprints)),
        "labels_sha256": _hash(_canonical(labels)), "output_sha256": outcomes.hexdigest(),
        "parameters": {"max_bytes": MAX_BYTES, "probe_max_bytes": MAX_INPUT_BYTES,
                       "max_depth": MAX_DOCUMENT_DEPTH, "max_nodes": MAX_DOCUMENT_NODES},
        "balance": {**balance, "labelled": len(labels), "unlabelled": len(records) - len(labels)},
        "availability": dict(statuses), "reasons": dict(reasons), "operations": dict(metrics),
        "labelled_quality": quality(matches) if labels else None,
    }


def compare(old, new):
    for field in ("schema", "corpus_sha256", "labels_sha256", "parameters"):
        if old[field] != new[field]:
            raise ValueError("incompatible measurement inputs")
    if old["mode"] not in {"strict", "probe"} or not re.fullmatch("[0-9a-f]{40}", old["revision"]):
        raise ValueError("invalid previous run")
    delta = {"previous_revision": old["revision"], "previous_mode": old["mode"]}
    for field in ("availability", "reasons", "operations", "labelled_quality"):
        a, b = old[field] or {}, new[field] or {}
        delta[field] = {}
        for key in sorted(a.keys() | b.keys()):
            if field == "reasons" and not re.fullmatch("[a-z][a-z0-9_]{0,95}", key):
                raise ValueError("invalid reason")
            if field != "reasons" and key not in b and key not in {
                "complete", "unsupported", "incomplete", "unavailable"
            }:
                raise ValueError("invalid counter")
            first, last = a.get(key, 0), b.get(key, 0)
            if first is None or last is None:
                delta[field][key] = None
            else:
                delta[field][key] = last - first
    return delta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--labels", type=Path)
    parser.add_argument("--mode", choices=("strict", "probe"), default="strict")
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()

    def load(path):
        return json.loads(path.read_bytes(), object_pairs_hook=_unique)

    repo = Path(__file__).resolve().parents[1]
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip()
    def verify_sources():
        if subprocess.check_output(["git", "status", "--porcelain", "--", "v8unpack_agent", "scripts"], cwd=repo):
            parser.error("commit the analyzer and measurement code before recording a revision")
        if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=repo, text=True).strip() != revision:
            parser.error("revision changed during analysis")

    verify_sources()
    try:
        report = measure(load(args.manifest), load(args.labels) if args.labels else {}, args.mode, revision)
        if args.previous:
            report["delta"] = compare(load(args.previous), report)
    except (OSError, ValueError, KeyError, TypeError, RecursionError):
        parser.error("check the local manifest, labels, snapshot hashes and comparison scope")
    verify_sources()
    print(json.dumps(report, sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
