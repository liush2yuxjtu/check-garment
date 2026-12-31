"""Zero-dependency universal pattern importer for check-garment (v0.5.0).

Extracts real 2D pattern piece contours (normalized to cm) directly from:
  1. ASTM / AAMA / R12 `.dxf` (BLOCK + POLYLINE/VERTEX + LWPOLYLINE + LINE chains)
  2. ET CAD (布易 ET) `.prj` (Classic GBK & Modern v2020+ 496-byte interleaved UTF-8)
  3. CLO 3D `.zprj` / `.zpac` (reads inner `.pac` `mapShape2D` + `v2Position` directly)
  4. `.svg` (`<polygon>`, `<polyline>`, `<rect>`, `<path>`)
  5. `.json` / `.csv` custom coordinate polygons
"""

from __future__ import annotations

import io
import json
import math
import re
import struct
import zipfile
from pathlib import Path
from typing import Any, Sequence

Point = tuple[float, float]


def _poly_area(pts: Sequence[Point]) -> float:
    if len(pts) < 3:
        return 0.0
    s = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return abs(s) * 0.5


def _poly_perim(pts: Sequence[Point]) -> float:
    if len(pts) < 2:
        return 0.0
    tot = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1))
    if math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) > 1e-4:
        tot += math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1])
    return tot


def _infer_role(name: str, w_cm: float, h_cm: float) -> tuple[str, str]:
    """Infer (role, default_3d_op) from piece name and physical dimensions."""
    n = name.strip().lower()
    if any(k in n for k in ("cuff", "elastic", "松紧", "橡皮筋", "袖口")):
        return "cuff", "elastic"
    if any(k in n for k in ("sleeve", "袖")):
        return "sleeve", "tube"
    if any(k in n for k in ("collar", "neckband", "领", "捆", "binding")):
        return "collar", "tube"
    if any(k in n for k in ("skirt", "裙", "hem", "摆")):
        return "skirt", "tube"
    if any(k in n for k in ("pleat", "褶")):
        return "pleat", "pleat"
    if any(k in n for k in ("front", "前")):
        return "front", "drape"
    if any(k in n for k in ("back", "后")):
        return "back", "drape"
    if h_cm > 1e-3 and w_cm / h_cm > 2.6:
        return "collar", "tube"
    return "panel", "drape"


def _normalize_piece(name: str, pts_cm: list[Point], source_format: str, source_file: str,
                     *, explicit_cm: bool = False) -> dict[str, Any] | None:
    clean: list[Point] = []
    for x, y in pts_cm:
        if not (math.isfinite(x) and math.isfinite(y)):
            continue
        if not clean or math.hypot(x - clean[-1][0], y - clean[-1][1]) > 1e-3:
            clean.append((float(x), float(y)))
    if len(clean) >= 3 and math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-2:
        clean.pop()
    if len(clean) < 3:
        return None
    xs = [p[0] for p in clean]
    ys = [p[1] for p in clean]
    w = max(xs) - min(xs)
    h = max(ys) - min(ys)
    # Thin net strips are real pieces. Keep the noise filter for inferred units.
    if min(w, h) < 0.5 and (not explicit_cm or min(w, h) < 0.1 or _poly_area(clean) < 0.01):
        return None
    # Shift local origin to (0, 0) bottom-left with Y pointing UP in cm
    min_x, min_y = min(xs), min(ys)
    norm_pts = [(round(x - min_x, 3), round(y - min_y, 3)) for x, y in clean]
    role, default_op = _infer_role(name, w, h)
    return {
        "name": name.strip() or "piece",
        "role": role,
        "default_op": default_op,
        "source_format": source_format,
        "source_file": source_file,
        "width_cm": round(w, 2),
        "height_cm": round(h, 2),
        "perimeter_cm": round(_poly_perim(norm_pts), 2),
        "area_cm2": round(_poly_area(norm_pts), 1),
        "point_count": len(norm_pts),
        "points_cm": norm_pts,
    }


def _auto_scale_to_cm(polys: list[tuple[str, list[Point]]], hint_unit: str = "auto") -> list[tuple[str, list[Point]]]:
    """Normalize coordinates to centimeters when raw DXF/SVG uses mm (>150 span)."""
    if not polys:
        return polys
    if hint_unit == "mm":
        scale = 0.1
    elif hint_unit == "cm":
        scale = 1.0
    elif hint_unit == "inch":
        scale = 2.54
    else:
        max_span = 0.0
        for _, pts in polys:
            if len(pts) < 3:
                continue
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            max_span = max(max_span, max(xs) - min(xs), max(ys) - min(ys))
        scale = 0.1 if max_span > 140.0 else 1.0
    if scale == 1.0:
        return polys
    return [(n, [(x * scale, y * scale) for x, y in pts]) for n, pts in polys]


# ==================== 1. ASTM / AAMA / R12 DXF PARSER ====================

def parse_dxf_bytes(raw: bytes, filename: str = "pattern.dxf") -> list[dict[str, Any]]:
    text = raw.decode("utf-8", errors="replace")
    lines = [ln.strip() for ln in text.splitlines()]
    pairs: list[tuple[str, str]] = []
    for i in range(0, len(lines) - 1, 2):
        pairs.append((lines[i], lines[i + 1]))

    insunits = 0
    for i, (c, v) in enumerate(pairs):
        if c == "9" and v == "$INSUNITS" and i + 1 < len(pairs):
            try:
                insunits = int(pairs[i + 1][1])
            except ValueError:
                pass
            break
    unit_hint = {1: "inch", 4: "mm", 5: "cm"}.get(insunits, "auto")

    section = ""
    in_block = False
    block_name = ""
    raw_polys: list[tuple[str, list[Point], str]] = []  # (name, pts, layer)
    text_labels: list[tuple[str, float, float]] = []

    i = 0
    n = len(pairs)
    while i < n:
        code, val = pairs[i]
        if code == "0" and val == "SECTION" and i + 1 < n:
            section = pairs[i + 1][1].upper()
            i += 2
            continue
        if code == "0" and val == "ENDSEC":
            section = ""
            i += 1
            continue
        if section == "BLOCKS" and code == "0" and val == "BLOCK":
            in_block = True
            block_name = ""
            i += 1
            while i < n and pairs[i][0] != "0":
                if pairs[i][0] == "2":
                    block_name = pairs[i][1]
                i += 1
            continue
        if section == "BLOCKS" and code == "0" and val == "ENDBLK":
            in_block = False
            block_name = ""
            i += 1
            continue

        if code == "0" and val == "LWPOLYLINE":
            layer = "1"
            pts: list[Point] = []
            flags = None
            cur_x: float | None = None
            i += 1
            while i < n and pairs[i][0] != "0":
                ec, ev = pairs[i]
                if ec == "8":
                    layer = ev
                elif ec == "70":
                    flags = ev
                elif ec == "10":
                    cur_x = float(ev)
                elif ec == "20" and cur_x is not None:
                    pts.append((cur_x, float(ev)))
                    cur_x = None
                i += 1
            # An explicitly open internal guide cannot be a cut piece.
            if len(pts) >= 3 and not (layer == "5" and flags == "0"):
                nm = block_name if (in_block and block_name and not block_name.startswith("*")) else f"piece_{len(raw_polys) + 1}"
                raw_polys.append((nm, pts, layer))
            continue

        if code == "0" and val == "POLYLINE":
            layer = "1"
            pts = []
            i += 1
            while i < n and not (pairs[i][0] == "0" and pairs[i][1] == "SEQEND"):
                if pairs[i][0] == "8" and not pts:
                    layer = pairs[i][1]
                elif pairs[i][0] == "0" and pairs[i][1] == "VERTEX":
                    vx = vy = None
                    i += 1
                    while i < n and pairs[i][0] != "0":
                        if pairs[i][0] == "10":
                            vx = float(pairs[i][1])
                        elif pairs[i][0] == "20":
                            vy = float(pairs[i][1])
                        i += 1
                    if vx is not None and vy is not None:
                        pts.append((vx, vy))
                    continue
                i += 1
            if len(pts) >= 3:
                nm = block_name if (in_block and block_name and not block_name.startswith("*")) else f"piece_{len(raw_polys) + 1}"
                raw_polys.append((nm, pts, layer))
            i += 1
            continue

        if code == "0" and val == "TEXT":
            tx = ty = None
            txt = ""
            i += 1
            while i < n and pairs[i][0] != "0":
                ec, ev = pairs[i]
                if ec == "1":
                    txt = ev.strip()
                elif ec == "10":
                    tx = float(ev)
                elif ec == "20":
                    ty = float(ev)
                i += 1
            if txt and tx is not None and ty is not None and not txt.startswith("Piece Name:"):
                text_labels.append((txt, tx, ty))
            elif txt.startswith("Piece Name:") and tx is not None and ty is not None:
                text_labels.append((txt.split(":", 1)[1].strip(), tx, ty))
            continue

        i += 1

    # Prefer outer boundary Layer 1 / 14 / largest contour per block name
    grouped: dict[str, list[tuple[list[Point], str, float]]] = {}
    for idx, (nm, pts, layer) in enumerate(raw_polys):
        # Skip internal drill/notch/seam-allowance duplicates when Layer 1 exists
        key = nm if not nm.startswith("piece_") else f"piece_{idx + 1}"
        # Assign nearest TEXT label for unblocked LWPOLYLINEs
        if key.startswith("piece_") and text_labels:
            cx = sum(p[0] for p in pts) / len(pts)
            cy = sum(p[1] for p in pts) / len(pts)
            best_lbl = min(text_labels, key=lambda t: math.hypot(t[1] - cx, t[2] - cy))
            if math.hypot(best_lbl[1] - cx, best_lbl[2] - cy) < max(50.0, _poly_perim(pts) * 0.4):
                key = best_lbl[0]
        grouped.setdefault(key, []).append((pts, layer, _poly_area(pts)))

    chosen: list[tuple[str, list[Point]]] = []
    meta_by_key: dict[str, dict[str, Any]] = {}
    for key, cands in grouped.items():
        # ASTM D6673 / AAMA DXF: Layer 14 = net sew line (zero seam allowance),
        # Layer 1 = outer cut line (includes seam allowance when paired with Layer 14).
        # Prefer Layer 14 when present so net measurements are never inflated by seam allowance.
        layer14 = [c for c in cands if c[1].upper() in ("14", "SEW", "SEWLINE", "NET")]
        layer1 = [c for c in cands if c[1].upper() in ("1", "0", "CUT", "BOUNDARY")]
        if layer14:
            best = max(layer14, key=lambda c: c[2])
            cut_best = max(layer1, key=lambda c: c[2]) if layer1 else None
        else:
            best = max(layer1 or cands, key=lambda c: c[2])
            cut_best = None
        chosen.append((key, best[0]))
        meta_by_key[key] = {
            "source_layer": best[1],
            "cut_pts_raw": cut_best[0] if cut_best is not None else None,
        }

    # Preserve exact scale factor computed by _auto_scale_to_cm so cut_pts_raw uses identical scaling
    scaled = _auto_scale_to_cm(chosen, hint_unit=unit_hint)
    pieces: list[dict[str, Any]] = []
    for (orig_nm, orig_pts), (nm, pts) in zip(chosen, scaled):
        pc = _normalize_piece(nm, pts, "dxf", filename)
        if pc is not None:
            m = meta_by_key.get(orig_nm, {})
            pc["source_layer"] = m.get("source_layer", "1")
            cut_raw = m.get("cut_pts_raw")
            if cut_raw:
                ow = max(p[0] for p in orig_pts) - min(p[0] for p in orig_pts)
                sw = max(p[0] for p in pts) - min(p[0] for p in pts)
                sf = (sw / ow) if ow > 1e-9 else 1.0
                cw = (max(p[0] for p in cut_raw) - min(p[0] for p in cut_raw)) * sf
                ch = (max(p[1] for p in cut_raw) - min(p[1] for p in cut_raw)) * sf
                pc["cut_width_cm"] = round(cw, 4)
                pc["cut_height_cm"] = round(ch, 4)
            pieces.append(pc)
    return pieces


# ==================== 2. ET CAD (布易 ET) `.prj` PARSER ====================

def _deinterleave_et_prj(raw: bytes) -> tuple[bytes, str]:
    if len(raw) >= 16 and raw[14:16] == b"PD":
        return raw, "et_classic_gbk"
    out = bytearray()
    for s in range(0, len(raw), 496):
        ch = raw[s : s + 496]
        h = (len(ch) + 1) // 2
        dec = bytearray(len(ch))
        dec[0::2] = ch[:h]
        dec[1::2] = ch[h:]
        out.extend(dec)
    plain = bytes(out)
    if len(plain) >= 16 and plain[14:16] == b"PD":
        return plain, "et_v2020_utf8"
    return raw, "unknown"


def _chain_et_segments(segs: list[list[Point]], tol: float = 0.5) -> list[list[Point]]:
    rem = [list(s) for s in segs if len(s) >= 2]
    loops: list[list[Point]] = []
    while rem:
        poly = rem.pop(0)
        changed = True
        while changed:
            changed = False
            best: tuple[float, int, bool, bool] | None = None
            for idx, seg in enumerate(rem):
                d1 = math.hypot(poly[-1][0] - seg[0][0], poly[-1][1] - seg[0][1])
                d2 = math.hypot(poly[-1][0] - seg[-1][0], poly[-1][1] - seg[-1][1])
                d3 = math.hypot(poly[0][0] - seg[-1][0], poly[0][1] - seg[-1][1])
                d4 = math.hypot(poly[0][0] - seg[0][0], poly[0][1] - seg[0][1])
                for dist, rev, pre in ((d1, False, False), (d2, True, False), (d3, False, True), (d4, True, True)):
                    if dist <= tol and (best is None or dist < best[0]):
                        best = (dist, idx, rev, pre)
            if best is not None:
                _, idx, rev, pre = best
                seg = list(reversed(rem.pop(idx))) if rev else rem.pop(idx)
                poly = (seg[:-1] + poly) if pre else (poly + seg[1:])
                changed = True
        if len(poly) >= 4:
            loops.append(poly)
    return loops


def parse_et_prj_bytes(raw: bytes, filename: str = "pattern.prj") -> list[dict[str, Any]]:
    plain, fmt = _deinterleave_et_prj(raw)
    if fmt == "unknown":
        raise ValueError(f"Unsupported or corrupted ET .prj file: {filename}")

    grouped_segs: dict[tuple[str, str], list[list[Point]]] = {}
    label_anchors: list[tuple[str, float, float]] = []

    if fmt == "et_v2020_utf8":
        # Parse header style name + label anchors (`<style> <size> <pname>*<qty>`)
        pos = 110
        hdr_strings: list[str] = []
        while pos < 260:
            slen = struct.unpack_from("<H", plain, pos)[0]
            if 1 <= slen <= 64 and pos + 2 + slen <= 260:
                try:
                    s = plain[pos + 2 : pos + 2 + slen].decode("utf-8")
                    if all(ord(c) >= 32 for c in s):
                        hdr_strings.append(s)
                        pos += 2 + slen
                        continue
                except Exception:
                    pass
            pos += 1
        style_name = next((s for s in hdr_strings if re.fullmatch(r"[A-Za-z0-9_-]{6,24}", s)), "")
        base_size = next((s for s in hdr_strings if s in ("XS", "S", "M", "L", "XL", "2XL", "3XL")), "M")
        meta_start = len(plain)
        if style_name:
            style_pat = struct.pack("<H", len(style_name)) + style_name.encode("utf-8")
            for m in re.finditer(re.escape(style_pat), plain):
                if m.start() >= 1000:
                    meta_start = min(meta_start, m.start())
            lbl_prefix = f"{style_name} {base_size} ".encode("utf-8")
            for m in re.finditer(re.escape(lbl_prefix), plain):
                p = m.start()
                if p >= 2:
                    slen = struct.unpack_from("<H", plain, p - 2)[0]
                    if p + slen + 8 <= len(plain):
                        lbl = plain[p : p + slen].decode("utf-8", errors="replace")
                        lx, ly = struct.unpack_from("<ff", plain, p + slen)
                        short = lbl.replace(f"{style_name} {base_size} ", "").split("*")[0].strip()
                        if short and math.isfinite(lx) and math.isfinite(ly):
                            label_anchors.append((short, lx, ly))

        geom_end = meta_start if meta_start < len(plain) else len(plain)
        # 1) B-spline curves (ctype=4, marker 0xFFFFFFFF)
        markers = [30000 + m.start() for m in re.finditer(b"\xff\xff\xff\xff", plain[30000:geom_end])]
        for marker, limit in zip(markers, markers[1:] + [geom_end]):
            if marker < 30041 or marker + 24 > limit:
                continue
            if struct.unpack_from("<I", plain, marker - 31)[0] != 4:
                continue
            cnt = struct.unpack_from("<I", plain, marker + 4)[0]
            wt = struct.unpack_from("<f", plain, marker - 8)[0]
            if not (2 <= cnt <= 1000 and abs(wt - 1.0) < 1e-4):
                continue
            rgb1 = plain[marker - 37 : marker - 34].hex()
            f1 = plain[marker - 34 : marker - 31].hex()
            pts_all: list[Point] = []
            pos = marker + 20
            while pos + 12 <= limit and len(pts_all) < 2 * cnt + 2:
                x, y, flg = struct.unpack_from("<ffI", plain, pos)
                if flg == 0 and -5000.0 <= x <= 5000.0 and -5000.0 <= y <= 5000.0 and max(abs(x), abs(y)) > 1.0:
                    pts_all.append((x, y))
                    pos += 12
                else:
                    pos += 4
            if len(pts_all) == 2 * cnt + 2:
                anchors = [0, 3, *range(4, 2 * cnt, 2)]
                eid = struct.unpack_from("<I", plain, marker - 41)[0]
                grouped_segs.setdefault((rgb1, f1), []).append((eid, [pts_all[k] for k in anchors if k < len(pts_all)]))

        # 2) Straight segments (ctype=2, width=1.0f -> 00 00 80 3f)
        pos = 30000
        while True:
            mk = plain.find(b"\x00\x00\x80\x3f", pos, geom_end - 30)
            if mk == -1:
                break
            pos = mk + 1
            if mk < 30025 or struct.unpack_from("<I", plain, mk - 15)[0] != 2:
                continue
            eid = struct.unpack_from("<I", plain, mk - 25)[0]
            rgb1 = plain[mk - 21 : mk - 18].hex()
            f1 = plain[mk - 18 : mk - 15].hex()
            x0, y0, z0, x1, y1, z1 = struct.unpack_from("<ffIffI", plain, mk + 9)
            if z0 == 0 and z1 == 0 and all(-5000.0 <= v <= 5000.0 for v in (x0, y0, x1, y1)) and max(abs(x0), abs(y0)) > 1.0 and math.hypot(x1 - x0, y1 - y0) > 0.05:
                grouped_segs.setdefault((rgb1, f1), []).append((eid, [(x0, y0), (x1, y1)]))
                pos = mk + 33
    else:
        # Classic ET CAD GBK polyline blocks
        pos = 1000
        while True:
            mk = plain.find(b"\x00\x00\x80\x3f", pos, len(plain) - 24)
            if mk == -1:
                break
            pos = mk + 4
            if mk < 1033 or not (plain[mk - 29 : mk - 26] == plain[mk - 15 : mk - 12] == plain[mk - 3 : mk]):
                continue
            cnt = struct.unpack_from("<I", plain, mk + 8)[0]
            stop = mk + 12 + cnt * 12
            if not (2 <= cnt <= 4000 and stop <= len(plain)):
                continue
            pts: list[Point] = []
            ok = True
            for off in range(mk + 12, stop, 12):
                x, y, flg = struct.unpack_from("<ffI", plain, off)
                if not (-10000.0 < x < 10000.0 and -10000.0 < y < 10000.0 and flg in (0, 1, 2)):
                    ok = False
                    break
                pts.append((x, y))
            if ok and len(pts) >= 2:
                grouped_segs.setdefault(("classic", "00"), []).append((0, pts))
                pos = stop

    # Separate master net-boundary curves vs imported-AI overlay curves
    ai_segs = [pts for _, pts in grouped_segs.get(("fbc402", "000001"), [])]
    ai_starts = [s[0] for s in ai_segs if s]
    master_segs: list[list[Point]] = []
    for (rgb1, f1), items in grouped_segs.items():
        if rgb1 in ("9e003f", "007fff", "classic") and f1 in ("010000", "030000", "810000", "830000", "00"):
            master_segs.extend(pts for _, pts in items)
        elif rgb1 == "fbc402" and f1 in ("010000", "030000"):
            for eid, pts in items:
                if eid >= 0x6B1A7000 and not any(math.hypot(pts[0][0] - ax, pts[0][1] - ay) < 0.2 for ax, ay in ai_starts):
                    master_segs.append(pts)

    all_loops = _chain_et_segments(master_segs, tol=1.6) if master_segs else _chain_et_segments(ai_segs, tol=0.6)
    if not all_loops:
        all_loops = _chain_et_segments([pts for items in grouped_segs.values() for _, pts in items], tol=1.2)

    all_loops.sort(key=_poly_area, reverse=True)
    kept: list[list[Point]] = []
    for lp in all_loops:
        if _poly_area(lp) < 25.0:
            continue
        cx = sum(p[0] for p in lp) / len(lp)
        cy = sum(p[1] for p in lp) / len(lp)
        if any(math.hypot(cx - sum(p[0] for p in k) / len(k), cy - sum(p[1] for p in k) / len(k)) < 6.0 for k in kept):
            continue
        kept.append(lp)

    pieces: list[dict[str, Any]] = []
    for idx, lp in enumerate(kept):
        nm = f"et_piece_{idx + 1}"
        if label_anchors:
            xs = [p[0] for p in lp]; ys = [p[1] for p in lp]
            cx, cy = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys))
            best_lbl = min(label_anchors, key=lambda a: math.hypot(a[1] - cx, a[2] - cy))
            if math.hypot(best_lbl[1] - cx, best_lbl[2] - cy) < max(max(xs) - min(xs), max(ys) - min(ys)):
                nm = best_lbl[0]
        pc = _normalize_piece(nm, lp, "et_prj", filename)
        if pc is not None:
            pieces.append(pc)
    return pieces


# ==================== 3. CLO 3D `.zprj` / `.zpac` PARSER ====================

def parse_clo_zprj_bytes(raw: bytes, filename: str = "design.zprj") -> list[dict[str, Any]]:
    """Extract real 2D pattern piece contours directly from CLO 3D `.zprj` or `.zpac` ZIP archive."""
    pac_bytes: bytes | None = None
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        names = zf.namelist()
        pac_candidates = [n for n in names if n.lower().endswith(".pac")]
        if pac_candidates:
            pac_bytes = zf.read(pac_candidates[0])
        else:
            zpac_candidates = [n for n in names if n.lower().endswith(".zpac")]
            if zpac_candidates:
                inner = zf.read(zpac_candidates[0])
                with zipfile.ZipFile(io.BytesIO(inner)) as zpf:
                    inner_pacs = [n for n in zpf.namelist() if n.lower().endswith(".pac")]
                    if inner_pacs:
                        pac_bytes = zpf.read(inner_pacs[0])
    if not pac_bytes:
        raise ValueError(f"No CLO3D .pac pattern payload found inside {filename}")

    shapes = [m.start() for m in re.finditer(b"mapShape2D", pac_bytes)]
    pieces: list[dict[str, Any]] = []
    seen_sigs: set[tuple[int, int, int]] = set()

    for idx, s in enumerate(shapes):
        end = shapes[idx + 1] if idx + 1 < len(shapes) else len(pac_bytes)
        pre = pac_bytes[max(0, s - 12000) : s]
        name = f"clo_piece_{len(pieces) + 1}"
        for m in reversed(list(re.finditer(b"qsNameUTF8", pre))):
            seg = pre[m.end() : m.end() + 64]
            m2 = re.match(rb"([^\x00-\x1f]{1,40}?)(?:qs|ui|en|b[A-Z]|f[A-Z]|v[23]|map|list|arr)", seg)
            if m2:
                cand = m2.group(1).decode("utf-8", errors="ignore").strip()
                if cand and cand not in ("None", "Default", "Unknown") and not cand.startswith("qs"):
                    name = cand
                    break

        lp = pac_bytes.find(b"listPoint", s, min(end, s + 4000))
        if lp == -1:
            continue
        list_end = pac_bytes.find(b"listLine", lp, end)
        if list_end == -1:
            list_end = min(end, lp + 120000)
        pts_cm: list[Point] = []
        for pm in re.finditer(b"v2Position", pac_bytes[lp:list_end]):
            off = lp + pm.end()
            if off + 8 <= len(pac_bytes):
                x, y = struct.unpack_from("<2f", pac_bytes, off)
                if math.isfinite(x) and math.isfinite(y) and -20000.0 < x < 20000.0 and -20000.0 < y < 20000.0:
                    pts_cm.append((x / 10.0, y / 10.0))  # CLO3D internal unit is mm -> cm

        pc = _normalize_piece(name, pts_cm, "clo_zprj", filename)
        if pc is None:
            continue
        # Deduplicate origin/paired duplicate mapShape2D blocks with identical bbox + vertex count
        sig = (pc["point_count"], round(pc["width_cm"] * 10), round(pc["height_cm"] * 10))
        if sig in seen_sigs and name.startswith("clo_piece_"):
            continue
        if pieces and (
            pieces[-1]["point_count"] == pc["point_count"]
            and abs(pieces[-1]["width_cm"] - pc["width_cm"]) < 0.05
            and abs(pieces[-1]["height_cm"] - pc["height_cm"]) < 0.05
        ):
            continue
        seen_sigs.add(sig)
        pieces.append(pc)
    return pieces


# ==================== 4. SVG & JSON/CSV PARSERS ====================

def _sample_svg_path(d: str) -> list[Point]:
    tokens = re.findall(r"[MmLlHhVvCcQqZz]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", d)
    pts: list[Point] = []
    cmd = ""
    cx = cy = sx = sy = 0.0
    i = 0
    while i < len(tokens):
        tk = tokens[i]
        if tk.isalpha():
            cmd = tk
            i += 1
            if cmd in ("Z", "z"):
                if pts and math.hypot(cx - sx, cy - sy) > 1e-4:
                    pts.append((sx, sy))
                cx, cy = sx, sy
            continue
        if cmd in ("M", "m", "L", "l"):
            x, y = float(tokens[i]), float(tokens[i + 1])
            i += 2
            if cmd in ("m", "l"):
                x += cx; y += cy
            if cmd in ("M", "m"):
                sx, sy = x, y
                cmd = "L" if cmd == "M" else "l"
            pts.append((x, y))
            cx, cy = x, y
        elif cmd in ("H", "h"):
            x = float(tokens[i]) + (cx if cmd == "h" else 0.0)
            i += 1
            pts.append((x, cy)); cx = x
        elif cmd in ("V", "v"):
            y = float(tokens[i]) + (cy if cmd == "v" else 0.0)
            i += 1
            pts.append((cx, y)); cy = y
        elif cmd in ("C", "c") and i + 5 < len(tokens):
            vals = [float(tokens[i + k]) for k in range(6)]
            i += 6
            if cmd == "c":
                vals = [vals[0]+cx, vals[1]+cy, vals[2]+cx, vals[3]+cy, vals[4]+cx, vals[5]+cy]
            p0 = (cx, cy); p1 = (vals[0], vals[1]); p2 = (vals[2], vals[3]); p3 = (vals[4], vals[5])
            for step in range(1, 9):
                t = step / 8.0; mt = 1.0 - t
                px = mt**3*p0[0] + 3*mt*mt*t*p1[0] + 3*mt*t*t*p2[0] + t**3*p3[0]
                py = mt**3*p0[1] + 3*mt*mt*t*p1[1] + 3*mt*t*t*p2[1] + t**3*p3[1]
                pts.append((px, py))
            cx, cy = p3
        elif cmd in ("Q", "q") and i + 3 < len(tokens):
            vals = [float(tokens[i + k]) for k in range(4)]
            i += 4
            if cmd == "q":
                vals = [vals[0]+cx, vals[1]+cy, vals[2]+cx, vals[3]+cy]
            p0 = (cx, cy); p1 = (vals[0], vals[1]); p2 = (vals[2], vals[3])
            for step in range(1, 7):
                t = step / 6.0; mt = 1.0 - t
                pts.append((mt*mt*p0[0] + 2*mt*t*p1[0] + t*t*p2[0], mt*mt*p0[1] + 2*mt*t*p1[1] + t*t*p2[1]))
            cx, cy = p2
        else:
            i += 1
    # Flip SVG Y-down to Cartesian Y-up
    return [(x, -y) for x, y in pts]


def parse_svg_bytes(raw: bytes, filename: str = "pattern.svg") -> list[dict[str, Any]]:
    text = raw.decode("utf-8", errors="replace")
    found: list[tuple[str, list[Point]]] = []
    for idx, m in enumerate(re.finditer(r"<path[^>]*?\bd=\"([^\"]+)\"[^>]*>", text)):
        id_m = re.search(r'\bid="([^"]+)"', m.group(0))
        if 'data-guide="true"' in m.group(0):
            continue
        pts = _sample_svg_path(m.group(1))
        if len(pts) >= 3:
            found.append((id_m.group(1) if id_m else f"svg_piece_{idx + 1}", pts))
    for idx, m in enumerate(re.finditer(r"<(?:polygon|polyline)[^>]*?\bpoints=\"([^\"]+)\"[^>]*>", text)):
        id_m = re.search(r'\bid="([^"]+)"', m.group(0))
        nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+", m.group(1))]
        pts = [(nums[k], -nums[k + 1]) for k in range(0, len(nums) - 1, 2)]
        if len(pts) >= 3:
            found.append((id_m.group(1) if id_m else f"svg_poly_{idx + 1}", pts))
    unit = re.search(r'<svg\b[^>]*\bdata-unit="(cm|mm)"', text)
    scaled = _auto_scale_to_cm(found, unit.group(1) if unit else "auto")
    return [pc for nm, pts in scaled if (pc := _normalize_piece(nm, pts, "svg", filename)) is not None]


def parse_json_or_csv_bytes(raw: bytes, filename: str = "pattern.json") -> list[dict[str, Any]]:
    text = raw.decode("utf-8", errors="replace").strip()
    found: list[tuple[str, list[Point]]] = []
    hint = "auto"
    if text.startswith("{") or text.startswith("["):
        data = json.loads(text)
        if isinstance(data, dict) and data.get("unit") == "cm":
            hint = "cm"
        if isinstance(data, list) and data and isinstance(data[0], (list, tuple)):
            found.append((Path(filename).stem, [(float(p[0]), float(p[1])) for p in data]))
        elif isinstance(data, dict) and "pieces" in data:
            for idx, item in enumerate(data["pieces"]):
                pts = item.get("points_cm") or item.get("points") or item.get("polygon") or []
                found.append((item.get("name") or f"piece_{idx + 1}", [(float(p[0]), float(p[1])) for p in pts]))
        elif isinstance(data, dict) and ("points" in data or "points_cm" in data):
            pts = data.get("points_cm") or data.get("points") or []
            found.append((data.get("name") or Path(filename).stem, [(float(p[0]), float(p[1])) for p in pts]))
    else:
        pts: list[Point] = []
        for ln in text.splitlines():
            nums = re.findall(r"[-+]?\d*\.?\d+", ln)
            if len(nums) >= 2:
                pts.append((float(nums[0]), float(nums[1])))
        if len(pts) >= 3:
            found.append((Path(filename).stem, pts))
    scaled = _auto_scale_to_cm(found, hint)
    return [pc for nm, pts in scaled if (pc := _normalize_piece(nm, pts, "json_csv", filename, explicit_cm=hint == "cm")) is not None]


def load_pattern_pieces(path: Path | str) -> list[dict[str, Any]]:
    """Auto-detect and parse pieces from `.dxf`, `.prj`, `.zprj`, `.zpac`, `.svg`, `.json`, or `.csv`."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Pattern file not found: {p}")
    raw = p.read_bytes()
    ext = p.suffix.lower()
    if ext == ".dxf":
        pieces = parse_dxf_bytes(raw, p.name)
    elif ext == ".prj":
        pieces = parse_et_prj_bytes(raw, p.name)
    elif ext in (".zprj", ".zpac"):
        pieces = parse_clo_zprj_bytes(raw, p.name)
    elif ext == ".svg":
        pieces = parse_svg_bytes(raw, p.name)
    elif ext in (".json", ".csv", ".txt"):
        pieces = parse_json_or_csv_bytes(raw, p.name)
    else:
        raise ValueError(f"Unsupported pattern format {ext!r}. Use .dxf, .prj, .zprj, .zpac, .svg, .json, or .csv")
    if not pieces:
        raise ValueError(f"No valid closed 2D pattern pieces extracted from {p.name}")
    return pieces


def select_piece(pieces: list[dict[str, Any]], selector: str | None) -> dict[str, Any]:
    """Select one piece by exact name, partial substring, or 0/1-based index."""
    if not pieces:
        raise ValueError("Empty piece list")
    if not selector:
        return pieces[0]
    sel = selector.strip()
    if sel.isdigit():
        idx = int(sel)
        if 0 <= idx < len(pieces):
            return pieces[idx]
        if 1 <= idx <= len(pieces):
            return pieces[idx - 1]
    low = sel.lower()
    for pc in pieces:
        if pc["name"].lower() == low:
            return pc
    for pc in pieces:
        if low in pc["name"].lower() or low in pc["role"].lower():
            return pc
    raise ValueError(f"Piece {selector!r} not found. Available: {[pc['name'] for pc in pieces]}")
