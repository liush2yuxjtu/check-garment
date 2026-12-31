"""A headless CLI for agents. Load optional preview commands only on request."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __version__


PIECES_HELP_EPILOG = """Output Schema (stdout JSON):
  {
    "contract": "check_garment.pieces.v1",
    "unit": "mm",
    "input_sha256": string,
    "pieces": [{ "name": string, "width_mm": number, "height_mm": number }]
  }

Exit codes:
  0  One JSON object written to stdout.
  2  Invalid input or unreadable pattern (error on stderr)."""


def _top_help(has_sloper: bool, has_sloper_3d: bool = False, has_impact: bool = False) -> str:
    lines = [
        "check-garment — atomic garment & piece estimation CLI for agents.",
        "",
        "Use these primitives as building blocks and combine them in your agent workflow.",
        "Every command prints one JSON object to stdout (exit 0) or an error to stderr (exit 2).",
        "",
        "Workflows:",
        "  Designer (rough estimate):   pick a similar sloper to estimate overall size & silhouette.",
        "  Patternmaker (piece check):  inspect one local structure or one imported pattern piece.",
        "",
        "Commands:",
    ]
    if has_impact:
        lines.append("  impact   Inspect 80 real factory ETCAD pieces, 12 parameter operators & garment consequences.")
    if has_sloper:
        lines.append("  sloper   List or evaluate similar garment slopers (rough size / outline / export).")
    if has_sloper_3d:
        lines.append("  sloper-3d   Compare fabric drape on FreeSewing slopers (PNG / GLB / JSON / HTML).")
    lines.extend([
        "  pieces   List pattern pieces and net bounding sizes from a pattern file.",
        "  measure  Measure one isolated piece or local structure with optional 5mm physics.",
        "",
        "Output Schema (stdout JSON):",
    ])
    if has_impact:
        lines.extend([
            '  impact -> { "contract": "check_garment.impact.v1", "operator": string, "state": "lo"|"ok"|"hi", "consequence": string, "fit_verified": false, ... }',
            '  impact --list -> { "contract": "check_garment.impact.list.v1", "count": 80, "operators": string[], "items": [...] }',
            "",
        ])
    if has_sloper:
        lines.extend([
            "  sloper  -> {",
            '    "contract": "check_garment.sloper.v1",',
            '    "unit": "mm",',
            '    "sloper": string,',
            '    "label": string,',
            '    "dimension": { "name": string, "value_mm": number, "min_mm": number, "max_mm": number },',
            '    "measurements_mm": { "<key>": number },',
            '    "pieces": [{ "name": string, "cut": integer, "width_mm": number, "height_mm": number }],',
            '    "outline_path": string | null,',
            '    "fit_verified": false,',
            '    "limitations": string[]',
            "  }",
            "",
        ])
    if has_sloper_3d:
        lines.extend([
            '  sloper-3d -> { "contract": "check_garment.sloper3d.v1", ... }',
            '  sloper-3d --list -> { "contract": "check_garment.sloper3d.list.v1", ... }',
            "",
        ])
    lines.extend([
        "  pieces  -> {",
        '    "contract": "check_garment.pieces.v1",',
        '    "unit": "mm",',
        '    "input_sha256": string,',
        '    "pieces": [{ "name": string, "width_mm": number, "height_mm": number }]',
        "  }",
        "",
        "  measure -> {",
        '    "contract": "check_garment.measure.v1",',
        '    "unit": "mm",',
        '    "input_sha256": string,',
        '    "piece": string,',
        '    "stretch": string,',
        '    "measurement": {',
        '      "flat_mm": number,',
        '      "observed_mm": number,',
        '      "physics": { "converged": boolean, "backend": string },',
        '      "limitations": string[]',
        "    },",
        '    "image_path": string | null',
        "  }",
        "",
        "Boundary:",
        "  Local & rough estimates only (fit_verified=false). Verify full-garment sewn fit in CLO 3D.",
        "",
        "Run `check-garment <command> -h` for input flags and full output schema.",
    ])
    return "\n".join(lines)


def _pieces(argv):
    from .importers import load_pattern_pieces

    parser = argparse.ArgumentParser(
        prog="check-garment pieces",
        allow_abbrev=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="List pattern pieces and net bounding sizes in mm from a pattern file.",
        epilog=PIECES_HELP_EPILOG,
    )
    parser.add_argument("--input", "-i", required=True, type=Path,
                        help="Pattern file (.dxf, ET .prj, CLO .zprj/.zpac, .svg, .json, .csv)")
    parser.add_argument("--json", action="store_true", help=argparse.SUPPRESS)
    path = parser.parse_args(argv).input
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    pieces = load_pattern_pieces(path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise ValueError("Input changed during inspection")
    rows = []
    for p in pieces:
        row = dict(name=p["name"], width_mm=round(p["width_cm"] * 10, 3),
                   height_mm=round(p["height_cm"] * 10, 3))
        if p.get("source_layer"):
            row["source_layer"] = p["source_layer"]
        if p.get("cut_width_cm") is not None and p.get("cut_height_cm") is not None:
            row["cut_width_mm"] = round(p["cut_width_cm"] * 10, 3)
            row["cut_height_mm"] = round(p["cut_height_cm"] * 10, 3)
        rows.append(row)
    print(json.dumps(dict(contract="check_garment.pieces.v1", unit="mm", input_sha256=digest,
                          pieces=rows), ensure_ascii=False, allow_nan=False))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    has_sloper = Path(__file__).with_name("sloper.py").is_file() and Path(__file__).with_name("wardrobe.py").is_file()
    has_sloper_3d = Path(__file__).with_name("sloper_3d.py").is_file()
    has_impact = Path(__file__).with_name("impact.py").is_file()
    if not args or args in (["--help"], ["-h"]):
        print(_top_help(has_sloper, has_sloper_3d, has_impact))
        if Path(__file__).with_name("atlas.py").is_file():
            print("  check-garment --atlas --json  (garments, pieces, samples, crafts and books)\n"
                  "  check-garment --kind sample --search NAME --json\n"
                  "  check-garment --item ID [--settings JSON] [--pattern-out FILE] [--measure JSON] --json")
        return 0
    if args == ["--version"]:
        print(f"check-garment {__version__}")
        return 0
    try:
        if any(x.split("=", 1)[0] == "--guide-mm" for x in args):
            raise ValueError("Use check-garment measure --input FILE --piece NAME. Apply targets in the calling agent.")
        if args[0] == "impact":
            if not has_impact:
                raise ValueError("Impact craft specs are available in the full distribution.")
            from .impact import impact_cli
            return impact_cli(args[1:])
        if args[0] == "sloper":
            if not has_sloper:
                raise ValueError("Sloper catalog is not bundled in this minimal agent package.")
            from .sloper import sloper_cli
            return sloper_cli(args[1:])
        if args[0] == "sloper-3d":
            if not has_sloper_3d:
                raise ValueError("3D slopers are available in the full distribution.")
            from .sloper_3d import sloper_3d_cli
            return sloper_3d_cli(args[1:])
        if args[0] == "pieces":
            return _pieces(args[1:])
        if args[0] == "measure":
            from .measurement import measure_cli
            return measure_cli(args[1:])
        # Preserve existing --name, --input preview, --bake and atlas callers.
        if not Path(__file__).with_name("preview.py").is_file():
            raise ValueError("Expected 'pieces' or 'measure'. See check-garment -h.")
        from .preview import run
        return run(args[1:] if args[0] == "preview" else args)
    except (ValueError, OSError) as exc:
        print(f"check-garment: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
