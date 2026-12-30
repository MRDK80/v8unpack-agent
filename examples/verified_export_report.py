"""Проверка отчёта до разрешения записи (#960).

Категория: автономный пример host без модели.
Входные данные: синтетический модуль BSL в отдельном временном каталоге.
Ожидаемый результат: проверенный отчёт и описание его происхождения.
Поведение без данных: недоступный источник даёт unavailable без записи.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from examples.validated_report_executor import ReportExecutor
from v8unpack_agent.action_validation import (
    make_report_proposal,
    validate_report_action,
)
from v8unpack_agent.modules import ModuleEntry, ModuleIndex
from v8unpack_agent.report_provenance import checked_envelope
from v8unpack_agent.task_evidence import build_task_evidence


def export_report(root: Path, index: ModuleIndex, module_id: str, *, request: str,
                  output: Path, allow_write: bool = False) -> dict[str, Any]:
    """All parameters come from the host, never from tool arguments."""
    view = build_task_evidence(root, index, module_id)
    if not view.can_report:
        data = view.to_dict()
        return {"status": data["status"], "reason": data["reason"]}
    try:
        contract = view.report_contract()
    except ValueError:
        return {"status": "incomplete", "reason": "source_changed"}

    proposal = make_report_proposal(contract)
    check = validate_report_action(contract, proposal, current_bytes=contract.snapshot.raw)
    if not check.allowed or check.canonical_report is None:
        return {"status": "blocked", "reason": check.reason}
    if allow_write is not True:
        return {"status": "blocked", "reason": "write_not_authorized"}

    envelope = checked_envelope(contract, json.loads(check.canonical_report), request)
    executor = ReportExecutor(contract, root=root, output_dir=output)
    # The executor re-reads the selected source and checks again before publication.
    event = executor.execute_calls([{"name": "save_report", "arguments": proposal}])
    if event["status"] != "committed":
        return event
    return {"status": "committed", "provenance": envelope}


def demo(work: Path) -> dict[str, Any]:
    root, output = work / "input", work / "output"
    output.mkdir()
    raw = b"// Function Example() Export\nFunction Actual() Export\nEndFunction\n"
    entry = ModuleEntry("object", "metadata_object", "Catalog", "Demo",
                        "Catalog/Demo/Catalog.obj.bsl", "ok", len(raw),
                        hashlib.sha256(raw).hexdigest())
    path = root / entry.relative_path
    path.parent.mkdir(parents=True)
    path.write_bytes(raw)
    index = ModuleIndex.from_entries([entry])
    return export_report(root, index, entry.module_id, request="demo",
                         output=output, allow_write=True)


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        result = demo(Path(folder))
        print(json.dumps(result, sort_keys=True))
        raise SystemExit(0 if result["status"] == "committed" else 1)
