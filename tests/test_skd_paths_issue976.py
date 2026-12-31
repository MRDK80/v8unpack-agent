"""Пути из docs/skd_extractor.md при одинаковом входном дереве."""

import json

import pytest

from v8unpack_agent import cli, extract_all_skd_queries, extract_skd_queries


@pytest.mark.parametrize("mode", ["single", "batch", "runner"])
def test_query_owners(tmp_path, mode):
    root = tmp_path / "export"
    first = root / "Report" / "One"
    second = root / "Report" / "Two"
    for owner, name in [(first, "B"), (second, "C"), (first, "A")]:
        template = owner / "Template" / name / "Template.bin"
        template.parent.mkdir(parents=True)
        template.write_text(
            f'<Schema><DataSet Name="{name}"><Query>SELECT 1</Query></DataSet></Schema>',
            encoding="utf-8-sig",
        )

    def publications():
        return {
            file.parent: json.loads(file.read_text(encoding="utf-8"))
            for file in tmp_path.rglob("skd_queries.json")
        }

    a, b, c = ({"name": name, "query": "SELECT 1"} for name in "ABC")
    if mode == "runner":
        args = [str(root), "--report-path", str(tmp_path / "post-run.json")]
        assert cli.main([*args, "--skip-skd"]) == 0
        assert publications() == {}
        assert cli.main(args) == 0
        assert (tmp_path / "post-run.json").is_file()
    else:
        extract = extract_skd_queries if mode == "single" else extract_all_skd_queries
        assert extract(root, write_json=False).skd_extracted
        assert publications() == {}
        assert extract(root).skd_extracted

    expected = {root: [a]} if mode == "single" else {first: [a, b], second: [c]}
    assert publications() == expected
