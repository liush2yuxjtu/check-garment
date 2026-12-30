"""Atomic sloper estimation primitive for agents. JSON in millimetres."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

SLOPER_HELP_EPILOG = """Output Schema (stdout JSON):
  --list -> {
    "contract": "check_garment.sloper.list.v1",
    "unit": "mm",
    "count": integer,
    "slopers": [{
      "slug": string,
      "group": string,
      "label": string,
      "en_label": string,
      "dimension": { "name": string, "default_mm": number, "min_mm": number, "max_mm": number }
    }]
  }

  --name -> {
    "contract": "check_garment.sloper.v1",
    "unit": "mm",
    "sloper": string,
    "label": string,
    "dimension": { "name": string, "value_mm": number, "min_mm": number, "max_mm": number },
    "measurements_mm": { "<key>": number },
    "pieces": [{ "name": string, "cut": integer, "width_mm": number, "height_mm": number }],
    "outline_path": string | null,
    "fit_verified": false,
    "limitations": string[]
  }

Exit codes:
  0  One JSON object written to stdout.
  2  Invalid arguments or unsupported sloper (error on stderr)."""


def _piece_bbox_mm(points_cm):
    xs = [pt[0] for pt in points_cm]
    ys = [pt[1] for pt in points_cm]
    return round((max(xs) - min(xs)) * 10.0, 3), round((max(ys) - min(ys)) * 10.0, 3)


def _list_slopers(group: str | None = None, search: str | None = None) -> dict:
    from . import wardrobe

    needle = (search or "").strip().casefold()
    rows = []
    for slug, style in wardrobe.STYLES.items():
        if group and style["group"] != group:
            continue
        if needle:
            hay = " ".join([slug, style["group"], style["label"], style["en"], *style["aliases"]]).casefold()
            if needle not in hay:
                continue
        rows.append(
            dict(
                slug=slug,
                group=style["group"],
                label=style["label"],
                en_label=style["en"],
                dimension=dict(
                    name=style["measure"],
                    default_mm=round(style["default"] * 10.0, 3),
                    min_mm=round(style["sweep"][0] * 10.0, 3),
                    max_mm=round(style["sweep"][-1] * 10.0, 3),
                ),
            )
        )
    return dict(contract="check_garment.sloper.list.v1", unit="mm", count=len(rows), slopers=rows)


def _eval_sloper(name: str, value_mm: float | None = None, pattern_out: Path | None = None) -> dict:
    from . import wardrobe
    from .catalog import resolve_slug

    slug = resolve_slug(name)
    if slug not in wardrobe.STYLES:
        raise ValueError(f"'{name}' is not a garment sloper. Use 'check-garment sloper --list'.")
    style = wardrobe.STYLES[slug]
    if value_mm is None:
        val_cm = float(style["default"])
    else:
        if not math.isfinite(value_mm) or value_mm <= 0:
            raise ValueError("Expected a finite positive --value-mm")
        val_cm = value_mm / 10.0
    block = wardrobe.pattern(slug, val_cm)
    outline_path = None
    if pattern_out is not None:
        if pattern_out.suffix.lower() != ".json":
            raise ValueError("--pattern-out must end with .json")
        pattern_out.parent.mkdir(parents=True, exist_ok=True)
        pattern_out.write_text(json.dumps(block, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        outline_path = str(pattern_out.resolve())
    pieces = []
    for piece in block["pieces"]:
        width_mm, height_mm = _piece_bbox_mm(piece["points_cm"])
        pieces.append(dict(name=piece["name"], cut=piece["cut"], width_mm=width_mm, height_mm=height_mm))
    measurements_mm = {k: round(v * 10.0, 3) for k, v in block["measurements_cm"].items()}
    return dict(
        contract="check_garment.sloper.v1",
        unit="mm",
        sloper=slug,
        label=style["label"],
        dimension=dict(
            name=style["measure"],
            value_mm=round(val_cm * 10.0, 3),
            min_mm=round(style["sweep"][0] * 10.0, 3),
            max_mm=round(style["sweep"][-1] * 10.0, 3),
        ),
        measurements_mm=measurements_mm,
        pieces=pieces,
        outline_path=outline_path,
        fit_verified=False,
        limitations=["illustrative_sloper_only", "no_seam_allowance", "unsewn_unfitted"],
    )


def sloper_cli(argv) -> int:
    """List or evaluate illustrative garment slopers for rough designer estimation."""
    parser = argparse.ArgumentParser(
        prog="check-garment sloper",
        allow_abbrev=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Estimate rough garment dimensions from a similar sloper. Prints JSON in mm.",
        epilog=SLOPER_HELP_EPILOG,
    )
    parser.add_argument("--list", action="store_true", help="List available garment slopers")
    parser.add_argument("--group", help="Filter --list by garment group (e.g. pants, dresses, tops)")
    parser.add_argument("--search", help="Filter --list by Chinese or English keyword")
    parser.add_argument("--name", "-n", help="Sloper slug or alias (e.g. wide-leg-pants, 阔腿裤)")
    parser.add_argument("--value-mm", type=float, help="Finished dimension value in mm (defaults to sloper baseline)")
    parser.add_argument("--pattern-out", type=Path, help="Optional .json path to export net sloper pieces")
    parser.add_argument("--json", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.list or (args.name is None and (args.group or args.search)):
        payload = _list_slopers(group=args.group, search=args.search)
    elif args.name:
        payload = _eval_sloper(args.name, value_mm=args.value_mm, pattern_out=args.pattern_out)
    else:
        raise ValueError("Specify --list or --name SLUG. Run 'check-garment sloper -h' for schema.")
    print(json.dumps(payload, ensure_ascii=False, allow_nan=False))
    return 0
