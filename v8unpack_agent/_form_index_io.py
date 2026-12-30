"""Общая запись JSON для индексов форм и отчёта о дрейфе."""
from __future__ import annotations

import json
import os
import tempfile
from contextlib import suppress
from pathlib import Path


def save_index(path: Path, payload: dict, *, reject_symlink: bool = False) -> Path:
    """Заменить индекс только после успешной записи и закрытия файла рядом с ним."""
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    target = path
    if path.is_symlink():
        if reject_symlink:
            raise OSError("refusing symlink for generated index")
        target = path.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=target.parent, delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(text)
            stream.flush()
            if os.name == "posix" and target.is_file():
                os.chmod(temporary, target.stat().st_mode & 0o777)
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    except BaseException:
        if temporary is not None:
            with suppress(OSError):
                temporary.unlink()
        raise
    return path
