"""CLI entrypoint for `check-garment`.

Primary agent & human interface:
    check-garment --name {SLUG} --args {NUMBER}
    check-garment --name flare-sleeve --args 2.2
    check-garment --name flare-sleeve --args 1.5,1.8,2.2,3.0
    check-garment --name trouser-crotch --args 5.0
    check-garment --list
    check-garment --bake ./playground.html [--base-lite-viewer ./lite.html]
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path
from typing import Sequence

from . import __version__
from .baker import bake_standalone_html, inject_into_lite_viewer
from .catalog import ALL_ALIASES, STRETCH_PROFILES, STRUCTURES, resolve_slug, run_sweep
from .renderer import render_single_png, render_sweep_png


def _default_out_path(slug: str, raw_args: str) -> Path:
    safe_args = raw_args.replace(",", "_").replace(" ", "")
    out_dir = Path(tempfile.gettempdir()) / "check-garment"
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / f"{slug}_{safe_args}.png"


def _parse_numbers(raw: str, slug: str) -> list[float]:
    if not raw.strip():
        return [float(STRUCTURES[slug]["default"])]
    out: list[float] = []
    for tok in raw.split(","):
        tok = tok.strip()
        if not tok:
            continue
        out.append(float(tok))
    if not out:
        return [float(STRUCTURES[slug]["default"])]
    return out


def _print_list(as_json: bool) -> int:
    rows = []
    for slug, m in STRUCTURES.items():
        rows.append(
            {
                "slug": slug,
                "label": m["label"],
                "en_label": m["en_label"],
                "group": m["group"],
                "param": m["en_param"],
                "unit": m["unit"],
                "range": [m["min"], m["max"]],
                "default": m["default"],
                "book_ref": m["book_ref"],
                "escalate_5mm": bool(m["escalate"]),
            }
        )
    if as_json:
        print(json.dumps({"version": __version__, "count": len(rows), "aliases": len(ALL_ALIASES), "structures": rows}, ensure_ascii=False, indent=2))
        return 0
    print(f"check-garment v{__version__} — {len(rows)} canonical 3D structures (+ {len(ALL_ALIASES)} textbook aliases)\n")
    print(f"{'SLUG':<22} {'RANGE':<14} {'DEFAULT':<9} {'BOOK / ROUTE':<26} {'NAME'}")
    print("-" * 92)
    for r in rows:
        rng = f"{r['range'][0]:g}..{r['range'][1]:g} {r['unit']}"
        df = f"{r['default']:g} {r['unit']}"
        print(f"{r['slug']:<22} {rng:<14} {df:<9} {r['book_ref']:<26} {r['label']} ({r['en_label']})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="check-garment",
        description="Zero-dependency local 3D garment pattern checker CLI returning 2D+3D verification PNGs & baked HTML.",
    )
    ap.add_argument("--name", "-n", help="Garment structure slug (e.g. flare-sleeve, dart-transfer, trouser-crotch, evening-qipao)")
    ap.add_argument("--args", "-a", default="", help="Numeric parameter or comma-separated sweep values (e.g. 2.2 or 1.5,1.8,2.2,3.0)")
    ap.add_argument("--stretch", "-s", default="non_stretch", choices=list(STRETCH_PROFILES), help="Fabric stretch tier")
    ap.add_argument("--out", "-o", type=Path, default=None, help="Output PNG path (defaults to /tmp/check-garment/<slug>_<args>.png)")
    ap.add_argument("--has-elastic", action="store_true", help="Force elastic shirring 5mm fail-closed guard")
    ap.add_argument("--json", action="store_true", help="Emit structured JSON output only")
    ap.add_argument("--list", action="store_true", help="List all supported garment slugs & Classic Pattern Book chapters")
    ap.add_argument("--bake", type=Path, default=None, help="Bake offline interactive HTML playground to this path")
    ap.add_argument("--view", default="single", choices=["single", "sweep"], help="Initial view when baking standalone HTML")
    ap.add_argument("--base-lite-viewer", type=Path, default=None, help="Existing Atelier Lite Viewer HTML to inject plugin into")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    # Support ergonomic `check-garment list` shortcut as well
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if raw_argv and raw_argv[0] == "list":
        raw_argv = ["--list"] + raw_argv[1:]

    ap = build_parser()
    ns = ap.parse_args(raw_argv)

    if ns.list:
        return _print_list(ns.json)

    if ns.bake is not None:
        if ns.base_lite_viewer is not None:
            size = inject_into_lite_viewer(ns.base_lite_viewer, ns.bake)
            payload = {"mode": "bake_injected", "html_path": str(ns.bake.resolve()), "bytes": size}
        else:
            slug = resolve_slug(ns.name) if ns.name else "flare-sleeve"
            size = bake_standalone_html(ns.bake, structure=slug, view=ns.view)
            payload = {"mode": "bake_standalone", "slug": slug, "html_path": str(ns.bake.resolve()), "bytes": size}
        if ns.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"HTML: {payload['html_path']} ({size / 1024:.1f} KB)")
        return 0

    if not ns.name:
        ap.print_help()
        return 2

    slug = resolve_slug(ns.name)
    vals = _parse_numbers(ns.args, slug)
    out_path = ns.out if ns.out is not None else _default_out_path(slug, ns.args or str(vals[0]))

    if len(vals) > 1:
        img_path, evals = render_sweep_png(slug, vals, out_path, stretch=ns.stretch, has_elastic=ns.has_elastic)
        sweep = run_sweep(slug, vals, stretch=ns.stretch, has_elastic=ns.has_elastic)
        payload = {
            "contract": "check_garment.v1",
            "mode": "sweep",
            "slug": slug,
            "args": vals,
            "stretch": ns.stretch,
            "image_path": str(img_path.resolve()),
            "status": sweep["status"],
            "best_candidate": sweep["best_candidate"],
            "candidates": evals,
        }
        if ns.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            best = sweep["best_candidate"]
            best_str = f"{best['value']}{best['unit']} ({best['verdict']})" if best else sweep["status"]
            print(f"IMAGE: {payload['image_path']}")
            print(f"SLUG:  {slug} | MODE: sweep ({len(vals)} candidates) | BEST: {best_str}")
            for c in evals:
                print(f"  - {c['value']}{c['unit']:<3} -> {c['verdict']:<20} | {c.get('summary', '')}")
        return 0

    val = vals[0]
    img_path, ev = render_single_png(slug, val, out_path, stretch=ns.stretch, has_elastic=ns.has_elastic)
    payload = {
        "contract": "check_garment.v1",
        "mode": "single",
        "image_path": str(img_path.resolve()),
        **ev,
    }
    if ns.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"IMAGE:   {payload['image_path']}")
        print(f"SLUG:    {ev['slug']} ({ev['label']} / {ev['en_label']})")
        print(f"ARGS:    {ev['value']} {ev['unit']} | STRETCH: {ev['stretch_label']}")
        print(f"VERDICT: {ev['verdict']} | {ev.get('summary', '')}")
        print(f"BOOK:    {ev['book_ref']}")
        if ev["requires_5mm_physics"]:
            print(f"GATE:    {ev['reason']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
