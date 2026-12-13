"""Load embedded ordinary form pictures and resolve local metadata references."""

from base64 import b64encode
from io import BytesIO
from pathlib import Path
from uuid import UUID

from PIL import Image, UnidentifiedImageError

from .generated_types import MetadataExport

_FORMATS = (b"\x89PNG\r\n\x1a\n", b"BM", b"GIF87a", b"GIF89a", b"\xff\xd8\xff")
_ICO = b"\x00\x00\x01\x00"
_REFERENCE_KEYS = {"commonPicture", "pictureId", "standardId"}


def _reference(value: dict, export: MetadataExport | None, path: str) -> list:
    keys = value.keys() & _REFERENCE_KEYS
    if len(keys) > 1:
        raise ValueError(f"{path}: expected a single picture reference")
    if not keys:
        return [0]
    key = next(iter(keys))
    target = value[key]
    if key == "standardId":
        if type(target) is not int or not -(2**31) <= target < 0:
            raise ValueError(f"{path}.{key}: expected a negative built-in picture ID")
        return [target]
    if key == "commonPicture":
        if not isinstance(target, str) or not target.isidentifier():
            raise ValueError(f"{path}.{key}: expected a common picture name")
        if export is None:
            raise ValueError(f"{path}.{key}: requires --metadata-root")
        metadata = export.owner_object(f"CommonPicture.{target}", path + "." + key)
        target = metadata.get("uuid")
    if isinstance(target, str):
        try:
            return [0, str(UUID(target))]
        except ValueError:
            pass
    raise ValueError(f"{path}.{key}: expected a picture UUID")


def read_picture(value, directory: Path, export: MetadataExport | None, path: str) -> list:
    if not isinstance(value, dict) or not value or value.keys() - (_REFERENCE_KEYS | {"file", "transparentPixel"}):
        raise ValueError(f"{path}: expected a picture file or reference")
    if not value.keys() & (_REFERENCE_KEYS | {"file"}):
        raise ValueError(f"{path}: expected a picture file or reference")
    ref = _reference(value, export, path)
    pixel = value.get("transparentPixel", [-1, -1])
    if not isinstance(pixel, list) or len(pixel) != 2 or any(type(pos) is not int or not -1 <= pos < 2**31 for pos in pixel):
        raise ValueError(f"{path}.transparentPixel: expected two coordinates of -1 or greater")
    transparent = int("transparentPixel" in value or "standardId" in value)
    if "file" not in value:
        return [4, 1, ref, '""', *pixel, transparent, 0, '""']
    if "standardId" in value:
        raise ValueError(f"{path}: a built-in picture reference cannot include an embedded file")
    name = value["file"]
    if not isinstance(name, str) or not name or name in {".", ".."} or any(c in name for c in "/\\:\0"):
        raise ValueError(f"{path}.file: expected a filename alongside the description")
    try:
        payload = (directory / name).read_bytes()
    except OSError as error:
        raise ValueError(f"{path}.file: cannot read picture {name!r}") from error
    if payload.startswith(_ICO):
        try:
            with Image.open(BytesIO(payload)) as source:
                converted = BytesIO()
                source.convert("RGBA").save(converted, format="PNG")
                payload = converted.getvalue()
        except (OSError, ValueError, UnidentifiedImageError) as error:
            raise ValueError(f"{path}.file: invalid ICO picture") from error
    if not payload.startswith(_FORMATS):
        raise ValueError(f"{path}.file: expected a BMP, GIF, ICO, JPEG or PNG picture")
    data = "#base64:" + b64encode(payload).decode("ascii")
    return [4, 3, ref, '""', *pixel, transparent, [[data]], 0, '""']
