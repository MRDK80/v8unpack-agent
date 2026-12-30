"""Corpus decisions must agree with the exact catalog and the owner cards (#964)."""

from collections import Counter
from types import SimpleNamespace

from v8unpack_agent.common_modules import scan_common_modules
from v8unpack_agent.modules import ModuleEntry, ModuleIndex
from v8unpack_agent.search_api import search_with_context
from v8unpack_agent.search_corpus import FormReadFailure, build_search_corpus
from v8unpack_agent.search_fragments import fragment_corpus


def _form(name, text):
    return SimpleNamespace(
        object_type="Catalog",
        object_name="Alpha",
        container_name="CatalogForm",
        form_name=name,
        metadata={"form_path": f"Catalog/Alpha/CatalogForm/{name}"},
        bsl_text=text,
    )


def _mixed(root, reverse=False):
    entries = [
        ModuleEntry(
            "object",
            "metadata_object",
            "Catalog",
            "Beta",
            "Catalog/Beta/Catalog.obj.bsl",
            "missing",
        ),
        ModuleEntry(
            "object",
            "metadata_object",
            "Catalog",
            "Alpha",
            "Catalog/Alpha/Catalog.obj.bsl",
            "ok",
        ),
    ]
    path = root / entries[1].relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"// object\r\n")
    forms = [
        _form("Main", "// selected\r\n"),
        _form("Blank", " "),
        FormReadFailure("Catalog", "Alpha", "CatalogForm", "Main"),
        FormReadFailure("Catalog", "Alpha", "CatalogForm", ""),
    ]
    if reverse:
        entries.reverse()
        forms.reverse()
    return build_search_corpus(
        root, module_index=ModuleIndex.from_entries(entries), forms=forms
    )


def test_one_report_row_per_document_and_link(tmp_path):
    corpus = _mixed(tmp_path)
    docs = {d.document_id: d.text for d in corpus.documents.documents}
    assert Counter(row.artifact_id for row in corpus.report.included) == Counter(
        docs.keys()
    )
    assert Counter(
        (row.artifact_id, row.owner_id, row.owner_basis)
        for row in corpus.report.items
        if row.owner_id
    ) == Counter(
        (link.artifact.artifact_id, link.owner.owner_id, link.basis)
        for link in corpus.owner_links
    )
    assert corpus.report.counts() == {
        "module_index": {"included": 1, "missing": 1},
        "forms": {
            "included": 1,
            "duplicate_artifact": 1,
            "whitespace_only": 1,
            "invalid_identity": 1,
        },
        "owner_cards": {"included": 2},
    }
    assert len(corpus.owner_links) == 4
    form = "form:Catalog/Alpha/CatalogForm/Main"
    assert docs[form] == "// selected\n"
    assert docs["metadata_object:Catalog:Alpha:object"] == "// object\n"
    alpha = docs["owner:metadata_object:Catalog:Alpha"]
    assert alpha.count(form) == 1
    assert "form:Catalog/Alpha/CatalogForm/Blank basis=form_key" in alpha
    beta = docs["owner:metadata_object:Catalog:Beta"]
    assert "metadata_object:Catalog:Beta:object basis=module_entry" in beta
    assert "metadata_object:Catalog:Beta:object" not in docs


def test_reordered_inputs_preserve_corpus_and_exact_search(tmp_path):
    first, second = _mixed(tmp_path), _mixed(tmp_path, reverse=True)
    assert first.to_json() == second.to_json()
    assert first.documents.to_json(include_text=True) == second.documents.to_json(
        include_text=True
    )
    for artifact in (
        "form:Catalog/Alpha/CatalogForm/Main",
        "owner:metadata_object:Catalog:Beta",
    ):
        results = [
            search_with_context(
                fragment_corpus(corpus), artifact, search_mode="exact", max_chars=-1
            )
            for corpus in (first, second)
        ]
        assert results[0].to_json(include_text=True) == results[1].to_json(
            include_text=True
        )
        (hit,) = results[0].dispatch.result.hits
        assert hit.artifact.artifact_id == artifact
        assert results[0].status == "built"


def test_second_source_cannot_replace_excluded_module(tmp_path):
    relative = "CommonModule/Shared/CommonModule.obj.bsl"
    path = tmp_path / relative
    path.parent.mkdir(parents=True)
    path.write_bytes(b"// readable second source\n")
    entry = ModuleEntry(
        "common_module",
        "common_module",
        "CommonModule",
        "Shared",
        relative,
        "read_error",
    )
    corpus = build_search_corpus(
        tmp_path,
        module_index=ModuleIndex.from_entries([entry]),
        common_modules=scan_common_modules(tmp_path),
    )
    assert [(row.source, row.reason) for row in corpus.report.excluded] == [
        ("module_index", "read_error"),
        ("common_modules", "duplicate_artifact"),
    ]
    (link,) = corpus.owner_links
    (card,) = corpus.documents.documents
    assert link.artifact.artifact_id == entry.module_id
    assert card.document_id == link.owner.owner_id
    assert card.text.count(entry.module_id) == 1
