"""Parametric garment blocks. All garment coordinates and POMs are in cm.

Each [lo, hi] scalar is a grade between the first and last sweep values. The
same generated control nets feed Python and the offline browser. These are
drafting references, not assembled, sewn, tensioned garments or fit verdicts.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

DATA = json.loads((Path(__file__).parent/"assets/wardrobe.json").read_text(encoding="utf-8"))
STYLES = DATA["styles"]
MEASURES = DATA["measures"]
GROUPS = DATA["groups"]


def metadata(slug):
    s = STYLES[slug]
    label, name, _ = MEASURES[s["measure"]]
    return dict(slug=slug, group=s["group"], group_label=GROUPS[s["group"]][0],
                label=s["label"], en_label=s["en"], param_label=label, en_param=name,
                unit="cm", min=s["sweep"][0], max=s["sweep"][-1], step=.5, default=s["default"],
                sweep=s["sweep"], book_ref="Parametric block", escalate=False,
                scope="garment", measure=s["measure"], focus=s["focus"][0])


def _grade(s, value):
    low, high = s["sweep"][0], s["sweep"][-1]
    if not low <= value <= high:
        raise ValueError(f"{s['en']}: expected {low}..{high} cm for {s['measure']}, got {value}")
    t = (value-low)/(high-low)
    return lambda x: x[0]+(x[1]-x[0])*t if isinstance(x, list) else x


def pattern(slug, value):
    s = STYLES[slug]
    grade = _grade(s, value)
    pieces = [{"name": name, "cut": count, "points_cm": [[round(grade(x), 4), round(-grade(y), 4)]
                                                         for x, y in line]}
              for name, count, line in s["pieces"]]
    return {"contract": "check_garment.block.v1", "slug": slug, "unit": "cm",
            "scope": "illustrative_net_blocks", "seam_allowance": False, "fit_verified": False,
            "measurements_cm": {k: round(grade(v), 3) for k, v in s["cm"].items()}, "pieces": pieces}


def evaluate(slug, value, stretch, target_cm=None):
    s = STYLES[slug]
    block = pattern(slug, value)
    key = s["measure"]
    _, label, divisor = MEASURES[key]
    # Negative ease cannot be validated from a stretch tier without measured recovery.
    needs_stretch = slug in {"leggings", "unitard", "bike-shorts"} and stretch in ("low_stretch", "non_stretch")
    verdict = "WARN_EXTREME" if needs_stretch else "VALID"
    note = "Check stretch and recovery" if needs_stretch else "Draft dimensions only"
    change = value-s["default"]
    result = {"scope": "garment", "measurement": key, "measurements_cm": block["measurements_cm"],
              "baseline_cm": s["default"], "source": "illustrative_block", "fit_verified": False,
              "piece_names": [p["name"] for p in block["pieces"]], "focus": s["focus"][0],
              "grade_divisor": divisor, "grade_cm": round(change/divisor, 3),
              "verdict": verdict, "requires_stretch_check": needs_stretch,
              "summary": f"{label} {value:g}cm | {note}"}
    if target_cm is not None:
        if not math.isfinite(target_cm) or target_cm <= 0:
            raise ValueError("Target must be a positive finished measurement in cm")
        diff = target_cm-block["measurements_cm"][key]
        result.update(target_cm=target_cm, target_delta_cm=round(diff, 3),
                      adjustment_cm=round(diff/divisor, 3),
                      target_in_range=s["sweep"][0] <= target_cm <= s["sweep"][-1],
                      summary=f"{label} {value:g}cm | To target {diff:+.1f}cm")
    return result


def blueprint(slug, value):
    """Place one instance of each actual net block at one shared scale."""
    outlines, guides = [], []
    offset, height = 0., 0.
    for pc in pattern(slug, value)["pieces"]:
        pts = pc["points_cm"]
        xs, ys = zip(*pts)
        width, length = max(xs)-min(xs), max(ys)-min(ys)
        rotated = width > 3*length
        if rotated:
            pts = [(-y, x) for x, y in pts]
            xs, ys = zip(*pts)
            width, length = length, width
        line = [(x-min(xs)+offset, max(ys)-y) for x, y in pts]
        outlines.append(line+[line[0]])
        guides.append([(offset+width/2, length*.3), (offset+width/2, length*.87)])
        offset += width+6
        height = max(height, length)
    width = offset-6
    scale = min(150/width, 110/height)
    def fit(lines):
        return [[(80+(x-width/2)*scale, 60+(y-height/2)*scale) for x, y in line] for line in lines]
    return {"outline": fit(outlines), "guides": fit(guides), "accent": []}


def _section(row, n, waves, stiffness, side, part):
    y, circumference, aspect, x, z, ripple, tilt, drop, gap, _ = row
    if part == "leg" and x == 0:
        # D-shaped half of the seat. The two mirrored panels share their centre seam.
        radius = circumference/(math.pi*(3*(1+aspect)-math.sqrt((3+aspect)*(1+3*aspect))))
        pts = []
        for i in range(n+1):
            u = i/n
            if .625 <= u <= .875:
                pts.append((0., -y, (u-.75)*8*radius*aspect))
            else:
                theta = (u+.175)*math.pi/.8 if u < .625 else (u-.875)*math.pi*1.75
                pts.append((side*radius*math.sin(theta), -y, radius*aspect*math.cos(theta)))
        return pts
    ripple *= .8+.2*stiffness
    # Fit the sampled, fluted perimeter before opening a neck or placket.
    ring = []
    for i in range(n+1):
        t = gap+(math.tau-2*gap)*i/n
        co, si = math.cos(t), -math.sin(t)
        r = 1+ripple*math.tau/circumference*math.cos(t*waves)
        ring.append((si*r, co*aspect*r, tilt*si+drop*max(0, co)**3))
    arc = sum(math.hypot(a[0]-b[0], a[1]-b[1]) for a, b in zip(ring, ring[1:]))
    k = circumference*(1-gap/math.pi)/arc
    return [((x+(-k if part == "leg" else k)*rx)*side, -y-offset, z+k*rz) for rx, rz, offset in ring]


def _detail(part, trim, u, v, band):
    f = min(u, 1-u)
    if part == "body":
        if trim in ("zip", "field", "button", "denim", "double", "tailored", "quilt", "belt") and f < .019:
            return 3
        if trim in ("belt", "wrap") and .34 < v < .4:
            return 2
        if trim in ("field", "denim", "tailored") and .058 < f < .161 and (.32 if trim == "denim" else .62) < v < (.49 if trim == "denim" else .78):
            return 2
        if trim == "pouch" and .55 < v < .83 and f < (.123+.14*(v-.55)):
            return 2
        if trim in ("double", "belt") and .055 < f < .087 and v < .68 and v*9 % 1 < .31:
            return 3
        if trim in ("wrap", "qipao") and abs(u-(.98-.19*v)) < .015:
            return 3
        if trim == "yoke" and .25 < v < .31:
            return 1
        if trim == "polo" and f < .024 and v < .36:
            return 3
    if part == "leg" and trim == "cargo" and .12 < u < .26 and .36 < v < .55:
        return 2
    if part == "leg" and trim == "sport" and .22 < u < .27:
        return 3
    if part == "skirt" and trim == "wrap" and abs(u-(.96-.11*v)) < .018:
        return 3
    return band


def build_mesh(slug, value, stretch, dense):
    s = STYLES[slug]
    grade = _grade(s, value)
    vertices, quads, panels = [], [], []
    mesh = {"slug": slug, "vertices": vertices, "quads": quads, "panels": panels,
            "cam": (-.22, .105), "stretch": stretch, "scope": "garment", "group": s["group"]}
    for part, waves, trim, control in s["parts"]:
        rows = [[grade(x) for x in row] for row in control]
        nu = max(48 if part in ("body", "skirt", "seat") else 32, waves*4)
        for side in ((1, -1) if part in ("leg", "sleeve", "strap") else (1,)):
            start, first = len(vertices), len(quads)
            prev = None
            lines = []
            for idx, row in enumerate(rows):
                section = _section(row, nu, waves, stretch["stiff"], side, part)
                if prev is not None:
                    count = max(1, math.ceil(max(math.dist(a, b) for a, b in zip(prev, section))/4))
                    for j in range(1, count+1):
                        lines.append(([(a+(b-a)*j/count, c+(d-c)*j/count, e+(f-e)*j/count)
                                      for (a, c, e), (b, d, f) in zip(prev, section)], row[-1]))
                else:
                    lines.append((section, 0))
                if [part, idx] == s["focus"]:
                    end = len(lines)-1
                prev = section
            nv = len(lines)-1
            panels.append({"part": part, "side": side, "first": start, "nu": nu, "nv": nv})
            for j, (line, band) in enumerate(lines):
                vertices.extend((*p, i/nu, j/nv) for i, p in enumerate(line))
                if not j:
                    continue
                for i in range(nu):
                    a = start+(j-1)*(nu+1)+i
                    u, v = (i+.5)/nu, (j-.5)/nv
                    flag = _detail(part, trim, u, v, band)
                    quads.append((a, a+1, a+nu+2, a+nu+1, u, v, flag))
            if dense and s["focus"][0] == part and side == 1:
                mesh["probe"] = _extract_probe(mesh, start, first, nu, nv, end, part)
    return mesh


def _extract_probe(mesh, start, first, nu, nv, end, part):
    """Refine a connected front patch only. Bound each structural edge by 4.9 mm.

    Sum subdivisions per control interval so every original grid corner is retained.
    Never treat adjacent panels as one rectangular cloth grid.
    """
    def p(y, x):
        return mesh["vertices"][start+y*(nu+1)+x][:3]

    def steps(length):
        return max(1, math.ceil(length/.49))

    left, top = 1, max(0, end-5)
    cols = []
    for i in range(left, nu//4):
        count = steps(max(math.dist(p(j, i), p(j, i+1)) for j in range(top, end+1)))
        if len(cols)+count > 64:
            break
        cols.extend((i, k/count) for k in range(count))
    right = cols[-1][0]+1
    rows = []
    for j in range(end-1, top-1, -1):
        count = steps(max(math.dist(p(j, i), p(j+1, i)) for i in range(left, right+1)))
        if len(rows)+count > 64:
            break
        rows[:0] = [(j, k/count) for k in range(count)]
    top = rows[0][0]
    removed = {first+j*nu+i for j in range(top, end) for i in range(left, right)}
    verts, quads = [], []
    w, h = len(cols), len(rows)
    for v, (j, fy) in enumerate(rows+[(end-1, 1)]):
        for u, (i, fx) in enumerate(cols+[(right-1, 1)]):
            a, b, c, d = p(j, i), p(j, i+1), p(j+1, i), p(j+1, i+1)
            pos = tuple((a[k]*(1-fx)+b[k]*fx)*(1-fy)+(c[k]*(1-fx)+d[k]*fx)*fy for k in range(3))
            verts.append((*pos, u/w, v/h))
            if u < w and v < h:
                q = v*(w+1)+u
                quads.append((q, q+1, q+w+2, q+w+1, u/w, v/h, 4))
    return {"slug": mesh["slug"], "part": part, "nu": w, "nv": h, "vertices": verts,
            "quads": quads, "stretch": mesh["stretch"], "removed": removed, "free_end": end == nv}


def insert_probe(mesh, patch):
    offset = len(mesh["vertices"])
    quads = [q for i, q in enumerate(mesh["quads"]) if i not in patch["removed"]]
    quads.extend((a+offset, b+offset, c+offset, d+offset, u, v, flag)
                 for a, b, c, d, u, v, flag in patch["quads"])
    return {**mesh, "vertices": mesh["vertices"]+patch["vertices"], "quads": quads, "probe": patch}
