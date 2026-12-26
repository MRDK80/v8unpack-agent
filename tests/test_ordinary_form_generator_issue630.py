"""Preserve unnamed pages and page membership, including distinct unnamed siblings."""

import json
from pathlib import Path

import pytest
from v8unpack import helper
from v8unpack.MetaDataObject.Form.FormElements27.Panel import Panel
from v8unpack.v8unpack import build, extract

from examples.ordinary_form_generator.generate import generate


def _source(folder: Path, names: list) -> Path:
    pages = []
    for index, name in enumerate(names):
        control = {"kind": "field", "name": f"Field{index}", "rect": [2, 4, 60, 16], "attribute": "Text"}
        pages.append({"name": name, "title": f"Tab {index}", "controls": [control]})
    panel = {"kind": "panel", "name": "Tabs", "rect": [5, 5, 150, 100], "pages": pages}
    description = {
        "version": 1, "title": "Sample", "size": [180, 130], "module": "demo.bsl",
        "attributes": [{"name": "Text", "type": "string"}],
        "pages": [{"name": "", "title": "Main", "controls": [panel]}],
    }
    source = folder / "form.json"
    source.write_text(json.dumps(description), encoding="utf-8")
    (folder / "demo.bsl").write_text("// Synthetic page test\n", encoding="utf-8")
    return source


def _read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _assert_packed_pages(epf: Path, output: Path, scratch: Path):
    # Inspect the packed stream before saby collapses page records by name.
    extract(str(epf), str(output), temp_dir=str(scratch), processes=1, options={"auto_include": False})
    uid = _read(output / "Form" / "MainForm" / "Form.id.json")["uuid"]
    root, = helper.brace_file_read(str(scratch / "decode_stage_1" / "0" / f"{uid}.0"), "form")
    panel = root[1][2]
    main_style = panel[1][1]
    main_pages = main_style[Panel.pages_offset(main_style)]
    assert main_pages[1] == "1"
    assert (main_pages[2][6], main_pages[2][1][2][1]) == ('""', '"Main"')
    tabs = panel[2][1]
    assert tabs[-3][-5] == "0"
    style = tabs[2][1]
    pages = style[Panel.pages_offset(style)]
    assert pages[1] == "3"
    assert [(p[6], p[1][2][1]) for p in pages[2:5]] == [
        ('""', '"Tab 0"'), ('"Named"', '"Tab 1"'), ('""', '"Tab 2"'),
    ]
    assert [(c[-2][1], c[-3][-5]) for c in tabs[-1][1:]] == [
        ('"Field0"', "0"), ('"Field1"', "1"), ('"Field2"', "2"),
    ]


def test_unnamed_pages_can_be_rebuilt_from_repeated_extraction(tmp_path: Path):
    source = _source(tmp_path, ["", "Named", ""])
    artifact = generate(source, tmp_path / "first")
    _assert_packed_pages(artifact, tmp_path / "raw-first", tmp_path / "scratch-first")

    repeat = artifact.parent / "repeat"
    elements = _read(repeat / "Form" / "MainForm" / "Form.elem.json")
    keys = elements["data"]
    assert keys["-pages-"] == ["@0"]
    assert keys["@0/Tabs/-pages-"] == ["@0", "Named", "@2"]
    for index, page in enumerate(keys["@0/Tabs/-pages-"]):
        assert keys[f"@0/Tabs/{page}/Field{index}"]["prop"] == "Text"

    rebuilt = tmp_path / "rebuilt.epf"
    build(str(repeat), str(rebuilt), processes=1, options={"auto_include": False})
    _assert_packed_pages(rebuilt, tmp_path / "raw-second", tmp_path / "scratch-second")


@pytest.mark.parametrize(
    ("names", "error"),
    [(["Named", "named"], "duplicate name"), ([None], "expected an identifier"),
     ([" "], "expected an identifier"), (["@0"], "expected an identifier")],
)
def test_invalid_page_names_are_rejected_before_build(tmp_path: Path, names: list, error: str):
    output = tmp_path / "build"
    with pytest.raises(ValueError, match=error):
        generate(_source(tmp_path, names), output)
    assert not output.exists()
