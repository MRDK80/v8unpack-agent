"""Rebuild the synthetic CF and EPF after editing captured 0-27 forms."""
from __future__ import annotations

import argparse
import json
import shutil
from importlib.metadata import version
from pathlib import Path

from v8unpack.v8unpack import build, extract

from examples.ordinary_form_edits.cf.check_button import verify as check_button
from examples.ordinary_form_edits.epf import run as menu
from v8unpack_agent.ordinary_form_cli import main as edit
from v8unpack_agent.ordinary_form_data import capture_ordinary_form

CF = Path(__file__).resolve().parents[1] / "examples" / "ordinary_form_edits" / "cf"
FORM = "Catalog/Справочник1/CatalogForm/ФормаЭлемента1"
MODULE = (
    "// Процедура ProbeClick(Кнопка)\n"
    "Процедура ProbeClickAll()\n"
    '    Текст = "Procedure ProbeClick(Button)";\n'
    "КонецПроцедуры\n"
)
HANDLER = 'Процедура ProbeClick(Кнопка)\n    Сообщить("Probe clicked");\nКонецПроцедуры\n'


def check_module(work: Path) -> Path:
    path = work / "edited" / "CatalogForm.obj.bsl"
    if path.read_text(encoding="utf-8-sig") != MODULE + "\n\n" + HANDLER:
        raise ValueError("Unexpected module or handler body")
    return path


def build_cf(work: Path) -> None:
    work.mkdir()
    source = work / "source"
    extract(str(CF / "button.cf"), str(source), processes=1, options={"auto_include": False})
    original = capture_ordinary_form(source, FORM)
    if original["module"]:
        raise ValueError("Expected the sample form with an empty module")
    # Seed only the test input. Keep the original extracted files intact.
    capture = work / "capture.json"
    capture.write_text(json.dumps({**original, "module": MODULE}, ensure_ascii=False), encoding="utf-8")
    body = work / "body.bsl"
    body.write_text((CF / "body.bsl").read_text(encoding="utf-8"), encoding="utf-8-sig")
    edited = work / "edited"
    code = edit([
        "add-ordinary-form-button", str(capture), str(edited),
        "--prototype", "Страница1/Закрыть", "--name", "ProbeButton", "--caption", "Probe button",
        "--handler", "ProbeClick", "--handler-body", str(body), "--vertical-offset", "-40",
    ])
    if code != 0:
        raise ValueError(f"Button edit failed with exit code {code}")
    check_module(work)
    tree = work / "build"
    shutil.copytree(source, tree)
    for suffix in ("json", "id.json", "elem.json", "obj.bsl"):
        name = f"CatalogForm.{suffix}"
        shutil.copyfile(edited / name, tree / FORM / name)
    changed = capture_ordinary_form(tree, FORM)
    button = changed["elements"]["data"]["Страница1/ProbeButton"]["raw"]
    if button[2][2][1][2][1] != '"ProbeClick"':
        raise ValueError("Unexpected handler binding")
    build(str(tree), str(work / "edited.cf"), processes=1, options={"auto_include": False})
    if original != capture_ordinary_form(source, FORM):
        raise ValueError("Original CF form changed")
    print("CF built. Compare the two Designer dumps with verify-cf.")


def build_epf(work: Path) -> None:
    menu.extract_source(work)
    original = capture_ordinary_form(work / "source", menu.FORM)
    code = edit([
        "remove-ordinary-form-menu-item", str(work / "capture.json"), str(work / "edited"),
        "--panel", menu.PANEL, "--name", menu.ITEM,
    ])
    if code != 0:
        raise ValueError(f"Menu edit failed with exit code {code}")
    menu.build_epf(work)
    menu.verify(work)
    if original != capture_ordinary_form(work / "source", menu.FORM):
        raise ValueError("Original EPF form changed")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="step", required=True)
    rebuild = commands.add_parser("build")
    rebuild.add_argument("work", type=Path, help="new directory for both scenarios")
    verify = commands.add_parser("verify-cf")
    verify.add_argument("work", type=Path)
    verify.add_argument("before", type=Path, help="Designer dump of button.cf")
    verify.add_argument("after", type=Path, help="Designer dump of edited.cf")
    args = parser.parse_args()
    print("v8unpack", version("v8unpack"))
    if args.step == "build":
        if not __debug__:
            parser.error("The EPF comparison requires enabled assertions")
        inputs = (CF / "button.cf", CF / "body.bsl", CF.parent / "epf" / "menu.epf")
        before = {path: path.read_bytes() for path in inputs}
        args.work.mkdir()
        build_cf(args.work / "cf")
        build_epf(args.work / "epf")
        if any(path.read_bytes() != content for path, content in before.items()):
            raise ValueError("Input file changed")
    else:
        check_button(args.before, args.after, check_module(args.work / "cf"))


if __name__ == "__main__":
    main()
