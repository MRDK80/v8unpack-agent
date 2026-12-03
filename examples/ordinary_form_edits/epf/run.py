"""Remove one menu item, rebuild the EPF and check the extracted result."""

import argparse
import json
import shutil
from copy import deepcopy
from pathlib import Path
from typing import Any

from v8unpack.v8unpack import build, extract  # type: ignore[import-untyped]

from v8unpack_agent.ordinary_form_data import capture_ordinary_form

FORM = "Form/Форма"
PANEL = "Страница1/ОсновныеДействияФормы"
ITEM = "Действие3"
OPTIONS = {"auto_include": False}


def menu(elements: dict[str, Any]) -> list[Any]:
    return elements["data"][PANEL]["raw"][2][1][7][-1]


def extract_source(work: Path) -> None:
    work.mkdir(parents=True, exist_ok=False)
    source = work / "source"
    extract(str(Path(__file__).with_name("menu.epf")), str(source), processes=1, options=OPTIONS)
    capture = capture_ordinary_form(source, FORM)
    (work / "capture.json").write_text(json.dumps(capture, ensure_ascii=False), encoding="utf-8")


def build_epf(work: Path) -> None:
    tree = work / "build"
    shutil.copytree(work / "source", tree)
    for name in ("Form.json", "Form.id.json", "Form.obj.bsl", "Form.elem.json"):
        shutil.copyfile(work / "edited" / name, tree / FORM / name)
    build(str(tree), str(work / "menu-edited.epf"), processes=1, options=OPTIONS)


def verify(work: Path) -> None:
    before = json.loads((work / "capture.json").read_text(encoding="utf-8"))
    artifact = work / "menu-edited.epf"
    repeat = work / "repeat"
    extract(str(artifact), str(repeat), processes=1, options=OPTIONS)
    after = capture_ordinary_form(repeat, FORM)

    # In a flat 0-27 menu each record is preceded by its command UUID.
    expected = deepcopy(before)
    flat = menu(expected["elements"])
    offsets = [i for i in range(5, len(flat) - 1, 2) if flat[i + 1][1] == f'"{ITEM}"']
    offset, = offsets
    assert flat[offset + 1][4][2][1] == '"Действие4"'
    del flat[offset:offset + 2]
    flat[4] = str(int(flat[4]) - 1)
    assert expected == after, "Re-extracted capture differs outside the requested menu edit"
    print(f"Пункт Действие4 удалён. Элементов меню: {menu(before['elements'])[4]} → {flat[4]}.")
    print(f"Остальные элементы и модуль совпали. EPF: {artifact}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("extract", "build", "verify"))
    parser.add_argument("work", type=Path, help="new directory for the EPF and all intermediate files")
    args = parser.parse_args()
    {"extract": extract_source, "build": build_epf, "verify": verify}[args.step](args.work)
