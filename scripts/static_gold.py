"""Frozen synthetic static-analysis regression set. Run as python -m scripts.static_gold."""
from __future__ import annotations

import inspect
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.form_fixture_issue500 import encoded, fixture_pair
from v8unpack_agent.command_modules import scan_command_modules
from v8unpack_agent.dynamic_forms_context import analyze_dynamic_form
from v8unpack_agent.form_evidence import FormSource, analyze_form
from v8unpack_agent.object_decoder import decode_object_attributes
from v8unpack_agent.scan_forms import scan_forms

REF = "11111111-1111-4111-8111-111111111111"
ATTR = "22222222-2222-4222-8222-222222222222"


@dataclass(frozen=True)
class Case:
    key: str
    split: str
    source: tuple
    expected: tuple[str, ...]
    reason: str
    version: int = 1

    @property
    def group(self):
        return self.key.split(".")[0]


# Expectations are literal transcriptions, independent of the scanners and their registries.
CASES = (
    Case("form.root", "dev", ("Code",), ("Code",), "Managed detached record, matching raw name and id"),
    Case("form.empty", "accept", (), (), "Zero counter and no records"),
    Case("form.pair", "accept", ("A", "B"), ("A", "B"), "Two independent detached records"),
    Case("form.conflict", "dev", ("Code",), (), "Raw and detached names disagree"),
    Case("type.scalar", "dev", (('"B"',),), ("Sample:Boolean",), "Single boolean marker"),
    Case("type.number", "dev", (('"N"', "15", "2", "1"),),
         ("Sample:Number:AllowedSign=Nonnegative,Digits=15,FractionDigits=2",),
         "Numeric precision, scale and sign slots"),
    Case("type.mixed", "accept", (('"S"', "255", "1"), ('"#"', REF)),
         ("Sample:String:AllowedLength=Variable,Length=255", "Sample:Ref#" + REF),
         "Both the bounded string and the reference belong to Sample"),
    Case("type.date", "accept", (('"D"', '"D"'),), ("Sample:Date:DateFractions=Date",),
         "Date only, without time"),
    Case("type.unknown", "dev", (('"?"',),), (), "No supported marker"),
    Case("ref.epf", "dev", ("epf", "Products"), ("CatalogRef.Products",), "Explicit unique owner"),
    Case("ref.erf", "accept", ("erf", "Products"), ("CatalogRef.Products",), "Explicit unique owner"),
    Case("ref.absent", "dev", ("epf",), (), "No supplied owner"),
    Case("ref.conflict", "accept", ("erf", "Products", "Other"), (), "Two owners of one UUID"),
    Case("bsl.catalog", "dev", ("Catalog", "Catalog"), ("metadata_object_command:Catalog:Alpha.Run:command",),
         "Known command under a catalog"),
    Case("bsl.task", "accept", ("Task", "Task"), ("metadata_object_command:Task:Alpha.Run:command",),
         "Task command, distinct from an object module"),
    Case("bsl.journal", "dev", ("DocumentJournal", "DocumentJournal"),
         ("metadata_object_command:DocumentJournal:Alpha.Run:command",), "Journal command under its own container"),
    Case("bsl.exchange", "accept", ("ExchangePlan", "ExchangePlan"),
         ("metadata_object_command:ExchangePlan:Alpha.Run:command",), "Exchange plan command, not object BSL"),
    Case("bsl.register", "accept", ("AccumulationRegister", "AccumulationRegister"),
         ("metadata_object_command:AccumulationRegister:Alpha.Run:command",), "Register command, not record set"),
    Case("bsl.foreign", "accept", ("Task", "Catalog"), (), "Mismatched command container"),
    Case("dynamic.direct", "dev", ("", 'Items.Add("X", Type("FormField"));'), ("element_add@2",),
         "Unshadowed form collection"),
    Case("dynamic.branch", "accept", ("", 'If Flag Then Items.Add("X", Type("FormField")); EndIf;'),
         ("element_add@2",), "A conditional creation site, no claim of execution"),
    Case("dynamic.shadow", "dev", ("Items", 'Items.Add("X", Type("FormField"));'), (),
         "Formal parameter hides native collection"),
    Case("dynamic.root", "accept", ("", 'Items.Add("X", Type("FormField"));'), (),
         "Root attribute hides native collection"),
    Case("dynamic.link", "dev", ("", 'X=Items.Add("X", Type("FormField"));\nX.Width=8;'),
         ("element_add@2", "property_set@3"), "Direct creation and setter in the same scope"),
    Case("dynamic.common", "accept", ("", "Shared.Build(Items);"), (), "No creation site inside this module"),
    Case("dynamic.other", "accept", ("", 'Other.Items.Add("X", Type("FormField"));'), (),
         "Unproven receiver"),
)


def _attribute(pattern):
    descriptor = ["2", ["2", ["0", "0", ATTR], "Sample", []], ['"Pattern"', *pattern]]
    return {"header": [[["8", ["27", descriptor]], "0"]]}


def _type_facts(prop):
    for variant in prop.get("TypeVariants") or [prop]:
        if variant.get("Type"):
            qualifiers = ",".join(f"{k}={v}" for k, v in sorted(variant.get("Qualifiers", {}).items()))
            yield f"{prop['Name']}:{variant['Type']}" + (":" + qualifiers if qualifiers else "")


def _external(case, root):
    suffix, *owners = case.source
    form = "Form" if suffix == "epf" else "ReportForm"
    folder = root / "external" / ("Demo." + suffix)
    module = folder / form / "Main" / (form + ".obj.bsl")
    module.parent.mkdir(parents=True)
    module.write_bytes(b"// demo")
    (folder / "ExternalDataProcessor.json").write_bytes(encoded(_attribute([['"#"', REF]])))
    for owner in owners:
        path = root / "config" / "Catalog" / owner / "Catalog.json"
        path.parent.mkdir(parents=True)
        path.write_bytes(encoded({"header": [["metadata", ["identity", "object", REF]]]}))
    kwargs = {}
    if owners and "owner_index" in inspect.signature(scan_forms).parameters:
        kwargs["owner_index"] = scan_forms(root / "config")
    index = scan_forms(root / "external", mode="external", **kwargs)
    assert len(index.forms) == 1
    name = index.resolve_reference_type(REF)
    return ([name], None) if name else ([], "unresolved")


def observe(case, root):
    """Return asserted facts and a separate reason when analysis is incomplete."""
    if case.group == "form":
        metadata, elements = fixture_pair(list(case.source))
        if case.key == "form.conflict":
            elements["props"][0]["name"] = "Other"
        evidence = analyze_form(FormSource("gold", encoded(metadata), encoded(elements)))
        return [f.name for f in evidence.facts], evidence.reason
    if case.group == "type":
        path = root / "Catalog.json"
        path.write_bytes(encoded(_attribute(case.source)))
        decoded = decode_object_attributes(path)
        facts = [fact for prop in decoded.data["Properties"] for fact in _type_facts(prop)]
        complete = decoded.ok and facts and all(p.get("TypeComplete", True) for p in decoded.data["Properties"])
        return facts, None if complete else "incomplete_type"
    if case.group == "ref":
        return _external(case, root)
    if case.group == "bsl":
        owner, kind = case.source
        filename = kind + "Command"
        module = root / owner / "Alpha" / filename / "Run" / (filename + ".obj.bsl")
        module.parent.mkdir(parents=True)
        module.write_bytes("Процедура ОбработкаКоманды(П, В)\nКонецПроцедуры\n".encode())
        return [e.module_id for e in scan_command_modules(root).entries if e.read_status == "ok"], None
    if case.group == "dynamic":
        params, body = case.source
        text = f"Procedure Build({params})\n{body}\nEndProcedure"
        meta, elem = fixture_pair(["Items" if case.key == "dynamic.root" else "Code"])
        paths = root / "Form.json", root / "Form.elem.json"
        paths[0].write_bytes(encoded(meta))
        paths[1].write_bytes(encoded(elem))
        analysis = analyze_dynamic_form(text, "Form/Module.bsl", *paths)
        if analysis.index is None:
            return [], analysis.reason
        return [f"{op.operation_kind.value}@{op.source.start_line}" for op in analysis.index.bound.operations
                if op.operation_resolution.value != "unresolved"], None
    raise ValueError(case.key)


def score(expected, observed):
    wanted, actual = Counter(expected), Counter(observed)
    return Counter(tp=sum((actual & wanted).values()), fp=sum((actual - wanted).values()),
                   fn=sum((wanted - actual).values()))


def quality(counts):
    tp = counts["tp"]
    predictions, expected = tp + counts["fp"], tp + counts["fn"]
    return {**counts, "predictions": predictions, "expected": expected,
            "precision": tp / predictions if predictions else None, "recall": tp / expected if expected else None}


def benchmark():
    groups = {}
    records = []
    for case in CASES:
        with TemporaryDirectory() as directory:
            observed, reason = observe(case, Path(directory))
        counts = score(case.expected, observed)
        summary = groups.setdefault(case.group, Counter())
        summary.update(counts)
        summary.update(cases=1, with_facts=int(bool(observed)), incomplete=int(reason is not None))
        records.append(dict(id=case.key, version=case.version, split=case.split, expected=case.expected,
                            observed=observed, reason=reason, **counts))
    return {"schema": "static-gold/1", "groups": {k: quality(v) for k, v in groups.items()}, "records": records}


if __name__ == "__main__":
    print(json.dumps(benchmark(), sort_keys=True, indent=2))
