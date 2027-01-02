"""Generate an explicit ordinary-form autonumbering mode before Open."""

import json

import pytest

from examples.ordinary_form_generator.generate import generate

_MODULE = "// A document form\n"


def _source(folder, options):
    doc = folder / "form.json"
    doc.write_text(json.dumps({
        "version": 1, "title": "Numbering", "size": [240, 150],
        "module": "module.bsl", "attributes": [],
        "pages": [{"name": "Main", "title": "", "controls": []}],
        **options,
    }), encoding="utf-8")
    (folder / "module.bsl").write_text(_MODULE, encoding="utf-8")
    return doc


def _doc_options(folder):
    documents = folder / "Documents"
    documents.mkdir()
    (documents / "Sample.xml").write_text("""
    <MetaDataObject>
        <Document>
            <Properties><Name>Sample</Name></Properties>
            <InternalInfo><GeneratedType name="DocumentObject.Sample">
                <TypeId>f536c1a8-c1de-4fe9-8be1-f4eaa3a3fcf4</TypeId>
            </GeneratedType></InternalInfo>
        </Document>
    </MetaDataObject>""", encoding="utf-8")
    return {
        "attributes": [{"name": "Header", "type": {"kind": "reference", "name": "DocumentObject.Sample"}}],
        "mainAttribute": "Header",
    }


@pytest.mark.parametrize(("setting", "bsl_mode"), [("auto", "Авто"), ("disabled", "НеИспользовать")])
def test_explicit_mode_changes_only_the_form_module(tmp_path, setting, bsl_mode):
    options = _doc_options(tmp_path)
    baseline = generate(_source(tmp_path, options), tmp_path / "legacy", tmp_path).parent / "repeat/Form/MainForm"
    explicit = generate(_source(tmp_path, dict(options, autoNumbering=setting)), tmp_path / "new", tmp_path)
    explicit = explicit.parent / "repeat/Form/MainForm"
    assert (baseline / "Form.obj.bsl").read_text(encoding="utf-8-sig") == _MODULE
    assert (explicit / "Form.obj.bsl").read_text(encoding="utf-8-sig") == (
        _MODULE + f"\nЭтаФорма.Автонумерация = АвтонумерацияВФорме.{bsl_mode};\n"
    )
    old_form = json.loads((baseline / "Form.json").read_bytes())["form"]
    new_form = json.loads((explicit / "Form.json").read_bytes())["form"]
    assert old_form[0][0][1:3] == new_form[0][0][1:3]


@pytest.mark.parametrize("value", [False, None, "off", []])
def test_invalid_mode_is_rejected_before_writing_outputs(tmp_path, value):
    with pytest.raises(ValueError, match=r"description\.autoNumbering: expected auto or disabled"):
        generate(_source(tmp_path, {"autoNumbering": value}), tmp_path / "out")
    assert not (tmp_path / "out").exists()

@pytest.mark.parametrize("options", [{}, {"mainAttribute": None}, {
    "mainAttribute": "Value", "attributes": [{"name": "Value", "type": "string"}],
}])
def test_forms_without_the_autonumbering_extension_are_rejected(tmp_path, options):
    with pytest.raises(ValueError, match=r"description\.autoNumbering: requires a supported object"):
        generate(_source(tmp_path, dict(options, autoNumbering="disabled")), tmp_path / "out")
    assert not (tmp_path / "out").exists()
