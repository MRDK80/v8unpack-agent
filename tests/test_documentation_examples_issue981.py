"""Исполняемые блоки быстрого старта и шаблон с адаптером (#981)."""
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import test_ordinary_form_data as forms

from v8unpack_agent import (
    FormArtifact,
    FormsIndex,
    discover_form_sources,
    ordinary_form_cli,
    search_cli,
)
from v8unpack_agent.ordinary_form_data import capture_ordinary_form

ROOT = Path(__file__).resolve().parents[1]
extraction = forms.extraction

# Документ, раздел, язык первого блока в разделе.
EXAMPLES = {
    "pipeline_template": ("README.md", "Быстрый старт: Python", "python"),
    "erf": ("docs/skd_extractor.md", "Распаковка внешнего отчёта", "python"),
    "search": ("README.md", "Быстрый старт: общий поиск", "bash"),
    "restore": ("README.md", "Восстановление обычной формы", "bash"),
    "generate": ("examples/ordinary_form_generator/README.md", "Сборка и проверка", "bash"),
}


def _block(name):
    document, heading, language = EXAMPLES[name]
    text = (ROOT / document).read_text(encoding="utf-8")
    marker = f"\n## {heading}\n"
    assert text.count(marker) == 1
    section = text.split(marker)[1].split("\n## ", 1)[0]
    _, fence, body = section.partition(f"```{language}\n")
    code, end, _ = body.partition("\n```")
    assert fence and end and code.strip()
    return code


def _python(code, cwd):
    script = cwd / "example.py"
    script.write_text(code, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-X", "utf8", str(script)], cwd=cwd,
        env={**os.environ, "PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8"},
        capture_output=True, encoding="utf-8", check=True,
    ).stdout


def test_pipeline_template_with_synthetic_adapter(tmp_path):
    code = _block("pipeline_template")
    placeholder = 'raise NotImplementedError("подключите распаковщик Form.bin")'
    assert code.count(placeholder) == 1
    dump = tmp_path / "unpacked_cf"
    binary = dump / "Catalog" / "A" / "Forms" / "Main" / "Ext" / "Form.bin"
    binary.parent.mkdir(parents=True)
    binary.write_bytes(b"// synthetic module")
    source, = discover_form_sources(dump)
    adapter = """module = FormArtifact.for_source(root, source).paths["object_module"]
    module.parent.mkdir(parents=True)
    module.write_bytes(source.bin_path.read_bytes())"""
    assert "Найдено форм: 1" in _python(code.replace(placeholder, adapter), tmp_path)
    index = FormsIndex.load(tmp_path / "forms_index.json")
    assert index.get(source.form_id).extraction_ok
    module = FormArtifact.for_source(tmp_path / "text_layer", source).paths["object_module"]
    assert module.read_bytes() == binary.read_bytes()


def test_standalone_erf_example(tmp_path):
    output = _python(_block("erf"), tmp_path)
    assert output.splitlines()[0] == "demo SELECT 1"
    assert "[skd=schema_without_query]" in output


def test_search_commands(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    module = Path("export/CommonModule/Форма/Ext/Module.bsl")
    module.parent.mkdir(parents=True)
    module.write_text("Процедура Форма() Экспорт\nКонецПроцедуры\n", encoding="utf-8")
    build, query = _block("search").splitlines()
    for command, line in (("build", build), ("query", query)):
        argv = shlex.split(line)
        assert argv[:4] == ["python", "-m", "v8unpack_agent.search_cli", command]
        assert search_cli.main(argv[3:]) == 0
        data = json.loads(capsys.readouterr().out)
        assert data["schema"] == "search_cli/1" and data["command"] == command
        assert data["status"] == "ok" and Path("index.json").is_file()
    assert data["snapshot"]["freshness"] == "fresh" and data["snapshot"]["loaded"]
    assert data["context"]["included"]


def test_restore_command(extraction, monkeypatch):
    root, _ = extraction
    monkeypatch.chdir(root)
    capture = capture_ordinary_form(root, "Form/Main")
    Path("capture.json").write_text(json.dumps(capture), encoding="utf-8")
    argv = shlex.split(_block("restore"))
    assert argv[:2] == ["v8unpack-agent", "restore-ordinary-form"]
    assert ordinary_form_cli.main(argv[1:]) == 0
    restored = Path("restored-form")
    assert {p.name for p in restored.iterdir()} == {
        "Form.json", "Form.id.json", "Form.elem.json", "Form.obj.bsl"
    }
    assert json.loads((restored / "Form.elem.json").read_bytes()) == capture["elements"]
    assert (restored / "Form.obj.bsl").read_bytes() == capture["module"].encode()



def test_generate_command_from_checkout(tmp_path):
    setup, command = _block("generate").split("\n", 1)
    assert setup == "WORK=$(mktemp -d)"
    argv = shlex.split(command.replace(chr(92) + chr(10), " "))
    assert argv[:3] == ["python", "-m", "examples.ordinary_form_generator.generate"]
    assert argv[-1] == "$WORK/build"
    output = tmp_path / "build"
    run = subprocess.run(
        [sys.executable, "-X", "utf8", *argv[1:-1], str(output)], cwd=ROOT,
        capture_output=True, encoding="utf-8", check=True,
    )
    assert f"Verified EPF: {output / 'form.epf'}" in run.stdout
    assert (output / "form.epf").stat().st_size > 0
    repeat = output / "repeat/Form/MainForm"
    assert {"Form.json", "Form.id.json", "Form.elem.json", "Form.obj.bsl"} <= {
        artifact.name for artifact in repeat.iterdir()
    }
    assert "ShowContract" in (repeat / "Form.obj.bsl").read_text(encoding="utf-8-sig")
