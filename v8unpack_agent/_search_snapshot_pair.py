"""Публикация двух поисковых снимков при единственном писателе (#936)."""
from __future__ import annotations

import filecmp
import json
import os
import shutil
import stat
import tempfile
from contextlib import suppress
from pathlib import Path

from v8unpack_agent.search_index import (
    SEARCH_INDEX_SCHEMA_V2,
    SearchIndex,
    SearchIndexError,
    _dump,
    _hash_text,
    _vector_files,
    save_index,
)


def _previous_vector(target: Path) -> Path | None:
    """Убирать только вектор, на который ссылались корректные метаданные."""
    candidates = _vector_files(target)
    if not candidates or target.is_symlink():
        return None
    try:
        data = json.loads(target.read_bytes())
        if not isinstance(data, dict) or data.get("schema") != SEARCH_INDEX_SCHEMA_V2:
            return None
        if data.pop("checksum") != _hash_text(_dump(data)):
            return None
        name = data["vectors"]["file"]
        return next((p for p in candidates if p.name == name and not p.is_symlink()), None)
    except (OSError, KeyError, TypeError, ValueError):
        return None


def _exists(path: Path) -> bool:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(mode) and not stat.S_ISLNK(mode):
        raise OSError("expected snapshot file")
    return True


def save_index_pair(
    indexes: tuple[SearchIndex, SearchIndex],
    targets: tuple[Path, Path],
    *,
    schema: str,
) -> None:
    """Сохранить проверенную пару. Пути проверяет CLI до сборки корпуса."""
    folders: list[Path] = []
    staged: list[tuple[Path, Path, Path]] = []
    moves: list[tuple[Path, Path]] = []
    obsolete: list[Path] = []

    def move(src: Path, dst: Path) -> None:
        os.replace(src, dst)
        moves.append((src, dst))

    try:
        # Каждый каталог находится на том же томе, что и его итоговый файл.
        for index, target in zip(indexes, targets, strict=True):
            folder = Path(tempfile.mkdtemp(prefix=".search-", dir=target.parent))
            folders.append(folder)
            new = folder / "new" / target.name
            new.parent.mkdir()
            save_index(index, new, schema=schema)
            staged.append((target, new, folder / "previous"))

        for target, new, _ in staged:
            old_vector = _previous_vector(target)
            if schema == SEARCH_INDEX_SCHEMA_V2:
                vector, = (p for p in new.parent.iterdir() if p != new)
                destination = target.parent / vector.name
                if _exists(destination):
                    if destination.is_symlink() or not filecmp.cmp(vector, destination, shallow=False):
                        raise OSError("vector file collision")
                else:
                    move(vector, destination)
                if old_vector == destination:
                    continue
            if old_vector is not None:
                obsolete.append(old_vector)

        # Убираем метаданные фрагментов первыми и возвращаем последними.
        # При обрыве между заменами отсутствующий уровень обнаружит query.
        for target, _, backup in staged:
            if _exists(target):
                move(target, backup)
        for target, new, _ in reversed(staged):
            move(new, target)
    except BaseException:
        try:
            for src, dst in reversed(moves):
                os.replace(dst, src)
        except OSError as exc:
            # При втором отказе не уничтожать резервные копии и не открывать
            # доступ к паре, восстановленной лишь наполовину.
            folders.clear()
            raise SearchIndexError("snapshot_recovery_required", "rebuild snapshot pair") from exc
        raise
    else:
        for path in obsolete:
            with suppress(OSError):
                path.unlink()
    finally:
        for folder in folders:
            shutil.rmtree(folder, ignore_errors=True)
