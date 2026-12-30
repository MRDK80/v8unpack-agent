"""Команды, подтверждённые в дополнительной выгрузке после #438."""

import json
from pathlib import Path

import pytest

from v8unpack_agent import search_cli
from v8unpack_agent.command_modules import scan_command_modules
from v8unpack_agent.modules import ModuleIndex

TYPES = ("AccumulationRegister", "DocumentJournal", "ExchangePlan", "Task")
BSL = "Процедура ОбработкаКоманды(ПараметрКоманды, ПараметрыВыполненияКоманды)\nКонецПроцедуры\n".encode()


def _module(root: Path, kind: str, command: str, *, container: str | None = None) -> Path:
    directory = root / kind / "Alpha" / (container or f"{kind}Command") / command
    directory.mkdir(parents=True)
    return directory / f"{kind}Command.obj.bsl"


@pytest.mark.parametrize("kind", TYPES)
def test_exact_layout_and_statuses(tmp_path: Path, kind: str) -> None:
    _module(tmp_path, kind, "Run").write_bytes(BSL)
    _module(tmp_path, kind, "Blank").write_bytes(b"")
    _module(tmp_path, kind, "Spaces").write_bytes(b" \r\n")
    _module(tmp_path, kind, "Broken").write_bytes(b"\xff")
    _module(tmp_path, kind, "Absent")
    wrong = _module(tmp_path, kind, "WrongCase")
    wrong.with_suffix(".BSL").write_bytes(BSL)
    index = scan_command_modules(tmp_path)
    assert ModuleIndex.from_dict(index.to_dict()) == index
    assert {e.owner_name: e.read_status for e in index} == {
        "Alpha.Run": "ok",
        "Alpha.Blank": "empty",
        "Alpha.Spaces": "whitespace_only",
        "Alpha.Broken": "read_error",
        "Alpha.Absent": "missing",
        "Alpha.WrongCase": "missing",
    }


@pytest.mark.parametrize("kind", TYPES)
def test_foreign_or_misnamed_directories_are_ignored(tmp_path: Path, kind: str) -> None:
    # Не создаём два каталога, отличающихся только регистром, в одном родителе.
    lower = _module(tmp_path / "type", kind.lower(), "Run", container=f"{kind}Command")
    lower.with_name(f"{kind}Command.obj.bsl").write_bytes(BSL)
    _module(tmp_path / "container", kind, "Run", container=f"{kind}command").write_bytes(BSL)
    foreign = _module(tmp_path / "foreign", kind, "Run", container="CatalogCommand")
    foreign.with_name("CatalogCommand.obj.bsl").write_bytes(BSL)
    for root in tmp_path.iterdir():
        assert scan_command_modules(root).total == 0


def test_same_names_reach_exact_search_with_distinct_ids(tmp_path: Path, capsys) -> None:
    paths = {}
    for kind in (*TYPES, "Catalog"):
        module = _module(tmp_path, kind, "Run")
        module.write_bytes(BSL)
        paths[f"metadata_object_command:{kind}:Alpha.Run:command"] = module.relative_to(tmp_path).as_posix()
    assert {e.module_id: e.relative_path for e in scan_command_modules(tmp_path)} == paths

    for module_id, relative_path in paths.items():
        assert search_cli.main([
            "query", str(tmp_path), "--query", module_id, "--search-mode", "exact",
            "--module-group", "commands",
        ]) == 0
        result = json.loads(capsys.readouterr().out)["context"]["dispatch"]["result"]
        assert result["status"] == "exact"
        hit, = result["hits"]
        assert hit["artifact"]["artifact_id"] == module_id
        assert hit["artifact"]["source_path"] == relative_path
