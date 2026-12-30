"""A successful unrelated test or a skip must not satisfy the CI gate."""
import xml.etree.ElementTree as ET

import pytest

from scripts.check_contracts import REQUIRED, summary


@pytest.mark.parametrize("problem", ["missing", "skipped", "failure", "error"])
def test_required_contracts(tmp_path, problem):
    path = tmp_path / "results.xml"
    suite = ET.Element("testsuite")
    for name in REQUIRED:
        case = ET.SubElement(suite, "testcase", classname="tests." + name)
    ET.ElementTree(suite).write(path)
    assert len(summary(path).splitlines()) == len(REQUIRED)
    if problem == "missing":
        case.set("classname", "tests.another_module")
    else:
        ET.SubElement(case, problem)
    ET.ElementTree(suite).write(path)
    with pytest.raises(ValueError, match=REQUIRED[-1]):
        summary(path)
