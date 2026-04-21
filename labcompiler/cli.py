from __future__ import annotations

import argparse
import json
from pathlib import Path

from .compiler import compile_from_spec_file
from .preflight import PreflightError


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="labcompiler")

    subparsers = parser.add_subparsers(dest="command", required=True)

    compile_parser = subparsers.add_parser("compile", help="Compile a lab bundle from a JSON spec")
    compile_parser.add_argument("--spec", required=True, help="Path to a JSON spec file")
    compile_parser.add_argument(
        "--out",
        required=True,
        help="Output directory (bundle folder will be created/overwritten only if empty)",
    )
    compile_parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Overwrite the output directory if it exists (deletes existing contents)",
    )

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "compile":
        spec_path = Path(args.spec)
        out_dir = Path(args.out)

        try:
            result = compile_from_spec_file(spec_path=spec_path, out_dir=out_dir, overwrite=bool(args.overwrite))
        except PreflightError as e:
            print("Preflight failed. Export blocked.")
            print(json.dumps(e.report, indent=2, sort_keys=True))
            return 2

        print(str(result.bundle_path))
        return 0

    raise AssertionError(f"Unhandled command: {args.command}")
