"""CLI entrypoint for `check-garment` (Dual-Mode: CPU Quick + GPU/WASM <=5mm Physics).

Primary agent & human interface:
    # Fast CPU quick geometric check (~60ms, zero GPU)
    check-garment --name flare-sleeve --args 2.2
    check-garment --name flare-sleeve --args 1.5,1.8,2.2,3.0 --mode quick

    # High-precision GPU / WASM <= 5.0 mm XPBD cloth & elastic physics
    check-garment --name elastic-cuff --args 2.0 --mode gpu-5mm
    check-garment --name flare-sleeve --args 2.2 --mode gpu-5mm --backend metal
    check-garment --name trouser-crotch --args 5.0 --mode gpu-5mm --backend wasm

    # List slugs / inspect available hardware backends / bake offline HTML
    check-garment --list
    check-garment --bake ./playground.html [--precision gpu-5mm] [--base-lite-viewer ./lite.html]
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from pathlib import Path
from typing import Sequence

from . import __version__, wardrobe
from .baker import bake_standalone_html, inject_into_lite_viewer
from .catalog import ALL_ALIASES, STRETCH_PROFILES, STRUCTURES, resolve_slug, run_sweep
from .geometry import build_local_mesh
from .guidance import armhole_guidance, opening_guidance
from .importers import load_pattern_pieces, select_piece
from .physics_5mm import benchmark_batch_metal, detect_available_backends, simulate_mesh_5mm
from .renderer import render_custom_piece_png, render_custom_sweep_png, render_single_png, render_sweep_png


def _normalize_mode(raw: str) -> str:
    m = raw.strip().lower()
    if m in ("quick", "cpu", "fast", "cpu-quick"):
        return "quick"
    if m in ("gpu-5mm", "gpu", "5mm", "wasm", "wasm-5mm", "metal", "high"):
        return "gpu-5mm"
    raise ValueError(f"Unknown mode: {raw!r}. Use 'quick' (CPU fast) or 'gpu-5mm' (GPU/WASM <=5mm physics).")


def _default_out_path(slug: str, raw_args: str, mode: str) -> Path:
    safe_args = raw_args.replace(",", "_").replace(" ", "")
    tag = "5mm" if mode == "gpu-5mm" else "quick"
    out_dir = Path(tempfile.gettempdir()) / "check-garment"
    out_dir.mkdir(parents=True, exist_ok=True)
    return out_dir / f"{slug}_{safe_args}_{tag}.png"


def _parse_numbers(raw: str, slug: str) -> list[float]:
    if not raw.strip():
        return [float(STRUCTURES[slug]["default"])]
    out: list[float] = []
    for tok in raw.split(","):
        tok = tok.strip()
        if tok:
            out.append(float(tok))
    return out or [float(STRUCTURES[slug]["default"])]


def _print_list(as_json: bool, group=None, garments_only=False) -> int:
    backends = detect_available_backends()
    rows = []
    for slug, m in STRUCTURES.items():
        if group and m["group"] != group and m["group_label"] != group:
            continue
        if garments_only and slug not in wardrobe.STYLES:
            continue
        rows.append(
            {
                "slug": slug,
                "label": m["label"],
                "en_label": m["en_label"],
                "group": m["group"],
                "param": m["en_param"],
                "param_label": m["param_label"],
                "group_label": m["group_label"],
                "scope": m.get("scope", "local"),
                "sweep": m["sweep"],
                **({"measurement": m["measure"], "focus": m["focus"]} if slug in wardrobe.STYLES else {}),
                "unit": m["unit"],
                "range": [m["min"], m["max"]],
                "default": m["default"],
                "book_ref": m["book_ref"],
                "escalate_in_quick": bool(m["escalate"]),
            }
        )
    if group and not rows:
        raise ValueError(f"Unknown group: {group}")
    if as_json:
        print(
            json.dumps(
                {
                    "version": __version__,
                    "modes": ["quick", "gpu-5mm"],
                    "available_5mm_backends": backends,
                    "count": len(rows),
                    "aliases": len(ALL_ALIASES),
                    "garment_count": sum(row["scope"] == "garment" for row in rows),
                    "groups": list(dict.fromkeys(row["group"] for row in rows)),
                    "structures": rows,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    print(f"check-garment v{__version__} — {len(rows)} canonical 3D structures (+ {len(ALL_ALIASES)} aliases)")
    print(f"Modes: --mode quick (silhouette or local geometry) | --mode gpu-5mm (<=5.0mm XPBD; backends: {', '.join(backends)})\n")
    print(f"{'SLUG':<22} {'RANGE':<14} {'DEFAULT':<9} {'PARAMETER':<26} {'NAME'}")
    print("-" * 92)
    for r in rows:
        rng = f"{r['range'][0]:g}..{r['range'][1]:g} {r['unit']}"
        df = f"{r['default']:g} {r['unit']}"
        print(f"{r['slug']:<22} {rng:<14} {df:<9} {r['param']:<26} {r['label']} ({r['en_label']})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog="check-garment",
        description="Browse patterns, FreeSewing designs, parts and crafts with --atlas. Compare 68 blocks and 19 local details. 5mm physics applies to a local region only.",
    )
    from . import atlas
    atlas.add_arguments(ap)
    ap.add_argument("--name", "-n", help="Garment or local detail, e.g. trench-coat, 阔腿裤, flare-sleeve")
    ap.add_argument("--input", "-i", type=Path, default=None, help="Custom pattern file (.dxf, ET .prj, CLO .zprj/.zpac, .svg, .json, .csv)")
    ap.add_argument("--piece", "-p", default=None, help="Piece name or index inside --input file (omit for first piece; use --list-pieces to inspect)")
    ap.add_argument("--op", default="auto", choices=["auto", "tube", "drape", "pleat", "elastic"], help="3D transform to apply on --input custom piece")
    ap.add_argument("--list-pieces", action="store_true", help="List all pattern pieces extracted from --input file")
    ap.add_argument("--guide-mm", type=float, help="Local net-pattern guidance for a finished opening or armhole depth in mm")
    ap.add_argument("--band-piece", help="Separate cuff band in the same file, with free edge at bottom")
    ap.add_argument("--arm-mm", type=float, help="Local arm girth in mm at a contact opening, excluding ease")
    ap.add_argument("--armhole-points-mm", type=float, nargs=4, metavar=("HX", "HY", "AX", "AY"),
                    help="HPS and underarm coordinates from lower left of a half front, y up")
    ap.add_argument("--args", "-a", default="", help="One value, up to four comma-separated values, or sweep for the preset series")
    ap.add_argument("--mode", "-m", default="quick", help="Precision mode: 'quick' (silhouette or local geometry) or 'gpu-5mm' (local XPBD patch up to 5mm)")
    ap.add_argument("--backend", "-b", default="auto", choices=["auto", "metal", "native", "wasm", "cpu"], help="5mm solver backend when --mode gpu-5mm")
    ap.add_argument("--stretch", "-s", default="non_stretch", choices=list(STRETCH_PROFILES), help="Fabric stretch tier")
    ap.add_argument("--out", "-o", type=Path, default=None, help="Output PNG path")
    ap.add_argument("--has-elastic", action="store_true", help="Enable elastic shirring band tension (escalates in quick, simulates in gpu-5mm)")
    ap.add_argument("--json", action="store_true", help="Emit structured JSON output only")
    ap.add_argument("--list", action="store_true", help="List all supported garment slugs & available 5mm backends")
    ap.add_argument("--garments", action="store_true", help="List whole garment blocks only")
    ap.add_argument("--group", help="List one group, e.g. pants, dresses, tops, outerwear, local")
    ap.add_argument("--target-cm", type=float, help="Compare against a finished garment measurement. Positive delta = add.")
    ap.add_argument("--pattern-out", type=Path, help="Export block or FreeSewing contours (.json, cm), original FreeSewing .svg or textbook .svg/.dxf")
    ap.add_argument("--bench", action="store_true", help="Run real local speed benchmark across CPU Quick, Native C11, Rust WASM, and Apple Metal GPU")
    ap.add_argument("--bake", type=Path, default=None, help="Bake offline interactive HTML playground (with embedded WASM + WebGPU)")
    ap.add_argument("--view", default=None, choices=["single", "sweep", "gallery", "atlas"], help="Initial view when baking standalone HTML")
    ap.add_argument("--precision", default="quick", choices=["quick", "gpu-5mm"], help="Initial precision mode when baking standalone HTML")
    ap.add_argument("--base-lite-viewer", type=Path, default=None, help="Existing Atelier Lite Viewer HTML to inject plugin into")
    ap.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    try:
        return _run(argv)
    except (ValueError, FileNotFoundError) as exc:
        print(f"check-garment: {exc}", file=sys.stderr)
        return 2


def _run(argv: Sequence[str] | None = None) -> int:
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    if raw_argv and raw_argv[0] == "list":
        raw_argv = ["--list"] + raw_argv[1:]

    ap = build_parser()
    ns = ap.parse_args(raw_argv)
    if ns.atlas or any(x is not None for x in (ns.kind, ns.axis, ns.item, ns.search, ns.fs, ns.measure, ns.settings)):
        from . import atlas
        return atlas.run(ns)
    if ns.guide_mm is None and any(x is not None for x in (ns.band_piece, ns.arm_mm, ns.armhole_points_mm)):
        raise ValueError("The local measurement options require --guide-mm")
    if ns.guide_mm is not None:
        if (not ns.input or not ns.piece or ns.name or ns.args or ns.bake or ns.bench or
                ns.list_pieces or ns.list or ns.group or ns.garments or ns.has_elastic or ns.op != "auto"):
            raise ValueError("Use --guide-mm with --input and --piece only, without preview transforms")
        if ns.armhole_points_mm and (ns.band_piece is not None or ns.arm_mm is not None):
            raise ValueError("Sleeve and front armhole are separate measurements")

    if ns.list or ns.group or ns.garments:
        return _print_list(ns.json, ns.group, ns.garments)
    if ns.input is not None and ns.name:
        raise ValueError("Choose a garment name or an imported piece, not both")
    if ns.pattern_out is not None or ns.target_cm is not None:
        if not ns.name or resolve_slug(ns.name) not in wardrobe.STYLES or ns.bake or ns.bench:
            raise ValueError("--pattern-out and --target-cm require a named garment check")

    if ns.bench:
        import time
        mesh_5mm = build_local_mesh("elastic-cuff", 2.0, "non_stretch", precision="gpu-5mm")
        avail = detect_available_backends()
        res_map: dict[str, Any] = {"version": __version__, "vertices_5mm": len(mesh_5mm["vertices"]), "available_backends": avail}
        # Quick PNG render (warm)
        tmp_png = Path(tempfile.gettempdir()) / "check-garment" / "_bench.png"
        render_single_png("flare-sleeve", 2.2, tmp_png, precision_mode="quick")
        t0 = time.perf_counter()
        for _ in range(5):
            render_single_png("flare-sleeve", 2.2, tmp_png, precision_mode="quick")
        res_map["quick_full_png_ms"] = round((time.perf_counter() - t0) * 1000 / 5, 2)
        if "metal" in avail:
            simulate_mesh_5mm(mesh_5mm, 2.0, backend="metal")
            t0 = time.perf_counter()
            for _ in range(10):
                _, pm = simulate_mesh_5mm(mesh_5mm, 2.0, backend="metal")
            res_map["metal_single_wall_ms"] = round((time.perf_counter() - t0) * 1000 / 10, 2)
            res_map["metal_single_gpu_ms"] = pm["solve_ms"]
            res_map["metal_batch_64"] = benchmark_batch_metal(mesh_5mm, batch_n=64)
            t0 = time.perf_counter()
            for _ in range(5):
                render_single_png("elastic-cuff", 2.0, tmp_png, precision_mode="gpu-5mm", backend="metal")
            res_map["gpu5mm_full_png_ms"] = round((time.perf_counter() - t0) * 1000 / 5, 2)
        if "native" in avail:
            t0 = time.perf_counter()
            for _ in range(10):
                _, pm = simulate_mesh_5mm(mesh_5mm, 2.0, backend="native")
            res_map["native_c11_5mm_ms"] = round((time.perf_counter() - t0) * 1000 / 10, 2)
        if ns.json:
            print(json.dumps(res_map, ensure_ascii=False, indent=2))
        else:
            print(f"check-garment v{__version__} Real Hardware Benchmark ({len(mesh_5mm['vertices'])} verts <=5mm)")
            print(f"  CPU Quick full 2D+3D PNG:       {res_map['quick_full_png_ms']:.2f} ms")
            if "gpu5mm_full_png_ms" in res_map:
                print(f"  Metal GPU 5mm full 2D+3D PNG:   {res_map['gpu5mm_full_png_ms']:.2f} ms (GPU kernel {res_map['metal_single_gpu_ms']:.2f} ms)")
            if "native_c11_5mm_ms" in res_map:
                print(f"  Native C11 SIMD 5mm solve:      {res_map['native_c11_5mm_ms']:.2f} ms")
            if res_map.get("metal_batch_64"):
                b = res_map["metal_batch_64"]
                print(f"  Metal GPU 64-garment batch:     {b['total_gpu_ms']:.2f} ms total -> {b['ms_per_garment']:.3f} ms/garment ({b['garments_per_sec']:.0f} garments/s)")
        return 0

    if ns.bake is not None:
        if ns.base_lite_viewer is not None:
            size = inject_into_lite_viewer(ns.base_lite_viewer, ns.bake)
            payload = {"mode": "bake_injected", "html_path": str(ns.bake.resolve()), "bytes": size, "embeds": ["webgpu-wgsl", "rust-wasm-5mm", "cpu-quick"]}
        else:
            slug = resolve_slug(ns.name) if ns.name else "t-shirt"
            view = ns.view or ("single" if ns.name else "gallery")
            size = bake_standalone_html(ns.bake, structure=slug, view=view, precision=ns.precision)
            payload = {"mode": "bake_standalone", "view": view, "slug": slug, "precision": ns.precision, "html_path": str(ns.bake.resolve()), "bytes": size, "embeds": ["webgpu-wgsl", "rust-wasm-5mm", "cpu-quick"]}
        if ns.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"HTML: {payload['html_path']} ({size / 1024:.1f} KB) [WebGPU WGSL + Rust WASM 5mm + CPU Quick]")
        return 0

    if ns.input is not None:
        pieces = load_pattern_pieces(ns.input)
        if ns.list_pieces:
            summary_rows = [{k: v for k, v in pc.items() if k != "points_cm"} for pc in pieces]
            if ns.json:
                print(json.dumps({"input": str(ns.input.resolve()), "count": len(pieces), "pieces": summary_rows}, ensure_ascii=False, indent=2))
            else:
                print(f"{ns.input.name} — {len(pieces)} extracted pattern pieces\n")
                print(f"{'#':<4} {'NAME':<24} {'ROLE':<10} {'OP':<8} {'SIZE (cm)':<16} {'PTS'}")
                print("-" * 72)
                for idx, pc in enumerate(pieces):
                    print(f"{idx:<4} {pc['name']:<24} {pc['role']:<10} {pc['default_op']:<8} {pc['width_cm']:.1f} x {pc['height_cm']:.1f}    {pc['point_count']}")
            return 0

        piece = select_piece(pieces, ns.piece)
        if ns.guide_mm is not None:
            options = dict(stretch=ns.stretch, backend=ns.backend)
            if ns.armhole_points_mm:
                guide = armhole_guidance(piece, ns.guide_mm, ns.armhole_points_mm, **options)
            else:
                band = select_piece(pieces, ns.band_piece) if ns.band_piece is not None else None
                guide = opening_guidance(piece, ns.guide_mm, band=band, arm_mm=ns.arm_mm, **options)
            payload = dict(contract="check_garment.guidance.v1", input=str(ns.input.resolve()),
                           piece=piece["name"], stretch=ns.stretch, guidance=guide)
            if ns.out:
                from .importers import _normalize_piece
                patch = _normalize_piece(guide.get("piece", piece["name"]), guide["probe_polygon_cm"],
                                         piece["source_format"], str(ns.input))
                img, _ = render_custom_piece_png(patch, 1., ns.out, op="drape" if ns.armhole_points_mm else "tube",
                                                 precision_mode="gpu-5mm", **options)
                payload["image_path"] = str(img.resolve())
            if ns.json:
                print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
            else:
                print(f"{guide['action']} {guide['delta_mm']:+.2f} mm ({guide['reason']})")
                print(f"Local estimate {guide['observed_mm']:.2f} mm, target {guide['target_mm']:.2f} mm")
                if ns.out:
                    print(payload["image_path"])
            return 0
        mode = _normalize_mode(ns.mode)
        raw_vals = [float(t.strip()) for t in ns.args.split(",") if t.strip()] if ns.args.strip() else [1.6 if (ns.op in ("auto", "tube", "drape") and piece["default_op"] != "pleat") else 2.0]
        safe_nm = "".join(c if c.isalnum() or c in "-_" else "_" for c in piece["name"])[:24] or "piece"
        out_path = ns.out if ns.out is not None else _default_out_path(f"custom_{safe_nm}", ns.args or str(raw_vals[0]), mode)
        if len(raw_vals) > 1:
            img_path, evals = render_custom_sweep_png(piece, raw_vals, out_path, op=ns.op, stretch=ns.stretch, has_elastic=ns.has_elastic, precision_mode=mode, backend=ns.backend)
            payload = {"contract": "check_garment.v2", "mode": "custom_sweep", "precision_mode": mode, "input": str(ns.input.resolve()), "piece": piece["name"], "image_path": str(img_path.resolve()), "candidates": evals}
            if ns.json:
                print(json.dumps(payload, ensure_ascii=False, indent=2))
            else:
                print(f"IMAGE: {payload['image_path']}")
                print(f"PIECE: {piece['name']} ({piece['source_format'].upper()} {piece['width_cm']:.1f}x{piece['height_cm']:.1f}cm) | PRECISION: {mode}")
                for c in evals:
                    print(f"  - {c['value']}{c['unit']:<3} -> {c['verdict']:<20} | {c.get('summary', '')}")
            return 0

        img_path, ev = render_custom_piece_png(piece, raw_vals[0], out_path, op=ns.op, stretch=ns.stretch, has_elastic=ns.has_elastic, precision_mode=mode, backend=ns.backend)
        payload = {"contract": "check_garment.v2", "mode": "custom_single", "input": str(ns.input.resolve()), "image_path": str(img_path.resolve()), **ev}
        if ns.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            pm = ev["physics"]
            print(f"IMAGE:   {payload['image_path']}")
            print(f"INPUT:   {ns.input.name} -> piece '{piece['name']}' ({piece['width_cm']:.1f}x{piece['height_cm']:.1f}cm, {piece['point_count']} pts, {piece['source_format'].upper()})")
            print(f"OP/ARGS: {ev['op']} {ev['value']} {ev['unit']} | STRETCH: {ev['stretch_label']}")
            print(f"ENGINE:  {pm['engine_label']} | PD: {pm['particle_distance_mm']}mm | VERTS: {pm['vertex_count']} | SUBSTEPS: {pm['substeps']}")
            print(f"VERDICT: {ev['verdict']} | {ev.get('summary', '')}")
        return 0

    if not ns.name:
        ap.print_help()
        return 2

    slug = resolve_slug(ns.name)
    mode = _normalize_mode(ns.mode)
    vals = list(STRUCTURES[slug]["sweep"]) if ns.args == "sweep" else _parse_numbers(ns.args, slug)
    if len(vals) > 4 or not all(math.isfinite(v) for v in vals):
        raise ValueError("Supply one to four finite values or --args sweep")
    if ns.pattern_out is not None:
        if len(vals) != 1 or ns.pattern_out.suffix.lower() != ".json":
            raise ValueError("--pattern-out needs one measurement and a .json output")
        if ns.out and ns.pattern_out.resolve() == ns.out.resolve():
            raise ValueError("Choose separate PNG and net block output paths")
    out_path = ns.out if ns.out is not None else _default_out_path(slug, ns.args or str(vals[0]), mode)

    if len(vals) > 1:
        img_path, evals = render_sweep_png(
            slug, vals, out_path, stretch=ns.stretch, has_elastic=ns.has_elastic, precision_mode=mode, backend=ns.backend, target_cm=ns.target_cm
        )
        sweep = run_sweep(slug, vals, stretch=ns.stretch, has_elastic=ns.has_elastic, target_cm=ns.target_cm)
        best = sweep["best_candidate"]
        if slug in wardrobe.STYLES:
            best = next((c for c in evals if best and c["value"] == best["value"]), None)
        elif mode == "gpu-5mm" and best is None:
            best = evals[0]
        status = "OK" if mode == "gpu-5mm" else sweep["status"]
        payload = {
            "contract": "check_garment.v2",
            "mode": "sweep",
            "precision_mode": mode,
            "slug": slug,
            "args": vals,
            "stretch": ns.stretch,
            "image_path": str(img_path.resolve()),
            "status": status,
            "best_candidate": best,
            **({"scope": "garment", "fit_verified": False, "target_cm": ns.target_cm} if slug in wardrobe.STYLES else {}),
            "candidates": evals,
        }
        if ns.json:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        else:
            print(f"IMAGE: {payload['image_path']}")
            print(f"SLUG:  {slug} | PRECISION: {mode} | CANDIDATES: {len(vals)}")
            if ns.target_cm is not None:
                if best:
                    print(f"CLOSEST: {best['value']:g} cm | TO TARGET: {best['target_delta_cm']:+g} cm")
                else:
                    print(f"Target {ns.target_cm:g} cm outside this garment's range")
            for c in evals:
                print(f"  - {c['value']}{c['unit']:<3} -> {c['verdict']:<20} | {c.get('summary', '')}")
        return 0

    val = vals[0]
    img_path, ev = render_single_png(
        slug, val, out_path, stretch=ns.stretch, has_elastic=ns.has_elastic, precision_mode=mode, backend=ns.backend, target_cm=ns.target_cm
    )
    payload = {
        "contract": "check_garment.v2",
        "mode": "single",
        "image_path": str(img_path.resolve()),
        **ev,
    }
    if ns.pattern_out is not None:
        ns.pattern_out.parent.mkdir(parents=True, exist_ok=True)
        ns.pattern_out.write_text(json.dumps(wardrobe.pattern(slug, val), indent=2) + "\n", encoding="utf-8")
        payload["pattern_path"] = str(ns.pattern_out.resolve())
    if ns.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        pm = ev["physics"]
        print(f"IMAGE:   {payload['image_path']}")
        print(f"SLUG:    {ev['slug']} ({ev['label']} / {ev['en_label']})")
        print(f"ARGS:    {ev['value']} {ev['unit']} | STRETCH: {ev['stretch_label']}")
        if pm.get("scope") == "garment_geometry":
            print(f"ENGINE:  {pm['engine_label']} | VERTS: {pm['vertex_count']}")
        else:
            print(f"ENGINE:  {pm['engine_label']} | PD: {pm['particle_distance_mm']}mm | VERTS: {pm['vertex_count']} | SUBSTEPS: {pm['substeps']}")
        print(f"VERDICT: {ev['verdict']} | {ev.get('summary', '')}")
        if slug in wardrobe.STYLES:
            print(f"CHECK:   {ev['measurement']} (finished cm) | Illustrative block, fit not verified")
            if ns.pattern_out:
                print(f"PATTERN: {payload['pattern_path']}")
        else:
            print(f"BOOK:    {ev['book_ref']}")
        if ev["requires_5mm_physics"]:
            print("TIP:     Re-run with `--mode gpu-5mm` for real <=5mm XPBD elastic cloth simulation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
