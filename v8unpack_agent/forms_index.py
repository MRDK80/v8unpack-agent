"""forms_index — реестр распакованных форм с контролем рассинхрона.

JSON-файл рядом с выгрузкой, с записью по каждой форме. Индекс — **не**
источник истины (источник — ``Form.bin`` в выгрузке), а **карта актуальности**:
по ``bin_mtime`` vs ``unpacked_mtime`` мгновенно видно, для каких форм
распаковка устарела.

В индекс кладётся только то, что нужно для маршрутизации к текстам и проверки
свежести. **Никакого** содержимого ``Form.bin``, никаких строк подключения,
имён баз/хостов — индекс должен оставаться обезличенным, чтобы его можно было
коммитить в репозиторий вместе с выгрузкой.

Структура записи::

    {
      "<ИмяФормы>": {
        "bin_path": "Forms/<ИмяФормы>/Ext/Form.bin",
        "unpacked_root": "unpacked/Form/<ИмяФормы>/",
        "bin_mtime": 1718450000.0,
        "unpacked_mtime": 1718450042.0,
        "extraction_ok": true,
        "warnings": []
      }
    }
"""
from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from pathlib import Path

#: Версия схемы JSON-индекса (issue #226).
SCHEMA_VERSION = 2


@dataclass
class FormsIndexEntry:
    """Одна запись реестра форм."""

    bin_path: str
    unpacked_root: str
    bin_mtime: float
    unpacked_mtime: float
    extraction_ok: bool = True
    warnings: list[str] = field(default_factory=list)
    form_id: str = ""
    form_name: str = ""


def is_form_stale(idx_entry: FormsIndexEntry | dict) -> bool:
    """Форма устарела, если исходный ``Form.bin`` новее его распаковки.

    Принимает как :class:`FormsIndexEntry`, так и словарь (запись из JSON).

    Запись обязана существовать. ``None`` — например, результат
    :meth:`FormsIndex.get` по отсутствующему ключу — в контракт не входит:
    отсутствие записи не равнозначно устаревшей распаковке (issue #230).

    :raises ValueError: если запись реестра не передана.
    """
    if idx_entry is None:
        raise ValueError("forms index entry is required")
    if isinstance(idx_entry, FormsIndexEntry):
        return idx_entry.bin_mtime > idx_entry.unpacked_mtime
    return float(idx_entry["bin_mtime"]) > float(idx_entry["unpacked_mtime"])


def _is_form_row(row: object) -> bool:
    """У плоского индекса даже schema_version может быть именем формы."""
    return (
        isinstance(row, dict)
        and isinstance(row.get("bin_path"), str)
        and isinstance(row.get("unpacked_root"), str)
        and "bin_mtime" in row
        and "unpacked_mtime" in row
        and isinstance(row.get("form_id", ""), str)
        and isinstance(row.get("form_name", ""), str)
        and isinstance(row.get("extraction_ok", True), bool)
        and isinstance(row.get("warnings", []), list)
        and all(isinstance(item, str) for item in row.get("warnings", []))
    )


def _read_mtime(value: str | float) -> float:
    # Сохраняем поддержку числовых строк старого загрузчика.
    try:
        timestamp = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError("invalid FormsIndex entry timestamp") from None
    if isinstance(value, bool) or not math.isfinite(timestamp):
        raise ValueError("invalid FormsIndex entry timestamp")
    return timestamp


class FormsIndex:
    """In-memory реестр форм с сохранением/загрузкой в JSON."""

    def __init__(self, entries: dict[str, FormsIndexEntry] | None = None) -> None:
        self._entries: dict[str, FormsIndexEntry] = dict(entries or {})

    def upsert(self, form_name: str, entry: FormsIndexEntry) -> None:
        """Добавить или обновить запись по имени формы."""
        self._entries[form_name] = entry

    def get(self, form_name: str) -> FormsIndexEntry | None:
        return self._entries.get(form_name)

    def entries(self) -> dict[str, FormsIndexEntry]:
        return dict(self._entries)

    def stale_forms(self) -> tuple[str, ...]:
        """Имена форм, у которых распаковка устарела (``bin_mtime`` новее)."""
        return tuple(
            sorted(name for name, e in self._entries.items() if is_form_stale(e))
        )

    def to_dict(self) -> dict:
        """Сериализовать индекс с явной версией схемы (issue #226).

        Схема 2 отличается от плоской карты «имя → запись»: записи лежат в
        секции ``forms`` и ключом служит ``form_id``. Версия нужна, чтобы
        :meth:`load` мог отличить новый файл от legacy без догадок.
        """
        return {
            "schema_version": SCHEMA_VERSION,
            "forms": {
                key: asdict(entry)
                for key, entry in sorted(self._entries.items())
            },
        }
    def save(self, index_path: Path) -> Path:
        """Записать индекс как UTF-8 JSON (отсортированный, читаемый в diff)."""
        index_path.parent.mkdir(parents=True, exist_ok=True)
        index_path.write_text(
            json.dumps(self.to_dict(), indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        return index_path

    @classmethod
    def load(cls, index_path: Path) -> FormsIndex:
        """Загрузить индекс; отсутствующий файл — пустой индекс.

        Поддерживаются обе схемы. В схеме 2 поля читаются как есть, поэтому
        ``save`` → ``load`` не меняет содержимое записи. Плоский legacy-файл
        без явной версии мигрируется по ключам форм (issue #226). Имена
        ``forms`` и ``schema_version`` допустимы в плоском индексе, если
        значением является запись формы. Неизвестная версия или неверная
        структура записи вызывает ``ValueError``.
        """
        if not index_path.exists():
            return cls()
        raw = json.loads(index_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("FormsIndex must be a JSON object")  # noqa: TRY004 — неверный формат файла
        legacy = "schema_version" not in raw or _is_form_row(raw["schema_version"])
        if legacy:
            rows = raw
        else:
            version = raw["schema_version"]
            if type(version) is not int or version != SCHEMA_VERSION:
                raise ValueError("unsupported FormsIndex schema_version")
            if not isinstance(raw.get("forms"), dict):
                raise ValueError("FormsIndex requires a forms object")
            rows = raw["forms"]
        entries = {}
        for key, row in rows.items():
            if not _is_form_row(row):
                raise ValueError("invalid FormsIndex entry")
            form_id = row.get("form_id", "")
            form_name = row.get("form_name", "")
            if legacy:
                form_id = form_id or key
                form_name = form_name or Path(key).name
            entries[key] = FormsIndexEntry(
                bin_path=row["bin_path"],
                unpacked_root=row["unpacked_root"],
                bin_mtime=_read_mtime(row["bin_mtime"]),
                unpacked_mtime=_read_mtime(row["unpacked_mtime"]),
                extraction_ok=row.get("extraction_ok", True),
                warnings=row.get("warnings", []),
                form_id=form_id,
                form_name=form_name,
            )
        return cls(entries)