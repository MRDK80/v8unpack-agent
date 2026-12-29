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
    """Загрузить список записей форм из forms_index.json.

    Возвращает список dict-записей. Бросает FileNotFoundError если файл
    не найден.
    """
    data = json.loads(index_path.read_text(encoding="utf-8"))
    return data.get("forms", [])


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


def _index_snapshot(
    index_path: Path,
    root: Path | None = None,
) -> tuple[
    dict[str, float],
    dict[str, str | None],
    dict[str, _Layout],
    set[str],
]:
    """Построить структуры из index_path.

    Возвращает кортеж из четырёх объектов:

    - ``mtime_map``:    dict[form_key -> baseline_mtime]  (legacy fallback)
    - ``hash_map``:     dict[form_key -> bsl_sha256 | None]
    - ``elem_map``:     путь и хеш разметки, если её состояние известно
    - ``elem_only_keys``: ключи записей с разметкой без сохранённого
      признака модуля (хеша или ненулевого времени изменения).

    ``hash_map[key]`` равны ``None``, если запись
    не содержит соответствующего поля (старый индекс).

    Fallback-поведение mtime (обратная совместимость со старым форматом):
    - Если ``bsl_mtime`` отсутствует или равно 0.0 — берём mtime с диска
      по ``bsl_path`` (старое поведение до fix #22).
    - Если ``bsl_path`` отсутствует на диске — mtime = -1.0.
    """
    mtime_map: dict[str, float] = {}
    hash_map: dict[str, str | None] = {}
    elem_map: dict[str, _Layout] = {}
    elem_only_keys: set[str] = set()

    entries = _load_index_dict(index_path)
    for e in entries:
        key = _form_key(
            e.get("object_type", ""),
            e.get("object_name", ""),
            e.get("container_name", ""),
            e.get("form_name", ""),
        )
        # --- hash ---
        hash_map[key] = e.get("bsl_sha256")    # None when absent
        if e.get("elem_sha256") or "elem_json_path" in e:
            elem_map[key] = _Layout(
                e.get("elem_sha256"), _resolve_index_path(e.get("elem_json_path"), root)
            )

        # У формы без кода bsl_path тоже заполнен (путь-заглушка).
        # Состояние диска сегодня не меняет исходный тип записи.
        stored_mtime = float(e.get("bsl_mtime", 0.0))
        if e.get("elem_json_path") and not hash_map[key] and not stored_mtime:
            elem_only_keys.add(key)
            mtime_map[key] = -1.0
        elif stored_mtime or hash_map[key]:
            mtime_map[key] = stored_mtime
        else:
            bsl = _resolve_index_path(e.get("bsl_path", ""), root)
            try:
                mtime_map[key] = bsl.stat().st_mtime if bsl is not None else -1.0
            except OSError:
                mtime_map[key] = -1.0

    return mtime_map, hash_map, elem_map, elem_only_keys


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


def _stale_keys(
    index_path: Path,
    elem_only_keys: set[str],
    root: Path | None = None,
) -> list[str]:
    """Вернуть ключи форм, чей .obj.bsl не существует на диске.

    Elem-only формы (ключи из ``elem_only_keys``) пропускаются: у них
    нет BSL по дизайну — это не признак устаревшей экстракции (#58).
    """
    stale = []
    for e in _load_index_dict(index_path):
        key = _form_key(
            e.get("object_type", ""),
            e.get("object_name", ""),
            e.get("container_name", ""),
            e.get("form_name", ""),
        )
        if key in elem_only_keys:
            # Elem-only форма — нет BSL по дизайну, stale не применяется
            continue
        bsl = _resolve_index_path(e.get("bsl_path", ""), root)
        if bsl is not None and not bsl.exists():
            stale.append(key)
    return stale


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

    # --- index_path не найден: всё новое ---
    if not ipath.exists():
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

    # --- Штатный путь ---
    try:
        index_mtime, index_hash, index_elem, elem_only_keys = _index_snapshot(
            ipath, root
        )
    except Exception as exc:  # noqa: BLE001
        logger.error("failed to load index %s: %s", ipath, exc)
        index_mtime, index_hash, index_elem, elem_only_keys = {}, {}, {}, set()

    disk_snap = _disk_snapshot(root, mode=mode)

    # --- Фикс #91: предупреждение о нулевом скане при наличии baseline ---
    if not disk_snap and index_mtime:
        logger.warning(
            "check_drift: scan of '%s' (mode=%s) returned zero forms, "
            "but baseline has %d entries; "
            "cf_export_root may be empty or have unexpected layout.",
            root,
            mode,
            len(index_mtime),
        )

    # index_keys_bsl: только BSL-формы (не elem-only) — для added/removed/modified
    index_keys_bsl = set(index_mtime) - elem_only_keys
    disk_keys = set(disk_snap)

    added = sorted(disk_keys - index_keys_bsl)
    removed = sorted(index_keys_bsl - disk_keys)

    modified: list[str] = []
    for k in sorted(index_keys_bsl & disk_keys):
        disk_mtime, disk_hash = disk_snap[k]
        baseline_hash = index_hash.get(k)  # None → old index
        if baseline_hash is not None:
            # Hash-based detection (issue #38)
            if disk_hash != baseline_hash:
                modified.append(k)
        else:
            # Legacy mtime fallback for old indexes without bsl_sha256
            if abs(disk_mtime - index_mtime[k]) > 1.0:
                modified.append(k)

    structure_modified: list[str] = []
    structure_unavailable: dict[str, str] = {}
    if index_elem:
        from v8unpack_agent.scan_forms import scan_forms as _scan_forms

        current_index = _scan_forms(root, mode=mode, include_elem_only=True)
        current_layouts = {
            form_key(e.object_type, e.object_name, e.container_name, e.form_name): e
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

    try:
        stale = sorted(_stale_keys(ipath, elem_only_keys, root))
    except Exception as exc:  # noqa: BLE001
        logger.warning("stale check failed: %s", exc)
        stale = []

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
