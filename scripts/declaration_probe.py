"""Local declaration experiment (#562). No change to the default adapter."""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from v8unpack_agent.dynamic_forms_context import (
    DynamicFormAnalysis,
    analyze_dynamic_form,
)
from v8unpack_agent.form_evidence import MAX_BYTES, _decode

MAX_INPUT_BYTES = 8 * 1024 * 1024


@dataclass(frozen=True)
class Probe:
    result: DynamicFormAnalysis
    original_sha256: tuple[str, str] | None = None
    compact_sha256: tuple[str, str] | None = None


def _read(path: Path) -> bytes:
    with path.open("rb") as stream:
        return stream.read(MAX_INPUT_BYTES + 1)


def _compact(raw: bytes, *, elements: bool = False) -> bytes:
    # Validate the original tree (duplicate keys, constants, depth and node budget).
    # Delete only JSON whitespace outside strings. Preserve escapes and number lexemes.
    decoded = _decode(raw)
    if not isinstance(decoded, dict):
        raise TypeError("invalid document")
    if elements and not (
        isinstance(decoded.get("tree"), list)
        and isinstance(decoded.get("data"), dict)
        and "props" in decoded and "commands" in decoded
        and (decoded["commands"] is None or isinstance(decoded["commands"], list))
    ):
        raise ValueError("unverified GUI inventory")
    quoted = False
    compact = bytearray()
    for part in re.finditer(rb'[^"\\]+|\\.|"', raw):
        chunk = part[0]
        if chunk == b'"':
            quoted = not quoted
        compact.extend(chunk if quoted else chunk.translate(None, b" \t\r\n"))
    return bytes(compact)


def _digests(meta: bytes, elem: bytes) -> tuple[str, str]:
    return hashlib.sha256(meta).hexdigest(), hashlib.sha256(elem).hexdigest()


def _unique(meta: Path, elem: Path) -> bool:
    return (meta.with_suffix(".elem.json") == elem
            and list(elem.parent.glob("*.elem.json")) == [elem])


def probe(text: str, relative_path: str, meta: Path, elem: Path) -> Probe:
    """Retry a byte-budget refusal on equivalent snapshots, never on a partial inventory."""
    initial = analyze_dynamic_form(text, relative_path, meta, elem)
    if initial.reason != "declarations_byte_budget":
        return Probe(initial)

    def fail(reason):
        return Probe(DynamicFormAnalysis("incomplete", reason))

    try:
        if not _unique(meta, elem):
            return fail("element_source_ambiguous")
        source = _read(meta), _read(elem)
        largest = max(map(len, source))
        if largest > MAX_INPUT_BYTES:
            return fail("probe_input_budget")
        if largest <= MAX_BYTES:
            return fail("declarations_snapshot_changed")
        pair = _compact(source[0]), _compact(source[1], elements=True)
        if max(map(len, pair)) > MAX_BYTES:
            return fail("probe_compact_budget")
        with TemporaryDirectory() as directory:
            metadata = Path(directory) / "Form.json"
            elements = Path(directory) / "Form.elem.json"
            metadata.write_bytes(pair[0])
            elements.write_bytes(pair[1])
            result = analyze_dynamic_form(text, relative_path, metadata, elements)
        if not _unique(meta, elem) or (_read(meta), _read(elem)) != source:
            return fail("declarations_snapshot_changed")
        return Probe(result, _digests(*source), _digests(*pair))
    except (OSError, TypeError, ValueError, RecursionError, OverflowError):
        return fail("probe_invalid_or_over_budget")
