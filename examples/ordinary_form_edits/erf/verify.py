"""Verify the extracted report before and after the SKD query edit."""
import argparse
import struct
import xml.etree.ElementTree as ET
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("edited", type=Path)
    args = parser.parse_args()
    template = Path("Template/ОсновнаяСхемаКомпоновкиДанных/Template.bin")
    originals = {f.relative_to(args.original) for f in args.original.rglob("*") if f.is_file()}
    edited = {f.relative_to(args.edited) for f in args.edited.rglob("*") if f.is_file()}
    if originals != edited:
        raise ValueError("Different file lists after extraction")
    for path in originals - {template}:
        if (args.original / path).read_bytes() != (args.edited / path).read_bytes():
            raise ValueError(f"Unrelated file changed: {path}")

    schemas = []
    tails = []
    headers = []
    for tree, expected in ((args.original, "1"), (args.edited, "20")):
        data = (tree / template).read_bytes()
        header = struct.Struct("<IIQQ")
        version, layout, schema_size, settings_size = header.unpack_from(data)
        end = header.size + schema_size
        schema = data[header.size:end]
        node, = ET.fromstring(schema).findall(".//{*}dataSet")
        if node.findtext("{*}name") != "НаборДанных1":
            raise ValueError("Unexpected dataset")
        query = node.findtext("{*}query") or ""
        if query.split() != ["ВЫБРАТЬ", expected, "КАК", "Поле1"]:
            raise ValueError(f"Unexpected query: {query!r}")
        query_bytes = b"<query>" + query.encode("utf-8") + b"</query>"
        if schema.count(query_bytes) != 1:
            raise ValueError("Expected one query in the template")
        schemas.append(schema.replace(query_bytes, b"<query/>"))
        tails.append(data[end:])
        headers.append((version, layout, settings_size))
    if headers[0] != headers[1] or schemas[0] != schemas[1] or tails[0] != tails[1]:
        raise ValueError("Template bytes outside the query and its schema size changed")
    print("НаборДанных1: 1 -> 20. Остальная схема, настройки и файлы отчёта совпали.")


if __name__ == "__main__":
    main()
