"""Keep the ordinary form name and default-form identity after a round trip."""

import json
from pathlib import Path

import pytest

from examples.ordinary_form_generator.generate import generate
from examples.ordinary_form_hello.create_from_scratch import write_source

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "ordinary_form_generator" / "named_form.json"


def _read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _declaration(tmp_path, overrides):
    spec = _read(EXAMPLE)
    spec.pop("formName")
    spec.update(overrides)
    source = tmp_path / EXAMPLE.name
    source.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    (tmp_path / spec["module"]).write_bytes(EXAMPLE.with_suffix(".bsl").read_bytes())
    return source


@pytest.mark.parametrize(
    ("overrides", "name"),
    [({}, "MainForm"), ({"formName": "MainForm"}, "MainForm"), ({"formName": "Форма"}, "Форма")],
)
def test_form_name_and_default_form_reference(tmp_path, overrides, name):
    source = _declaration(tmp_path, overrides)
    output = tmp_path / "out"
    assert generate(source, output) == output / "form.epf"
    for stage in ("source", "repeat"):
        form_root = output / stage / "Form"
        assert [path.name for path in form_root.iterdir()] == [name]
        form_folder = form_root / name
        form = _read(form_folder / "Form.json")
        assert form["name"] == name
        assert form["name2"] == {"ru": name}
        form_id = _read(form_folder / "Form.id.json")["uuid"]
        processing = _read(output / stage / "ExternalDataProcessor.json")
        assert processing["header"][0][3][1][1][4] == form_id
        form_copyinfo = processing["copyinfo"][0][1][1]
        assert form_copyinfo[:2] == [form_id, form_id]
        assert form_copyinfo[3][1] == f'"{name}"'


def test_named_form_with_anonymous_page_round_trips(tmp_path):
    pages = _read(EXAMPLE)["pages"]
    pages[0]["name"] = ""
    source = _declaration(tmp_path, {"formName": "Форма", "pages": pages})
    artifact = generate(source, tmp_path / "out")
    elements = _read(artifact.parent / "repeat/Form/Форма/Form.elem.json")
    assert elements["data"]["-pages-"] == ["@0"]
    assert "@0/Состояние" in elements["data"]


@pytest.mark.parametrize("invalid", [None, "", "1Form", "Пробел в имени", "../Форма", "Form.Name", 7])
def test_invalid_form_name_is_rejected_before_output(tmp_path, invalid):
    source = _declaration(tmp_path, {"formName": invalid})
    output = tmp_path / "out"
    with pytest.raises(ValueError, match=r"description\.formName: expected an identifier"):
        generate(source, output)
    assert not output.exists()


def test_source_builder_keeps_default_form_name(tmp_path):
    source = write_source(tmp_path / "out")
    assert (source / "Form/MainForm/Form.json").is_file()
