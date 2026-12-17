"""Preserve common and provider actions in separate ordinary table records."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_MODULE = """Процедура Pick()
КонецПроцедуры

Процедура Before()
КонецПроцедуры
"""
_ACTION = "e1692cc2-605b-4535-84dd-28440238746c"


def _description(folder, domain, events):
    table = {"kind": "table", "name": "Grid", "attribute": "Rows", "rect": [10, 10, 150, 100]}
    if events is not None:
        table["events"] = events
    source = folder / "form.json"
    source.write_text(json.dumps({
        "version": 1, "title": "Rows", "size": [180, 130], "module": "module.bsl",
        "attributes": [{"name": "Rows", "type": domain}],
        "pages": [{"name": "Main", "title": "", "controls": [table]}],
    }), encoding="utf-8")
    (folder / "module.bsl").write_text(_MODULE, encoding="utf-8")
    return source


def _unpack(artifact):
    form = artifact.parent / "repeat/Form/MainForm"
    assert (form / "Form.obj.bsl").read_text(encoding="utf-8-sig") == _MODULE
    return json.loads((form / "Form.elem.json").read_bytes())["data"]["Main/Grid"]["raw"]


def _action_codes(actions):
    assert actions[0] == str(len(actions) - 1)
    return [(code, kind, handler[1]) for code, kind, handler in actions[1:]]


@pytest.mark.parametrize(("family", "owner", "directory", "slot", "ordinal"), [
    ("valueTree", "", "", 3, "10000"),
    ("DocumentList", "Document", "Documents", 1, "10000"),
    ("DocumentJournalList", "DocumentJournal", "DocumentJournals", 1, "10000"),
    ("CatalogList", "Catalog", "Catalogs", 8, "10001"),
])
def test_provider_events_do_not_replace_common_events(tmp_path, family, owner, directory, slot, ordinal):
    domain: str | dict[str, str] = family
    if owner:
        metadata = tmp_path / directory / "Sample.xml"
        metadata.parent.mkdir()
        metadata.write_text(f"""<MetaDataObject>
          <{owner}><InternalInfo><GeneratedType name="{family}.Sample">
            <TypeId>d5269a84-46c1-450c-bc43-0ead82bbfb88</TypeId>
          </GeneratedType></InternalInfo><Properties><Name>Sample</Name></Properties></{owner}>
        </MetaDataObject>""", encoding="utf-8")
        domain = {"kind": "reference", "name": f"{family}.Sample"}

    provider_key = "onBeforeExpand" if family == "valueTree" else "onBeforeSetDeletionMark"
    desc = _description(tmp_path, domain, {provider_key: "Before", "onChoice": "Pick", "onRowOutput": "Before"})
    table = _unpack(generate(desc, tmp_path / "with-events", tmp_path))
    assert _action_codes(table[2][4]) == [("34", _ACTION, '"Pick"'), ("47", _ACTION, '"Before"')]
    provider = table[2][3][1]
    assert _action_codes(provider[slot]) == [(ordinal, _ACTION, '"Before"')]

    desc = _description(tmp_path, domain, None)
    baseline = _unpack(generate(desc, tmp_path / "without-events", tmp_path))
    provider[slot] = baseline[2][3][1][slot]
    assert baseline[2][4] == ["0"]
    table[2][4] = ["0"]
    assert table == baseline


def test_table_actions_can_explicitly_retain_an_unresolved_procedure(tmp_path):
    source = _description(tmp_path, "valueTree", {
        "onChoice": "Pick",
        "onRowOutput": {"unresolved": "Missing"},
        "onBeforeExpand": {"unresolved": "OldExpand"},
    })
    table = _unpack(generate(source, tmp_path / "out"))
    assert _action_codes(table[2][4]) == [("34", _ACTION, '"Pick"'), ("47", _ACTION, '"Missing"')]
    assert _action_codes(table[2][3][1][3]) == [("10000", _ACTION, '"OldExpand"')]


@pytest.mark.parametrize(("domain", "events", "error"), [
    ("valueTable", {"onBeforeExpand": "Before"}, r"\.events.*onBeforeExpand"),
    ("valueTree", {"onBeforeSetDeletionMark": "Before"}, r"\.events.*onBeforeSetDeletionMark"),
    ("valueTable", {"onUnknown": "Before"}, r"\.events.*onUnknown"),
    ("valueTable", {"onChoice": "Missing"}, r"\.events\.onChoice: procedure .* missing"),
])
def test_reject_unsupported_or_unresolved_actions(tmp_path, domain, events, error):
    with pytest.raises(ValueError, match=error):
        generate(_description(tmp_path, domain, events), tmp_path / "out")


@pytest.mark.parametrize(("family", "setting", "slot", "flag_slot"), [
    ("valueTree", "reorderRows", 3, 2),
    ("CatalogList", "hierarchicalView", 8, 3),
])
def test_provider_event_preserves_existing_table_setting(tmp_path, family, setting, slot, flag_slot):
    domain: str | dict[str, str] = family
    if family == "CatalogList":
        metadata = tmp_path / "Catalogs" / "Sample.xml"
        metadata.parent.mkdir()
        metadata.write_text("""<MetaDataObject><Catalog><InternalInfo>
          <GeneratedType name="CatalogList.Sample"><TypeId>d5269a84-46c1-450c-bc43-0ead82bbfb88</TypeId>
          </GeneratedType></InternalInfo><Properties><Name>Sample</Name></Properties>
          </Catalog></MetaDataObject>""", encoding="utf-8")
        domain = {"kind": "reference", "name": "CatalogList.Sample"}
    event = "onBeforeExpand" if family == "valueTree" else "onBeforeSetDeletionMark"
    source = _description(tmp_path, domain, {event: "Before", "onChoice": "Pick"})
    spec = json.loads(source.read_text(encoding="utf-8"))
    spec["pages"][0]["controls"][0][setting] = True
    source.write_text(json.dumps(spec), encoding="utf-8")
    raw = _unpack(generate(source, tmp_path / "out", tmp_path))
    assert raw[2][3][1][flag_slot] == "1"
    assert _action_codes(raw[2][3][1][slot])[0][2] == '"Before"'
    assert _action_codes(raw[2][4])[0][2] == '"Pick"'
