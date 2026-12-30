"""A headless CLI for agents. Load optional preview commands only on request."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __version__


def _pieces(argv):
    from .importers import load_pattern_pieces

    parser = argparse.ArgumentParser(prog="check-garment pieces", allow_abbrev=False)
    parser.add_argument("--input", "-i", required=True, type=Path)
    parser.add_argument("--json", action="store_true", help=argparse.SUPPRESS)
    path = parser.parse_args(argv).input
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    pieces = load_pattern_pieces(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Input changed during inspection")
    rows = [dict(name=p["name"], width_mm=round(p["width_cm"] * 10, 3),
                 height_mm=round(p["height_cm"] * 10, 3)) for p in pieces]
    print(json.dumps(dict(contract="check_garment.pieces.v1", unit="mm", input_sha256=digest,
                          pieces=rows), ensure_ascii=False, allow_nan=False))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args in (["--help"], ["-h"]):
        print("check-garment — inspect a net pattern. JSON in millimetres.\n"
              "  check-garment pieces  --input FILE\n"
              "  check-garment measure --input FILE --piece NAME [--out PNG]\n"
              "  check-garment measure --help")
        if Path(__file__).with_name("preview.py").is_file():
            print("Optional previews and presets: check-garment preview --help")
        return 0
    if args == ["--version"]:
        print(f"check-garment {__version__}")
        return 0
    try:
        if any(x.split("=", 1)[0] == "--guide-mm" for x in args):
            raise ValueError("Use check-garment measure --input FILE --piece NAME. Apply targets in the calling agent.")
        if args[0] == "pieces":
            return _pieces(args[1:])
        if args[0] == "measure":
            from .measurement import measure_cli
            return measure_cli(args[1:])
        # Preserve existing --name, --input preview, --bake and atlas callers.
        if not Path(__file__).with_name("preview.py").is_file():
            raise ValueError("Expected 'pieces' or 'measure'. See check-garment --help.")
        from .preview import run
        return run(args[1:] if args[0] == "preview" else args)
    except (ValueError, OSError) as exc:
        print(f"check-garment: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
