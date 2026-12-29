"""drift_checker — детект дрейфа форм через FormScanIndex.

Реализует issues #10, #38, #40, #58, #73.

Сравнивает текущее состояние cf_export_root с ранее сохранённым
FormScanIndex (forms_index.json) и определяет рассинхрон:
какие формы добавились, удалились или изменились.

Алгоритм детекции ``modified`` (issue #38):
- Если в baseline-индексе есть поле ``bsl_sha256`` — сравниваем хэш текущего
  BSL-файла с сохранённым. Изменение только ``mtime`` / пересоздание файла с
  тем же содержимым **не** даёт ``modified``.
- Если ``bsl_sha256`` в индексе отсутствует (старый формат без hash-поля) —
  используется legacy-fallback через ``bsl_mtime`` (поведение до fix #38).

Алгоритм детекции ``structure_modified`` (issue #40, #58):
- Независимый от ``modified`` сигнал: сравнивается ``elem_sha256`` из
  baseline-индекса с хэшем текущего нормализованного дерева элементов.
- Появление и исчезновение файла определяются по сохранённому пути.
- Правка кода формы без изменения разметки: ``modified`` есть,
  ``structure_modified`` нет.
- Добавление/удаления элемента без правки кода: ``structure_modified`` есть,
  ``modified`` нет.
- Elem-only формы (без .obj.bsl) участвуют в ``structure_modified``:
  они присутствуют в index_elem, но отсутствуют в disk_snapshot (нет BSL).
  Пересканирование выполняется с include_elem_only=True.

Поддержка external-layout (issue #73):
- ``_disk_snapshot`` принимает параметр ``mode`` и делегирует обход
  в ``scan_forms(mode=mode, include_elem_only=False)``.
  Собственный hard-coded обход удалён — дублирования логики нет.
- ``check_drift`` принимает параметр ``mode`` (default ``'config'``) и
  пробрасывает его в ``_disk_snapshot`` и в ``scan_forms`` при вычислении
  ``structure_modified``.

OS-нейтральность:
- Пути строятся через pathlib / os.path.join.
- Текст читается/пишется как UTF-8 явно.
- Устройство (CPU/GPU) не предполагается — модуль не использует
  тензорные операции.

Изменения (issue #91):
- ``check_drift`` бросает ``NotADirectoryError``, если ``cf_export_root``
  не является существующей директорией.
- Если скан валидной директории дал ноль форм — выдаётся WARNING через
  ``logger.warning`` (предупреждение о тихом сценарии).
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath
from typing import Literal

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Тип ключа формы: object_type/object_name/container_name/form_name
# Для CommonForm-layout object_name пустой: "CommonForm//CommonForm/ФормаИмя"
# ---------------------------------------------------------------------------
_KEY_SEP = "/"


def form_key(
    object_type: str,
    object_name: str,
    container_name: str,
    form_name: str,
) -> str:
    """Собрать составной ключ формы для индексов и drift-отчётов.

    Формат — ``object_type/object_name/container_name/form_name`` с разделителем
    ``_KEY_SEP``. Ключ участвует в сравнении ``forms_index.json`` со снимком
    диска и в полях :class:`DriftReport`, поэтому формат стабилен: менять его
    нельзя без миграции существующих индексов (issue #134).

    Для CommonForm-layout ``container_name`` бывает пустым, и в ключе появляется
    двойной разделитель — это ожидаемое поведение, а не ошибка. Компоненты
    подставляются как есть, без нормализации регистра и без замены разделителей
    файловой системы.

    Parameters
    ----------
    object_type, object_name, container_name, form_name:
        Строковые компоненты ключа в порядке их следования в результате.

    Returns
    -------
    str
        Составной ключ формы.
    """
    return _KEY_SEP.join([object_type, object_name, container_name, form_name])


# Обратная совместимость (issue #134): приватное имя остаётся тонким алиасом
# публичной функции, второй реализации нет — ``_form_key is form_key``.
_form_key = form_key


def _snapshot_key(object_type: str, object_name: str, container: str, name: str) -> str:
    # Старые и текущие elem-only записи CommonForm не содержат object_type.
    # При появлении BSL сканер заполняет его именем контейнера.
    if not object_type and not object_name and container == "CommonForm":
        object_type = container
    return form_key(object_type, object_name, container, name)


def _sha256_file(path: Path) -> str | None:
    """Вернуть hex-дайджест SHA-256 содержимого файла или None при ошибке."""
    try:
        h = hashlib.sha256()
        with path.open("rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except OSError:
        return None


# ---------------------------------------------------------------------------
# DriftReport
# ---------------------------------------------------------------------------

@dataclass
class DriftReport:
    """Результат проверки дрейфа."""

    has_drift: bool
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    modified: list[str] = field(default_factory=list)
    stale_extractions: list[str] = field(default_factory=list)
    structure_modified: list[str] = field(default_factory=list)
    checked_at: str = ""
    structure_unavailable: dict[str, str] = field(default_factory=dict)

    def save_to(self, path: Path) -> Path:
        """Сохранить отчёт как UTF-8 JSON."""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            json.dumps(asdict(self), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return p

    @classmethod
    def load_from(cls, path: Path) -> DriftReport:
        """Загрузить отчёт из JSON."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        # Обратная совместимость: старые отчёты без structure_modified
        data.setdefault("structure_modified", [])
        return cls(**data)


# ---------------------------------------------------------------------------
# Внутренние функции
# ---------------------------------------------------------------------------

def _load_index_dict(index_path: Path) -> list[dict]:
    """Проверить структуру до сравнения. Старые индексы могут не иметь хешей."""
    from v8unpack_agent.scan_forms import (
        INDEX_SCHEMA_VERSION,
        LEGACY_INDEX_SCHEMA_VERSION,
    )

    data = json.loads(index_path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("expected a FormScanIndex object")  # noqa: TRY004 — неверное содержимое файла
    version = data.get("schema_version", LEGACY_INDEX_SCHEMA_VERSION)
    if type(version) is not int or version not in (LEGACY_INDEX_SCHEMA_VERSION, INDEX_SCHEMA_VERSION):
        raise ValueError(f"unsupported FormScanIndex schema version: {version!r}")
    rows = data.get("forms")
    if not isinstance(rows, list):
        raise ValueError("FormScanIndex.forms must be a list")  # noqa: TRY004 — неверное содержимое файла
    identity = ("object_type", "object_name", "container_name", "form_name")
    for pos, row in enumerate(rows):
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) for k in identity):
            raise ValueError(f"invalid form identity at forms[{pos}]")
        for key in ("bsl_path", "elem_json_path", "bsl_sha256", "elem_sha256"):
            if row.get(key) is not None and not isinstance(row[key], str):
                raise ValueError(f"invalid {key} at forms[{pos}]")
        mtime = row.get("bsl_mtime", 0.0)
        if type(mtime) not in (int, float) or not math.isfinite(mtime):
            raise ValueError(f"invalid bsl_mtime at forms[{pos}]")
        if version == LEGACY_INDEX_SCHEMA_VERSION and not row.get("elem_json_path"):
            # Отсутствие сведений в старой схеме не доказывает отсутствие файла.
            row.pop("elem_json_path", None)
    return rows


def _resolve_index_path(raw: str | None, root: Path | None) -> Path | None:
    """Разрешить путь записи индекса относительно корня выгрузки (issue #239).

    Схема 2 хранит относительные пути, поэтому существование файла и mtime
    проверяются относительно ``root``, а не текущего каталога процесса.
    Legacy-схема 1 хранит абсолютные пути — они возвращаются без изменений.
    """
    if not raw:
        return None
    candidate = Path(raw)
    if root is None or candidate.is_absolute() or PureWindowsPath(raw).drive:
        return candidate
    return root / candidate


@dataclass(frozen=True)
class _Layout:
    digest: str | None
    path: Path | None


@dataclass(frozen=True)
class _Baseline:
    bsl_path: Path | None
    mtime: float
    digest: str | None
    elem_only: bool
    layout: _Layout | None


def _index_snapshot(index_path: Path, root: Path) -> dict[str, _Baseline]:
    """Прочитать все признаки исходной формы из одной версии индекса."""
    baseline = {}
    for row in _load_index_dict(index_path):
        key = _snapshot_key(row["object_type"], row["object_name"], row["container_name"], row["form_name"])
        layout = None
        if row.get("elem_sha256") or "elem_json_path" in row:
            layout = _Layout(
                row.get("elem_sha256"), _resolve_index_path(row.get("elem_json_path"), root)
            )
        bsl = _resolve_index_path(row.get("bsl_path"), root)
        digest = row.get("bsl_sha256")
        mtime = float(row.get("bsl_mtime", 0.0))
        # У формы без кода bsl_path тоже заполнен (путь-заглушка).
        elem_only = bool(row.get("elem_json_path") and not digest and not mtime)
        if not elem_only and not digest and not mtime:
            try:
                mtime = bsl.stat().st_mtime if bsl is not None else -1.0
            except OSError:
                mtime = -1.0
        baseline[key] = _Baseline(bsl, mtime, digest, elem_only, layout)
    return baseline


def _disk_snapshot(
    cf_export_root: Path,
    mode: Literal["config", "external"] = "config",
) -> dict[str, tuple[float, str | None]]:
    """Обойти cf_export_root и вернуть dict[form_key -> (bsl_mtime, bsl_sha256)].

    Делегирует обход в ``scan_forms(mode=mode, include_elem_only=False)``.
    Поддерживает оба layout: ``config`` (4-уровневый и 3-уровневый CommonForm)
    и ``external`` (External/<объект>/<контейнер>/<форма>/, issue #73).
    Форма без .obj.bsl не включается (include_elem_only=False).
    Best-effort: ошибки одной формы не останавливают обход (внутри scan_forms).
    """
    from v8unpack_agent.scan_forms import scan_forms as _scan_forms

    root = Path(cf_export_root)
    if not root.is_dir():
        return {}

    idx = _scan_forms(root, mode=mode, include_elem_only=False)
    return {
        _form_key(
            e.object_type, e.object_name, e.container_name, e.form_name
        ): (e.bsl_mtime, e.bsl_sha256)
        for e in idx.forms
        if e.bsl_path.exists()
    }


# ---------------------------------------------------------------------------
# Публичный API
# ---------------------------------------------------------------------------

def check_drift(
    cf_export_root: Path,
    index_path: Path,
    save_to: Path | None = None,
    mode: Literal["config", "external"] = "config",
) -> DriftReport:
    """Сравнить cf_export_root с сохранённым FormScanIndex.

    Параметры
    ---------
    cf_export_root:
        Корень выгрузки (тот же, что передаётся в scan_forms).
        Должен быть существующей директорией; иначе бросает
        ``NotADirectoryError``.
    index_path:
        Путь к forms_index.json, созданному scan_forms().
        Если файл не найден — все формы на диске считаются новыми
        (has_drift=True, added=все).
    save_to:
        Если задан, сохранить DriftReport как JSON по этому пути.
    mode:
        Режим обхода диска: ``'config'`` (по умолчанию) или ``'external'``.
        Должен совпадать с режимом, использованным при создании baseline
        через ``scan_forms``. Пробрасывается в ``_disk_snapshot`` и в
        ``scan_forms`` при вычислении ``structure_modified`` (issue #73).

    Возвращает
    ----------
    :class:`DriftReport` с полями added / removed / modified /
    stale_extractions / structure_modified / has_drift.

    Исключения
    ----------
    NotADirectoryError:
        Если ``cf_export_root`` не является существующей директорией
        (несуществующий путь или файл вместо директории).

    OSError:
        Не удалось прочитать существующий индекс.
    ValueError:
        Повреждён JSON, неверны версия или данные индекса либо отчёт
        указывает на сам индекс.

    Детекция ``modified`` (issue #38):
    - При наличии ``bsl_sha256`` в baseline сравнивается hash текущего
      BSL-файла с сохранённым. Изменение только ``mtime`` не даёт
      ``modified``.
    - Без ``bsl_sha256`` (старый индекс) используется legacy-fallback
      через ``bsl_mtime``.

    Детекция ``structure_modified`` (issue #40, #58):
    - При наличии ``elem_sha256`` в baseline пересчитывается хэш
      нормализованного дерева элементов текущей формы через scan_forms
      (``elem_sha256`` из нового сканирования) и сравнивается с baseline.
    - Для записей с известным состоянием учитывается появление и удаление файла.
    - Сигнал независим от ``modified``.
    - Elem-only формы (#58): участвуют в ``structure_modified`` напрямую
      через ``index_elem`` (не требуют присутствия в disk_snapshot).
      Пересканирование выполняется с ``include_elem_only=True``.
    """
    root = Path(cf_export_root)
    ipath = Path(index_path)
    now = datetime.now(tz=timezone.utc).isoformat()

    # --- Фикс #91: проверяем, что cf_export_root — существующая директория ---
    if not root.is_dir():
        raise NotADirectoryError(
            f"cf_export_root must be an existing directory: {root}"
        )

    if save_to is not None:
        target = Path(save_to)
        if target.resolve() == ipath.resolve() or (
            target.exists() and ipath.exists() and target.samefile(ipath)
        ):
            raise ValueError("save_to must differ from index_path")

    try:
        baseline = _index_snapshot(ipath, root)
    except FileNotFoundError:
        disk = _disk_snapshot(root, mode=mode)
        # --- Фикс #91: предупреждение о нулевом скане ---
        if not disk:
            logger.warning(
                "check_drift: scan of '%s' (mode=%s) returned zero forms; "
                "cf_export_root may be empty or have unexpected layout.",
                root,
                mode,
            )
        report = DriftReport(
            has_drift=bool(disk),
            added=sorted(disk),
            removed=[],
            modified=[],
            stale_extractions=[],
            structure_modified=[],
            checked_at=now,
        )
        if save_to:
            report.save_to(Path(save_to))
        return report

    disk_snap = _disk_snapshot(root, mode=mode)

    # --- Фикс #91: предупреждение о нулевом скане при наличии baseline ---
    if not disk_snap and baseline:
        logger.warning(
            "check_drift: scan of '%s' (mode=%s) returned zero forms, "
            "but baseline has %d entries; "
            "cf_export_root may be empty or have unexpected layout.",
            root,
            mode,
            len(baseline),
        )

    # index_keys_bsl: только BSL-формы (не elem-only) — для added/removed/modified
    index_keys_bsl = {k for k, row in baseline.items() if not row.elem_only}
    disk_keys = set(disk_snap)

    added = sorted(disk_keys - index_keys_bsl)
    removed = sorted(index_keys_bsl - disk_keys)

    modified: list[str] = []
    for k in sorted(index_keys_bsl & disk_keys):
        disk_mtime, disk_hash = disk_snap[k]
        baseline_hash = baseline[k].digest  # None → old index
        if baseline_hash is not None:
            # Hash-based detection (issue #38)
            if disk_hash != baseline_hash:
                modified.append(k)
        else:
            # Legacy mtime fallback for old indexes without bsl_sha256
            if abs(disk_mtime - baseline[k].mtime) > 1.0:
                modified.append(k)

    structure_modified: list[str] = []
    structure_unavailable: dict[str, str] = {}
    index_elem = {k: row.layout for k, row in baseline.items() if row.layout is not None}
    if index_elem:
        from v8unpack_agent.scan_forms import scan_forms as _scan_forms

        current_index = _scan_forms(root, mode=mode, include_elem_only=True)
        current_layouts = {
            _snapshot_key(e.object_type, e.object_name, e.container_name, e.form_name): e
            for e in current_index.forms if e.elem_json_path
        }
        for key, previous in sorted(index_elem.items()):
            current = current_layouts.get(key)
            if current is None:
                if previous.path is not None:
                    try:
                        previous.path.stat()
                    except FileNotFoundError:
                        structure_modified.append(key)
                    except OSError:
                        structure_unavailable[key] = "read_error"
                    else:
                        structure_unavailable[key] = "not_scanned"
                elif previous.digest:
                    structure_modified.append(key)
            elif previous.digest:
                if not current.elem_sha256:
                    structure_unavailable[key] = current.elem_failure or "not_scanned"
                elif current.elem_sha256 != previous.digest:
                    structure_modified.append(key)
            elif previous.path is None:
                structure_modified.append(key)

    stale = sorted(
        k for k, row in baseline.items()
        if not row.elem_only and row.bsl_path is not None and not row.bsl_path.exists()
    )

    has_drift = bool(added or removed or modified or stale or structure_modified or structure_unavailable)

    report = DriftReport(
        has_drift=has_drift,
        added=added,
        removed=removed,
        modified=modified,
        stale_extractions=stale,
        structure_modified=structure_modified,
        structure_unavailable=structure_unavailable,
        checked_at=now,
    )
    if save_to:
        report.save_to(Path(save_to))
    return report
