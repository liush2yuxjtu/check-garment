"""Local drafting guidance in millimetres. Inputs are normalized net pieces in cm.

Use only the specified open edge. A sleeve tube cannot determine shoulder
placement or simulate friction with a moving avatar. The correction rules
below are design hypotheses, never a clearance or production certificate.
"""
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


def _report(zone, target, prediction, stats, reason, change, **details):
    if not stats["converged"]:
        reason = "solver_unconverged"
    return dict(zone=zone, target_mm=round(target, 2), observed_mm=round(prediction, 2),
                margin_mm=round(prediction - target, 2), physics=stats,
                action="keep" if reason else "adjust", reason=reason or "outside_tolerance",
                delta_mm=0. if reason else round(change, 2), **details)


def opening_guidance(sleeve, target_mm, *, band=None, arm_mm=None, clearance_mm=4.,
                     stretch="non_stretch", backend="auto", tolerance_mm=5.):
    """Guide an opening. Supply local girth only for openings resting on the arm.

    The separate band, when present, is a straight strip with horizontal free
    edge. The ratio between the two pieces must stay fixed when resizing.
    """
    target = _positive("target", target_mm)
    tolerance = _positive("tolerance", tolerance_mm)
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
    if flare > tolerance:
        # Free-hanging folds can contract the display mesh. The cut edge is
        # the natural length of a non-gathered hem, even when folded.
        free = max(free, flat)
        tolerance = max(tolerance, flare, abs(flat - rim))

    contact = None
    predicted = free
    if arm_mm is not None:
        # Offset circumference of a convex section. Smooth the transition
        # around first contact by one tolerance on either side.
        contact = _positive("arm girth", arm_mm) + math.tau * clearance_mm
        predicted = .5 * (free + contact + math.hypot(free - contact, 2 * tolerance))
    reason = None
    if contact is not None and free <= contact + tolerance and target <= contact + 3 * tolerance:
        reason = "contact_limited"
    elif abs(predicted - target) <= tolerance:
        reason = "flare_uncertain" if flare > 5 else "within_tolerance"
    # Inverse of the smoothed contact model, bounded to its useful range.
    desired = target
    if contact is not None and target > contact + tolerance:
        desired -= tolerance**2 / (target - contact)
    elif contact is not None:
        desired = contact
    delta = (desired - free) * flat / free
    return _report("sleeve", target, predicted, stats, reason, delta,
                   piece=piece["name"], edge="cuff_outer" if band else "cuff_hem",
                   flat_mm=round(flat, 3), sleeve_join_mm=round(shell, 3),
                   rim_mm=round(rim, 3), transfer_mm=round(takeup, 3),
                   contact_mm=None if contact is None else round(contact, 3),
                   tolerance_mm=round(tolerance, 3), arm_mm=arm_mm, clearance_mm=clearance_mm,
                   flare_mm=round(flare, 3), ring_mm=[round(r, 3) for r in rings],
                   probe_polygon_cm=patch["points_cm"])


def armhole_guidance(front, target_mm, landmarks_mm, *, stretch="non_stretch", backend="auto"):
    """Probe HPS and underarm landmarks on a single front half, origin bottom left.

    Return a local displacement measurement. Without the body, shoulder
    seam and neckline constraints it cannot authorize an automatic change.
    """
    target = _positive("target", target_mm)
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
    return _report("armhole", target, local, stats, "missing_shoulder_support", 0.,
                   landmarks_mm=list(landmarks_mm), flat_mm=round(depth, 3),
                   free_span_mm=round(h1-a1, 3), reference_span_mm=round(h1-bottom, 3), probe_polygon_cm=patch["points_cm"])


def choose_pattern(probes, penalties=None):
    """Select from an ordered list of valid probes with the baseline first.

    Penalties are dimensionless. One unit costs as much as a 5 mm residual.
    A hold on the baseline vetoes a speculative redraft.
    """
    if not probes:
        raise ValueError("No eligible patterns")
    costs = [0.] * len(probes) if penalties is None else list(penalties)
    if len(costs) != len(probes) or not all(math.isfinite(c) and c >= 0 for c in costs):
        raise ValueError("One nonnegative cost per pattern required")
    base = probes[0]
    if any((p["zone"], p["target_mm"], p.get("edge")) !=
           (base["zone"], base["target_mm"], base.get("edge"))
           or not p["physics"]["converged"] or not math.isfinite(p["margin_mm"])
           for p in probes):
        raise ValueError("Require converged probes of the same measurement and target")
    if base["action"] == "keep":
        return 0
    return min(range(len(probes)), key=lambda i: ((probes[i]["margin_mm"]/5)**2 + costs[i], i))
