"""An optional table header setting changes only the verified flag bit."""

import json
from copy import deepcopy

import pytest

from examples.ordinary_form_generator.generate import generate


def _source(folder, setting, domain="valueTree"):
    source = folder / "form.json"
    control = {"kind": "table", "name": "Grid", "attribute": "Rows", "rect": [8, 8, 190, 100]}
    control.update(setting)
    source.write_text(json.dumps({
        "version": 1, "title": "Header", "size": [200, 120], "module": "form.bsl",
        "attributes": [{"name": "Rows", "type": domain}],
        "pages": [{"name": "Main", "title": "", "controls": [control]}],
    }), encoding="utf-8")
    (folder / "form.bsl").write_text("// No action\n", encoding="utf-8")
    return source


def _table(artifact):
    path = artifact.parent / "repeat/Form/MainForm/Form.elem.json"
    return json.loads(path.read_bytes())["data"]["Main/Grid"]["raw"]


def test_hidden_header_clears_only_the_low_table_flag(tmp_path):
    baseline = _table(generate(_source(tmp_path, {}), tmp_path / "baseline"))
    visible = _table(generate(_source(tmp_path, {"showHeader": True}), tmp_path / "visible"))
    hidden = _table(generate(_source(tmp_path, {"showHeader": False}), tmp_path / "hidden"))

    assert visible == baseline
    assert int(baseline[2][2][1][1]) & 1
    expected = deepcopy(baseline)
    flags = expected[2][2][1]
    flags[1] = str(int(flags[1]) & ~1)
    assert hidden == expected


@pytest.mark.parametrize("value", [None, 0, "false"])
def test_header_setting_requires_a_boolean(tmp_path, value):
    with pytest.raises(ValueError, match=r"\.showHeader: expected true or false"):
        generate(_source(tmp_path, {"showHeader": value}), tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_hidden_header_requires_a_verified_table_provider(tmp_path):
    with pytest.raises(ValueError, match=r"\.showHeader: requires a FilterCriterionList or valueTree provider"):
        generate(_source(tmp_path, {"showHeader": False}, "valueList"), tmp_path / "out")
    assert not (tmp_path / "out").exists()
