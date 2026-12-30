#!/usr/bin/env python3
"""Standalone entrypoint inside the lite-3d-pattern-checker skill folder.

Works 100% standalone (zero external dependencies) using the bundled
`scripts/check_garment` package copy, supporting both:
  - `lite_pattern_checker.py --name {SLUG} --args {NUMBER}` (PNG + verdict)
  - `lite_pattern_checker.py --bake <out.html> [--base-lite-viewer <host.html>]`
  - Legacy `sweep` / `bake` subcommands for backward compatibility.
"""

from __future__ import annotations

import sys
from pathlib import Path

SKILL_SCRIPTS = Path(__file__).resolve().parent
if str(SKILL_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SKILL_SCRIPTS))

from check_garment.cli import main as cli_main


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    # Backward compatibility for `sweep` and `bake` subcommands
    if raw and raw[0] == "bake":
        import argparse
        from check_garment.baker import bake_standalone_html, inject_into_lite_viewer
        ap = argparse.ArgumentParser()
        ap.add_argument("--out", type=Path, required=True)
        ap.add_argument("--structure", default=None)
        ap.add_argument("--view", choices=["gallery", "single", "sweep", "atlas"])
        ap.add_argument("--base-lite-viewer", type=Path, default=None)
        ns = ap.parse_args(raw[1:])
        if ns.base_lite_viewer is not None:
            sz = inject_into_lite_viewer(ns.base_lite_viewer, ns.out)
            print(f"BAKED_INJECTED {ns.out} ({sz / (1024 * 1024):.2f} MB)")
        else:
            sz = bake_standalone_html(ns.out, structure=ns.structure or "t-shirt", view=ns.view or ("single" if ns.structure else "gallery"))
            print(f"BAKED_STANDALONE {ns.out} ({sz / 1024:.1f} KB)")
        return 0

    if raw and raw[0] == "sweep":
        import argparse, json
        from check_garment.catalog import resolve_slug, run_sweep
        ap = argparse.ArgumentParser()
        ap.add_argument("--structure", required=True)
        ap.add_argument("--values", default="")
        ap.add_argument("--stretch", default="non_stretch")
        ap.add_argument("--compare-stretches", action="store_true")
        ap.add_argument("--has-elastic", action="store_true")
        ap.add_argument("--target-cm", type=float)
        ap.add_argument("--target-width-ratio", type=float, default=None)
        ns = ap.parse_args(raw[1:])
        slug = resolve_slug(ns.structure)
        vals = [float(x) for x in ns.values.split(",") if x.strip()] if ns.values else STRUCTURES[slug]["sweep"]
        rep = run_sweep(slug, vals, stretch=ns.stretch, compare_stretches=ns.compare_stretches, has_elastic=ns.has_elastic, target_width_ratio=ns.target_width_ratio, target_cm=ns.target_cm)
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0

    return cli_main(raw)


if __name__ == "__main__":
    raise SystemExit(main())
