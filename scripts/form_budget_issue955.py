"""Measure three independent stages on disposable UTF-8 form exports (#955)."""
import gc
import json
import statistics
import tempfile
import time
import tracemalloc
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from v8unpack_agent.elem_parser import parse_elem_json
from v8unpack_agent.form_context import build_form_context
from v8unpack_agent.scan_forms import scan_forms, scan_warning_code


def _fixture(root, count):
    tree = [
        {"name": f"Поле{i}", "type": "InputField", "ПутьКДанным": f"Данные.Поле{i}"}
        for i in range(32)
    ]
    elem = json.dumps({"tree": tree}, ensure_ascii=False).encode("utf-8")
    bsl = b"Procedure Open()\n" + b"// synthetic\n" * 640 + b"EndProcedure\n"
    for i in range(count):
        folder = root / "CommonForm" / f"Item{i:04d}"
        folder.mkdir(parents=True)
        (folder / "CommonForm.elem.json").write_bytes(elem)
        (folder / "CommonForm.obj.bsl").write_bytes(bsl)
        (folder / "CommonForm.json").write_bytes(b"{}")


def _measure(action):
    # This fixture uses only forward reads with Path.open, UTF-8 without BOM and LF.
    original = Path.open
    total = 0

    @contextmanager
    def counted(path, *args, **kwargs):
        nonlocal total
        with original(path, *args, **kwargs) as stream:
            yield stream
            total += stream.tell()

    gc.collect()
    with patch.object(Path, "open", counted):
        tracemalloc.start()
        try:
            start = time.perf_counter()
            result = action()
            elapsed = time.perf_counter() - start
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
    return result, (round(1000 * elapsed, 2), peak, total)


def _run(root, count, limit):
    options = {} if limit is None else {"max_forms": limit}
    index, scan = _measure(lambda: scan_forms(root, **options))
    expected = count if limit is None else min(limit, count)
    codes = [scan_warning_code(w) for w in index.scan_warnings]
    assert index.total == len(index.forms) == expected
    assert codes == (["FORM_BUDGET_EXCEEDED"] if count > expected else [])

    def parse():
        for entry in index.forms:
            result = parse_elem_json(entry.form_path, write_index=False)
            assert result.elem_index_ok and len(result.elements) == 32

    def context():
        for entry in index.forms:
            result = build_form_context(entry, root)
            assert result.bsl_text and len(result.summary.relations) == 32

    return {"scan": scan, "parse": _measure(parse)[1], "context": _measure(context)[1]}


def main():
    for count, limit in [(10, None), (1000, None), (1000, 100)]:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            _fixture(root, count)
            runs = [_run(root, count, limit) for _ in range(3)]
            for stage in runs[0]:
                ms, peak, size = map(statistics.median, zip(*(r[stage] for r in runs)))
                print(json.dumps({"forms": count, "max_forms": limit, "stage": stage,
                                  "ms": ms, "peak_bytes": peak, "read_bytes": size}))


if __name__ == "__main__":
    main()
