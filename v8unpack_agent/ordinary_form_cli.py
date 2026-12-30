"""Command-line entry point for writing ordinary form build inputs."""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from v8unpack_agent._cli_diagnostics import diagnostic_line
from v8unpack_agent._ordinary_form_parser import build_parser
from v8unpack_agent.ordinary_form_data import OrdinaryFormDataError
from v8unpack_agent.ordinary_form_edits import (
    add_ordinary_form_button,
    remove_ordinary_form_menu_item,
)
from v8unpack_agent.ordinary_form_restore import restore_ordinary_form
from v8unpack_agent.skd_edit import replace_skd_query


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "replace-skd-query":
        return _edit_skd(args)

    try:
        data = json.loads(args.data.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        print("Could not read an ordinary-form/1 JSON file.", file=sys.stderr)
        return 2

    try:
        if args.command == "add-ordinary-form-button":
            try:
                handler_body = args.handler_body.read_text(encoding="utf-8-sig")
            except (OSError, ValueError):
                print("Could not read --handler-body as UTF-8.", file=sys.stderr)
                return 2
            data = add_ordinary_form_button(
                data, prototype=args.prototype, name=args.name, caption=args.caption,
                handler=args.handler, handler_body=handler_body,
                vertical_offset=args.vertical_offset,
            )
        elif args.command == "remove-ordinary-form-menu-item":
            data = remove_ordinary_form_menu_item(data, panel=args.panel, name=args.name)
        restore_ordinary_form(
            data, args.destination, element=getattr(args, "element", None),
            right_edge=getattr(args, "right_edge", None),
        )
    except OrdinaryFormDataError as exc:
        print(diagnostic_line(exc), file=sys.stderr)
        return 2
    except (OSError, UnicodeError, ValueError):
        print("Could not write ordinary form files. Destination must be new.", file=sys.stderr)
        return 5
    return 0


def _edit_skd(args: argparse.Namespace) -> int:
    try:
        query = args.query_file.read_text(encoding="utf-8-sig")
        replace_skd_query(args.template, args.destination, dataset=args.dataset, query=query)
    except ValueError as exc:
        print(diagnostic_line(exc), file=sys.stderr)
        return 2
    except OSError:
        print("Could not read input or write a new SKD template file.", file=sys.stderr)
        return 5
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
