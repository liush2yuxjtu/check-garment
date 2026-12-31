"""Measure one net panel. Coordinates in cm, returned lengths in mm."""
from __future__ import annotations

import hashlib
import math
import struct

from .geometry import build_custom_piece_mesh, _scanline_x_bounds
from .importers import _normalize_piece
from .physics_5mm import simulate_mesh_5mm


def _positive(name, x):
    if not math.isfinite(x) or x <= 0:
        raise ValueError(f"{name} must be positive and finite")
    return x


def _window(piece, limit, upper=False):
    """Clip the supplied polygon to one side of a single horizontal cut."""
    pts = piece["points_cm"]
    y = max(b for _, b in pts) - limit if upper else limit
    clipped = []
    hits = 0
    for (x0, y0), (x1, y1) in zip(pts[-1:] + pts[:-1], pts):
        inside = y1 >= y if upper else y1 <= y
        if inside != (y0 >= y if upper else y0 <= y):
            hits += 1
            clipped.append((x0 + (x1 - x0) * (y - y0) / (y1 - y0), y))
        if inside:
            clipped.append((x1, y1))
    patch = _normalize_piece(piece["name"], clipped, piece["source_format"], piece.get("source_file", ""))
    if hits > 2 or not patch or min(patch["width_cm"], patch["height_cm"]) < 2:
        raise ValueError("Need a connected local region at least 20 mm wide and deep")
    return patch


def _edge(piece):
    """Length of a single continuous, horizontal edge at local y=0."""
    pts = piece["points_cm"]
    spans = sorted((min(x, a), max(x, a)) for (x, y), (a, b)
                   in zip(pts, pts[1:] + pts[:1]) if y == b == 0 and x != a)
    if not spans or any(p[1] != q[0] for p, q in zip(spans, spans[1:])):
        raise ValueError("Orient the single straight opening along the bottom edge first")
    return 10 * (spans[-1][1] - spans[0][0])


def _solve(patch, op, stretch, backend):
    raw, _ = build_custom_piece_mesh(patch, 1., op=op, stretch=stretch, precision="gpu-5mm")
    solved, stats = simulate_mesh_5mm(raw, 1., backend=backend)
    verts = solved["vertices"]
    mm = max(patch["width_cm"], patch["height_cm"]) / 3
    digest = hashlib.sha256()
    for v in verts:
        point = [c * mm for c in v[:3]]
        if not all(map(math.isfinite, point)):
            raise ValueError("Non-finite mesh")
        digest.update(struct.pack("<fff", *point))
    stats.update(mesh_sha256=digest.hexdigest(), real_mean_pitch_mm=round(
        stats["particle_distance_mm"] * mm / 10, 2))
    return raw, solved, stats, mm


def measure_opening(sleeve, *, band=None, arm_mm=None, clearance_mm=4.,
                    stretch="non_stretch", backend="auto"):
    """Estimate a local free rim and optional arm contact, without a sizing target."""
    smoothing = 5.0  # physical transition width, independent of design tolerances
    if not math.isfinite(clearance_mm) or clearance_mm < 0:
        raise ValueError("Clearance must be nonnegative and finite")
    shell = _edge(sleeve)
    piece = band if band is not None else sleeve
    flat = _edge(piece)
    if band is not None and (band is sleeve or abs(flat - 10 * band["width_cm"]) > .1):
        raise ValueError("Expected a separate straight cuff band")
    h = min(13., piece["height_cm"] * (1 if band else .45))
    patch = _window(piece, h)
    raw, solved, stats, mm = _solve(patch, "tube", stretch, backend)
    stride = raw["nu"] + 1

    def arc(row):
        return mm * sum(math.dist(a[:3], b[:3]) for a, b in zip(row, row[1:]))

    rest = arc(raw["vertices"][-stride:])
    rings = [arc(solved["vertices"][i:i+stride]) for i in range(0, len(solved["vertices"]), stride)]
    if abs(rest - flat) > max(3, .03 * flat):
        raise ValueError("Mesh width does not represent this rim")
    # Cancel chord discretization and the renderer's inset. Only the free
    # boundary supplies strain. An interior ring is used to flag flares.
    rim = flat * rings[-1] / rest
    x0, x1 = _scanline_x_bounds(patch["points_cm"], min(1.2, h * .5), patch["width_cm"])
    flare = max(0., flat - 10 * (x1 - x0))
    # A gathered join pulls a compliant strip further than a woven strip.
    # Bracket the share of excess transmitted from the seam to its free edge.
    transfer = {"non_stretch": 1/6, "low_stretch": 1/3,
                "mid_stretch": 2/3, "high_stretch": 2/3}[stretch]
    takeup = max(0., shell - flat) * transfer
    free = rim + takeup
    if flare > smoothing:
        # Free-hanging folds can contract the display mesh. The cut edge is
        # the natural length of a non-gathered hem, even when folded.
        free = max(free, flat)
        smoothing = max(smoothing, flare, abs(flat - rim))

    contact = None
    predicted = free
    if arm_mm is not None:
        # Offset circumference of a convex section. Smooth the transition
        # around first contact by the smoothing width on either side.
        contact = _positive("arm girth", arm_mm) + math.tau * clearance_mm
        predicted = .5 * (free + contact + math.hypot(free - contact, 2 * smoothing))
    return dict(zone="sleeve", observed_mm=round(predicted, 3), physics=stats,
                   free_mm=round(free, 3), limitations=["local_panel", "estimated_contact" if arm_mm else "free_hanging"],
                   piece=piece["name"], edge="cuff_outer" if band else "cuff_hem",
                   flat_mm=round(flat, 3), sleeve_join_mm=round(shell, 3),
                   rim_mm=round(rim, 3), transfer_mm=round(takeup, 3),
                   contact_mm=None if contact is None else round(contact, 3),
                   smoothing_mm=round(smoothing, 3), arm_mm=arm_mm, clearance_mm=clearance_mm,
                   flare_mm=round(flare, 3), probe_polygon_cm=patch["points_cm"])


def measure_armhole(front, landmarks_mm, *, stretch="non_stretch", backend="auto"):
    """Sample HPS to underarm displacement on one unsupported front panel."""
    if len(landmarks_mm) != 4 or not all(map(math.isfinite, landmarks_mm)):
        raise ValueError("Need HPS x/y and underarm x/y in millimetres")
    hx, hy, ax, ay = landmarks_mm
    depth = _positive("HPS drop", hy - ay)
    for x, y in ((hx, hy), (ax, ay)):
        if min(math.hypot(x - 10*u, y - 10*v) for u, v in front["points_cm"]) > .5:
            raise ValueError("Landmark missing on the front outline")
    top = max(y for _, y in front["points_cm"])
    height = min(top, max(27., top - ay/10 + 2))
    patch = _window(front, height, upper=True)
    raw, solved, stats, mm = _solve(patch, "drape", stretch, backend)
    nu, nv = raw["nu"], raw["nv"]
    x_offset = min(x for x, y in front["points_cm"] if y >= top-height)
    if top > height:
        x_offset = min(x_offset, _scanline_x_bounds(front["points_cm"], top-height, front["width_cm"])[0])

    def sample(x, y):
        v = max(0., min(1., (top - y/10) / height))
        y0 = patch["height_cm"] * (1 - min(.995, max(.005, v)))
        l, r = _scanline_x_bounds(patch["points_cm"], y0, patch["width_cm"])
        width = max(patch["width_cm"] * .14, r-l)
        u = max(0., min(1., .5 + (x/10 - x_offset - (l+r)/2) / width))
        i, j = min(int(u*nu), nu-1), min(int(v*nv), nv-1)

        def at(mesh):
            a, b = u*nu - i, v*nv - j
            return mm * sum(mesh["vertices"][(j+t)*(nu+1)+i+s][1] * w * z
                            for s, w in enumerate((1-a, a)) for t, z in enumerate((1-b, b)))
        return at(solved)

    h1 = sample(hx, hy)
    a1 = sample(ax, ay)
    # Normalize the free panel's overall fall along the underarm column.
    # This removes the preview stretch without averaging unrelated vertices.
    bottom = sample(ax, 10*(top-height))
    local = (h1 - a1) * (hy - 10*(top-height)) / _positive("panel span", h1-bottom)
    return dict(zone="armhole", observed_mm=round(local, 3), physics=stats,
                   piece=front["name"], limitations=["local_panel", "missing_shoulder_support"],
                   landmarks_mm=list(landmarks_mm), flat_mm=round(depth, 3),
                   free_span_mm=round(h1-a1, 3), reference_span_mm=round(h1-bottom, 3), probe_polygon_cm=patch["points_cm"])


def _unique_piece(pieces, name):
    matches = [p for p in pieces if p["name"] == name]
    if len(matches) != 1:
        raise ValueError(f"Need one exact match for {name!r}. Pieces: {[p['name'] for p in pieces]}")
    return matches[0]


def measure_cli(argv):
    """One measurement per invocation. Never infer a target or emit a fit decision."""
    import argparse
    import json
    from pathlib import Path

    from .cloth import STRETCH_PROFILES
    from .importers import load_pattern_pieces

    MEASURE_HELP_EPILOG = """Output Schema (stdout JSON):
  {
    "contract": "check_garment.measure.v1",
    "unit": "mm",
    "input_sha256": string,
    "piece": string,
    "stretch": string,
    "fit_verified": false,
    "measurement": {
      "piece": string,
      "edge": "cuff_hem" | "cuff_outer" | "front_armhole",
      "source_layer": string,
      "flat_mm": number,
      "observed_mm": number,
      "physics": { "converged": boolean, "backend": string, "particle_distance_mm": number },
      "limitations": string[]
    },
    "image_path": string | null
  }

Note:
  Local XPBD runs at fixed <=5 mm particle spacing automatically (no --particle-distance flag needed).

Exit codes:
  0  One JSON object written to stdout.
  2  Invalid arguments, ambiguous piece, or invalid geometry (error on stderr)."""

    parser = argparse.ArgumentParser(
        prog="check-garment measure",
        allow_abbrev=False,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Measure a net opening, cuff band, or front armhole. Prints JSON in mm.",
        epilog=MEASURE_HELP_EPILOG,
    )
    parser.add_argument("--input", "-i", required=True, type=Path)
    parser.add_argument("--piece", "-p", required=True, help="Exact piece name, bottom edge at y=0")
    parser.add_argument("--band-piece", help="Separate, straight cuff band in the same file")
    parser.add_argument("--arm-mm", type=float, help="Local arm girth excluding ease")
    parser.add_argument("--armhole-points-mm", type=float, nargs=4, metavar=("HX", "HY", "AX", "AY"),
                        help="HPS and underarm from lower left of a half front, y up")
    parser.add_argument("--stretch", default="non_stretch", choices=list(STRETCH_PROFILES))
    parser.add_argument("--backend", default="auto", choices=["auto", "metal", "native", "wasm", "cpu"])
    parser.add_argument("--out", type=Path, help="Optional local panel PNG")
    parser.add_argument("--json", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.armhole_points_mm and (args.arm_mm is not None or args.band_piece is not None):
        raise ValueError("Sleeve and front armhole are separate measurements")
    if args.out and (args.out.suffix.lower() != ".png" or args.out.resolve() == args.input.resolve()):
        raise ValueError("Choose a separate PNG path")
    digest = hashlib.sha256(args.input.read_bytes()).hexdigest()
    pieces = load_pattern_pieces(args.input)
    if hashlib.sha256(args.input.read_bytes()).hexdigest() != digest:
        raise ValueError("Input changed during measurement")
    piece = _unique_piece(pieces, args.piece)
    options = dict(stretch=args.stretch, backend=args.backend)
    if args.armhole_points_mm:
        result = measure_armhole(piece, args.armhole_points_mm, **options)
    else:
        band = _unique_piece(pieces, args.band_piece) if args.band_piece is not None else None
        result = measure_opening(piece, band=band, arm_mm=args.arm_mm, **options)
    polygon = result.pop("probe_polygon_cm")
    if piece.get("source_layer"):
        result["source_layer"] = piece["source_layer"]
    payload = dict(contract="check_garment.measure.v1", unit="mm", input_sha256=digest,
                   piece=piece["name"], stretch=args.stretch, fit_verified=False, measurement=result)
    if args.out:
        from .renderer import render_custom_piece_png
        patch = _normalize_piece(result["piece"], polygon, piece["source_format"], str(args.input))
        img, _ = render_custom_piece_png(patch, 1., args.out, op="drape" if args.armhole_points_mm else "tube",
                                         precision_mode="gpu-5mm", **options)
        payload["image_path"] = str(img.resolve())
    print(json.dumps(payload, ensure_ascii=False, allow_nan=False))
    return 0
