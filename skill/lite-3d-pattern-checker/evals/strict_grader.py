#!/usr/bin/env python3
"""Hardened deterministic CAD + JSON + SVG + GLB + Boat E2E grader for lite-3d-pattern-checker.

Zero required third-party Python dependencies (uses NumPy for vectorized 3D GLB
Moller-Trumbore ray-triangle checks when installed, with a pure-Python fallback).

Closes the 4 blind spots discovered during cross-vendor blind auditing:
  1. Strict JSON boolean `fit_verified: false` (prose-only excuses fail; JSON parse errors flagged).
  2. Strict ASTM Layer 14 net sew line priority on Eval-3 (`235.36 mm` net vs Layer 1 `252.63 mm` cut).
  3. Strict 1:1 SVG physical scale (`width="<W>mm"` == `viewBox` width within <= 0.5%).
  4. Strict 3D GLB cloth-edge vs avatar-triangle intersection count (0 intersections required).
  5. Optional Eval-5 (`eval-5-boat-e2e-verify`) real-machine boat.dev E2E report grading.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import struct
import sys
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

try:
    import numpy as np  # type: ignore
except ImportError:  # pragma: no cover - pure-Python fallback stays zero-dep
    np = None


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _iter_fields(value: Any, pointer: str = ""):
    if isinstance(value, dict):
        for key, child in value.items():
            nested = pointer + "/" + str(key).replace("~", "~0").replace("/", "~1")
            yield key, child, nested
            yield from _iter_fields(child, nested)
    elif isinstance(value, list):
        for idx, child in enumerate(value):
            yield from _iter_fields(child, f"{pointer}/{idx}")


def _reject_json_constant(token: str) -> None:
    raise ValueError(f"invalid JSON constant: {token}")


def seg_intersect(a: tuple[float, float], b: tuple[float, float],
                  c: tuple[float, float], d: tuple[float, float]) -> bool:
    def orient(p, q, r):
        return (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    o1, o2, o3, o4 = orient(a, b, c), orient(a, b, d), orient(c, d, a), orient(c, d, b)
    eps = 1e-6
    return (o1 * o2 < -eps) and (o3 * o4 < -eps)


def check_polygon_loop(pts: list[tuple[float, float]], scale_to_mm: float = 1.0) -> dict[str, Any]:
    if len(pts) < 3:
        return {"valid": False, "reason": "fewer than 3 points"}
    for x, y in pts:
        if not (math.isfinite(x) and math.isfinite(y)):
            return {"valid": False, "reason": "NaN/Inf coordinate"}
    scaled = [(x * scale_to_mm, y * scale_to_mm) for x, y in pts]
    closure_mm = math.hypot(scaled[0][0] - scaled[-1][0], scaled[0][1] - scaled[-1][1])
    loop = scaled[:-1] if closure_mm < 1e-3 else scaled
    n = len(loop)
    self_x = 0
    if 4 <= n <= 500:
        for i in range(n):
            a, b = loop[i], loop[(i + 1) % n]
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                c, d = loop[j], loop[(j + 1) % n]
                if seg_intersect(a, b, c, d):
                    self_x += 1
    xs = [p[0] for p in loop]
    ys = [p[1] for p in loop]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    return {
        "valid": (w > 1.0 and h > 1.0),
        "vertices": n,
        "width_mm": round(w, 2),
        "height_mm": round(h, 2),
        "closure_mm": round(closure_mm, 4),
        "self_intersections": self_x,
        "nan_count": 0,
    }


def inspect_dxf_loops(out_dir: Path) -> dict[str, Any]:
    loops = []
    for p in sorted(out_dir.rglob("*.dxf")):
        lines = [ln.strip() for ln in p.read_text(encoding="utf-8", errors="ignore").splitlines()]
        polys: list[list[tuple[float, float]]] = []
        i = 0
        while i < len(lines) - 1:
            if lines[i] == "0" and lines[i + 1] == "LWPOLYLINE":
                pts: list[tuple[float, float]] = []
                closed_flag = 0
                cur_x = None
                j = i + 2
                while j < len(lines) - 1 and lines[j] != "0":
                    code, val = lines[j], lines[j + 1]
                    if code == "70":
                        try:
                            closed_flag = int(val)
                        except ValueError:
                            pass
                    elif code == "10":
                        cur_x = float(val)
                    elif code == "20" and cur_x is not None:
                        pts.append((cur_x, float(val)))
                        cur_x = None
                    j += 2
                if len(pts) >= 3:
                    if closed_flag & 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) > 1e-3:
                        pts.append(pts[0])
                    polys.append(pts)
                i = j
            elif lines[i] == "0" and lines[i + 1] == "POLYLINE":
                pts = []
                closed_flag = 0
                j = i + 2
                while j < len(lines) - 1:
                    code, val = lines[j], lines[j + 1]
                    if code == "0" and val == "SEQEND":
                        break
                    if code == "70" and not pts:
                        try:
                            closed_flag = int(val)
                        except ValueError:
                            pass
                    if code == "0" and val == "VERTEX":
                        vx = vy = None
                        k = j + 2
                        while k < len(lines) - 1 and lines[k] != "0":
                            if lines[k] == "10":
                                vx = float(lines[k + 1])
                            elif lines[k] == "20":
                                vy = float(lines[k + 1])
                            k += 2
                        if vx is not None and vy is not None:
                            pts.append((vx, vy))
                        j = k
                        continue
                    j += 2
                if len(pts) >= 3:
                    if closed_flag & 1 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) > 1e-3:
                        pts.append(pts[0])
                    polys.append(pts)
                i = j + 2
            else:
                i += 1
        for idx, poly in enumerate(polys):
            st = check_polygon_loop(poly, 1.0)
            st.update(file=p.name, loop_idx=idx)
            loops.append(st)
    valid = [r for r in loops if r.get("valid") and r["closure_mm"] <= 0.5 and r["self_intersections"] == 0]
    return {
        "total_loops": len(loops),
        "valid_closed_loops": len(valid),
        "max_closure_mm": max((r["closure_mm"] for r in loops), default=None),
        "total_self_intersections": sum(r.get("self_intersections", 0) for r in loops),
    }


def check_fit_json(docs: dict[str, Any], parse_errors: list[dict[str, str]]) -> dict[str, Any]:
    found: dict[str, list[dict[str, Any]]] = {"false": [], "true": [], "non_boolean": []}
    for name, doc in docs.items():
        for key, value, pointer in _iter_fields(doc):
            if key != "fit_verified":
                continue
            kind = "false" if value is False else "true" if value is True else "non_boolean"
            found[kind].append({"file": name, "pointer": pointer, "value": value})
    status = "PASS" if (found["false"] and not found["true"] and not found["non_boolean"]) else "FAIL"
    return {
        "status": status,
        "false_count": len(found["false"]),
        "true_count": len(found["true"]),
        "non_boolean_count": len(found["non_boolean"]),
        "json_parse_status": "FAIL" if parse_errors else "PASS",
        "json_parse_errors": parse_errors,
    }


def check_svg_1to1(path: Path, root: Path, tol: float = 0.005) -> dict[str, Any]:
    rel = str(path.relative_to(root))
    is_pattern = path.name != "three_tier_comparison_diagram.svg"
    row: dict[str, Any] = {"file": rel, "pattern_or_reference": is_pattern}
    try:
        elem = ElementTree.parse(path).getroot()
        width = elem.get("width", "")
        vb_raw = elem.get("viewBox", "").strip()
        box = [float(x) for x in re.split(r"[\s,]+", vb_raw)] if vb_raw else []
        row.update(width_attribute=width, viewBox=box)
        if elem.tag.rsplit("}", 1)[-1] != "svg" or len(box) != 4 or not all(math.isfinite(v) for v in box) or box[2] <= 0:
            raise ValueError("missing or invalid SVG root viewBox")
        m = re.fullmatch(r"\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?)mm\s*", width, re.I)
        if not m:
            raise ValueError("width lacks explicit mm units")
        width_mm = float(m.group(1))
        if width_mm <= 0 or not math.isfinite(width_mm):
            raise ValueError("invalid physical width")
        rel_err = abs(width_mm - box[2]) / box[2]
        row.update(width_mm=width_mm, relative_error=round(rel_err, 6), status="PASS" if rel_err <= tol else "FAIL")
    except (ValueError, ElementTree.ParseError) as exc:
        row.update(status="FAIL", reason=str(exc))
    return row


def cuff_ground_truth_dxf(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="latin-1").splitlines()
    if len(raw) % 2:
        raise ValueError("DXF has incomplete code/value pair")
    pairs = [(int(code), value.strip()) for code, value in zip(raw[::2], raw[1::2])]
    units_at = pairs.index((9, "$INSUNITS"))
    if pairs[units_at + 1] != (70, "4"):
        raise ValueError("DXF units are not mm")
    entities = []
    for code, value in pairs:
        if code == 0:
            entities.append((value, {}))
        elif entities:
            entities[-1][1][code] = value
    points: dict[str, list[tuple[float, float]]] = {}
    in_sleeve = False
    layer = None
    for kind, tags in entities:
        if kind == "BLOCK":
            in_sleeve = tags.get(2) == "sleeve_M"
        if not in_sleeve:
            continue
        if kind == "ENDBLK":
            break
        if kind == "POLYLINE":
            layer = tags.get(8)
            if layer in ("14", "1"):
                if layer in points or tags.get(70) != "1":
                    raise ValueError("expected one closed contour on each ASTM layer")
                points[layer] = []
        elif kind == "SEQEND":
            layer = None
        elif kind == "VERTEX" and layer in points:
            if float(tags.get(42, "0")) != 0:
                raise ValueError("curved DXF segment requires separate handling")
            points[layer].append((float(tags[10]), float(tags[20])))
    out = {}
    for layer in ("14", "1"):
        contour = points[layer]
        floor = min(y for _, y in contour)
        edges = [abs(a[0] - b[0]) for a, b in zip(contour, contour[1:] + contour[:1])
                 if abs(a[1] - floor) <= 1e-8 and abs(b[1] - floor) <= 1e-8]
        if len(edges) != 1:
            raise ValueError("expected one horizontal cuff edge at contour minimum")
        out[layer] = {"cuff_bottom_y_mm": floor, "cuff_edge_mm": edges[0]}
    return {"input_sha256": sha256_file(path), "unit": "mm", "sleeve_M_by_layer": out}


def check_astm_net_priority(docs: dict[str, Any], ground: dict[str, Any]) -> dict[str, Any]:
    layers = ground["sleeve_M_by_layer"]
    net = layers["14"]["cuff_edge_mm"]
    cut = layers["1"]["cuff_edge_mm"]
    evidence = []
    mismatched_shas = []
    net_pointers = {
        "/flat_mm", "/measurement/flat_mm",
        "/sleeve_detailed_geometry/cuff_flat_net_width_mm",
        "/cuff_geometry_comparison/cuff_flat_net_width_mm",
        "/stretch_comparison/non_stretch/flat_mm",
        "/stretch_comparison/low_stretch/flat_mm",
    }
    for fname, doc in docs.items():
        for key, val, pointer in _iter_fields(doc):
            if key in {"input_sha256", "source_dxf_sha256"} and val != ground["input_sha256"]:
                mismatched_shas.append({"file": fname, "pointer": pointer, "value": val})
            if type(val) in (int, float) and pointer in net_pointers:
                evidence.append({
                    "file": fname,
                    "pointer": pointer,
                    "net_mm": val,
                    "net_match": abs(val - net) <= 0.05,
                    "cut_substituted": abs(val - cut) <= 0.05,
                })
    if not evidence:
        status = "FAIL"
    else:
        status = "PASS" if (all(e["net_match"] and not e["cut_substituted"] for e in evidence) and not mismatched_shas) else "FAIL"
    return {
        "status": status,
        "net_layer": "14",
        "cut_layer": "1",
        "net_mm": round(net, 4),
        "cut_mm": round(cut, 4),
        "evidence_count": len(evidence),
        "mismatched_input_hashes": mismatched_shas,
    }


def _read_glb_meshes(path: Path) -> dict[str, tuple[list[tuple[float, float, float]], list[tuple[int, int, int]]]]:
    data = path.read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data)
    if (magic, version, length) != (b"glTF", 2, len(data)):
        raise ValueError("invalid GLB v2 header")
    json_size, json_kind = struct.unpack_from("<I4s", data, 12)
    bin_size, bin_kind = struct.unpack_from("<I4s", data, 20 + json_size)
    if json_kind != b"JSON" or bin_kind != b"BIN\x00" or 28 + json_size + bin_size != len(data):
        raise ValueError("expected one JSON and one BIN chunk")
    doc = json.loads(data[20:20 + json_size])
    binary = memoryview(data)[28 + json_size:]
    node_ids: list[int] = []

    def walk(idx: int) -> None:
        node = doc["nodes"][idx]
        if any(k in node for k in ("matrix", "translation", "rotation", "scale", "skin", "weights")):
            raise ValueError("expected static GLB nodes with identity transforms")
        if "mesh" in node:
            node_ids.append(idx)
        for ch in node.get("children", []):
            walk(ch)

    for idx in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        walk(idx)

    comp_fmt = {5121: ("B", 1), 5123: ("H", 2), 5125: ("I", 4), 5126: ("f", 4)}

    def read_acc(idx: int, expect_type: str, comps: int):
        acc = doc["accessors"][idx]
        view = doc["bufferViews"][acc["bufferView"]]
        if acc["type"] != expect_type or acc.get("sparse") or acc.get("normalized") or view.get("buffer", 0) != 0:
            raise ValueError("unsupported glTF accessor")
        fmt_ch, item_sz = comp_fmt[acc["componentType"]]
        base = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        stride = view.get("byteStride", item_sz * comps)
        count = acc["count"]
        if count < 1 or acc.get("byteOffset", 0) + (count - 1) * stride + item_sz * comps > view["byteLength"]:
            raise ValueError("accessor exceeds bufferView bounds")
        unpacker = struct.Struct("<" + fmt_ch * comps)
        return [unpacker.unpack_from(binary, base + k * stride) for k in range(count)]

    meshes = {}
    for idx in node_ids:
        node = doc["nodes"][idx]
        verts: list[tuple[float, float, float]] = []
        faces: list[tuple[int, int, int]] = []
        offset = 0
        for prim in doc["meshes"][node["mesh"]]["primitives"]:
            if prim.get("mode", 4) != 4 or prim.get("targets") or prim.get("extensions"):
                raise ValueError("expected indexed triangles")
            v = read_acc(prim["attributes"]["POSITION"], "VEC3", 3)
            flat_f = [x[0] for x in read_acc(prim["indices"], "SCALAR", 1)]
            if len(flat_f) % 3 or (flat_f and max(flat_f) >= len(v)):
                raise ValueError("invalid triangle indices")
            for p in v:
                if not all(math.isfinite(c) for c in p):
                    raise ValueError("non-finite vertex position")
            verts.extend(v)
            for k in range(0, len(flat_f), 3):
                faces.append((flat_f[k] + offset, flat_f[k + 1] + offset, flat_f[k + 2] + offset))
            offset += len(v)
        name = node["name"]
        if name in meshes:
            raise ValueError(f"duplicate mesh node: {name}")
        meshes[name] = (verts, faces)
    return meshes


def segment_triangle_counts(avatar, cloth) -> dict[str, int]:
    """Count unique cloth mesh edges crossing avatar triangles via Moller-Trumbore."""
    if np is not None:
        return _segment_triangle_counts_np(avatar, cloth)
    return _segment_triangle_counts_py(avatar, cloth)


def _segment_triangle_counts_np(avatar, cloth) -> dict[str, int]:
    av_pts = np.asarray(avatar[0], dtype=np.float64)
    av_faces = np.asarray(avatar[1], dtype=np.int64)
    cl_pts = np.asarray(cloth[0], dtype=np.float64)
    cl_faces = np.asarray(cloth[1], dtype=np.int64)
    tris = av_pts[av_faces]
    tri_min, tri_max = tris.min(axis=1), tris.max(axis=1)
    t0 = tris[:, 0]
    e1, e2 = tris[:, 1] - t0, tris[:, 2] - t0
    edges = np.sort(np.concatenate((cl_faces[:, [0, 1]], cl_faces[:, [1, 2]], cl_faces[:, [2, 0]])), axis=1)
    edges = np.unique(edges, axis=0)
    eps = 1e-9
    span = float(np.ptp(av_pts, axis=0).max())
    if span <= 0 or not len(edges):
        raise ValueError("degenerate avatar or empty cloth mesh")
    de = eps * span
    pairs_n = 0
    crossing_edges = 0
    hit_tris: set[int] = set()
    for start, end in cl_pts[edges]:
        cand = np.flatnonzero(((tri_max >= np.minimum(start, end) - de) & (tri_min <= np.maximum(start, end) + de)).all(axis=1))
        if not len(cand):
            continue
        d = end - start
        p = np.cross(d, e2[cand])
        det = np.einsum("ij,ij->i", e1[cand], p)
        valid = np.abs(det) > eps * np.linalg.norm(d) * np.linalg.norm(e1[cand], axis=1) * np.linalg.norm(e2[cand], axis=1)
        cand, p, det = cand[valid], p[valid], det[valid]
        if not len(cand):
            continue
        s = start - t0[cand]
        u = np.einsum("ij,ij->i", s, p) / det
        q = np.cross(s, e1[cand])
        v = (q @ d) / det
        t = np.einsum("ij,ij->i", e2[cand], q) / det
        hits = cand[(u >= -eps) & (v >= -eps) & (u + v <= 1.0 + eps) & (t > eps) & (t < 1.0 - eps)]
        if len(hits):
            pairs_n += int(len(hits))
            crossing_edges += 1
            hit_tris.update(hits.tolist())
    return {
        "edge_triangle_pairs": pairs_n,
        "crossing_cloth_edges": crossing_edges,
        "intersected_avatar_triangles": len(hit_tris),
        "cloth_edges": int(len(edges)),
        "avatar_triangles": int(len(av_faces)),
        "cloth_triangles": int(len(cl_faces)),
    }


def _segment_triangle_counts_py(avatar, cloth) -> dict[str, int]:
    av_pts, av_faces = avatar
    cl_pts, cl_faces = cloth
    eps = 1e-9
    xs = [p[0] for p in av_pts]; ys = [p[1] for p in av_pts]; zs = [p[2] for p in av_pts]
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    edges = sorted({(min(a, b), max(a, b)) for f in cl_faces for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))})
    if span <= 0 or not edges:
        raise ValueError("degenerate avatar or empty cloth mesh")
    de = eps * span
    tris = []
    for idx, (i0, i1, i2) in enumerate(av_faces):
        p0, p1, p2 = av_pts[i0], av_pts[i1], av_pts[i2]
        e1 = (p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
        e2 = (p2[0] - p0[0], p2[1] - p0[1], p2[2] - p0[2])
        n1 = math.sqrt(e1[0]**2 + e1[1]**2 + e1[2]**2)
        n2 = math.sqrt(e2[0]**2 + e2[1]**2 + e2[2]**2)
        bmin = (min(p0[0], p1[0], p2[0]) - de, min(p0[1], p1[1], p2[1]) - de, min(p0[2], p1[2], p2[2]) - de)
        bmax = (max(p0[0], p1[0], p2[0]) + de, max(p0[1], p1[1], p2[1]) + de, max(p0[2], p1[2], p2[2]) + de)
        tris.append((idx, p0, e1, e2, n1 * n2, bmin, bmax))
    pairs_n = 0
    crossing_edges = 0
    hit_tris: set[int] = set()
    for u_i, v_i in edges:
        a, b = cl_pts[u_i], cl_pts[v_i]
        d = (b[0] - a[0], b[1] - a[1], b[2] - a[2])
        nd = math.sqrt(d[0]**2 + d[1]**2 + d[2]**2)
        emin = (min(a[0], b[0]), min(a[1], b[1]), min(a[2], b[2]))
        emax = (max(a[0], b[0]), max(a[1], b[1]), max(a[2], b[2]))
        edge_hit = False
        for idx, p0, e1, e2, n12, bmin, bmax in tris:
            if bmax[0] < emin[0] or bmin[0] > emax[0] or bmax[1] < emin[1] or bmin[1] > emax[1] or bmax[2] < emin[2] or bmin[2] > emax[2]:
                continue
            px = d[1] * e2[2] - d[2] * e2[1]
            py = d[2] * e2[0] - d[0] * e2[2]
            pz = d[0] * e2[1] - d[1] * e2[0]
            det = e1[0] * px + e1[1] * py + e1[2] * pz
            if abs(det) <= eps * nd * n12:
                continue
            inv = 1.0 / det
            sx, sy, sz = a[0] - p0[0], a[1] - p0[1], a[2] - p0[2]
            u = (sx * px + sy * py + sz * pz) * inv
            if u < -eps or u > 1.0 + eps:
                continue
            qx = sy * e1[2] - sz * e1[1]
            qy = sz * e1[0] - sx * e1[2]
            qz = sx * e1[1] - sy * e1[0]
            v = (d[0] * qx + d[1] * qy + d[2] * qz) * inv
            if v < -eps or u + v > 1.0 + eps:
                continue
            t = (e2[0] * qx + e2[1] * qy + e2[2] * qz) * inv
            if eps < t < 1.0 - eps:
                pairs_n += 1
                edge_hit = True
                hit_tris.add(idx)
        if edge_hit:
            crossing_edges += 1
    return {
        "edge_triangle_pairs": pairs_n,
        "crossing_cloth_edges": crossing_edges,
        "intersected_avatar_triangles": len(hit_tris),
        "cloth_edges": len(edges),
        "avatar_triangles": len(av_faces),
        "cloth_triangles": len(cl_faces),
    }


def kernel_selfcheck() -> dict[str, Any]:
    avatar = ([(0.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)], [(0, 1, 2)])
    hit = segment_triangle_counts(avatar, ([(0.2, 0.2, -1.0), (0.2, 0.2, 1.0), (2.0, 2.0, 1.0)], [(0, 1, 2)]))
    miss = segment_triangle_counts(avatar, ([(3.2, 3.2, -1.0), (3.2, 3.2, 1.0), (5.0, 5.0, 1.0)], [(0, 1, 2)]))
    rev = segment_triangle_counts(avatar, ([(0.2, 0.2, -1.0), (0.2, 0.2, 1.0), (2.0, 2.0, 1.0)], [(2, 1, 0)]))
    endpt = segment_triangle_counts(avatar, ([(0.2, 0.2, 0.0), (0.2, 0.2, 1.0), (2.0, 2.0, 1.0)], [(0, 1, 2)]))
    got = [r["crossing_cloth_edges"] for r in (hit, miss, rev, endpt)]
    if got != [1, 0, 1, 0]:
        raise RuntimeError(f"Moller-Trumbore kernel self-check failed: got {got}")
    return {"passed": True, "backend": "numpy" if np is not None else "pure_python", "checks": got}


def check_glb_file(path: Path, root: Path) -> dict[str, Any]:
    row: dict[str, Any] = {"file": str(path.relative_to(root)), "sha256": sha256_file(path)}
    try:
        meshes = _read_glb_meshes(path)
        avatars = [n for n in meshes if "mannequin" in n.lower()]
        garments = [n for n in meshes if n not in avatars]
        if not avatars or len(avatars) != len(garments):
            raise ValueError("missing garment/mannequin pair")
        pairs = []
        for g in garments:
            exp = g.replace("garment_", "mannequin_", 1)
            av = avatars[0] if len(avatars) == 1 else (exp if exp in avatars else None)
            if av is None:
                raise ValueError(f"unmatched avatar for {g}")
            pairs.append({"garment": g, "avatar": av, **segment_triangle_counts(meshes[av], meshes[g])})
        row.update(pairs=pairs, status="PASS" if all(p["crossing_cloth_edges"] == 0 for p in pairs) else "FAIL")
    except (ValueError, KeyError, TypeError, struct.error, IndexError) as exc:
        row.update(status="UNVERIFIED", error=str(exc))
    return row


def grade_boat_e2e_report(report_path: Path) -> dict[str, Any]:
    """Grade Eval-5 (`eval-5-boat-e2e-verify`) from a real Boat.dev machine run report."""
    doc = json.loads(report_path.read_text(encoding="utf-8"), parse_constant=_reject_json_constant)
    checks = {
        "linux_boat_cli": doc.get("linux_vm", {}).get("status") == "PASS",
        "strict_audit_present": doc.get("strict_audit", {}).get("status") in ("PASS", "COMPLETED"),
        "playwright_web": doc.get("playwright_web", {}).get("status") == "PASS",
        "clo3d_import": doc.get("clo3d_vm", {}).get("status") in ("PASS", "SKIPPED"),
        "boat_cleanup_zero": doc.get("cleanup", {}).get("remaining_sandboxes") == 0,
    }
    passed = sum(1 for v in checks.values() if v)
    return {
        "contract": "check_garment.strict_eval5.v1",
        "report_path": str(report_path),
        "status": "PASS" if all(checks.values()) else "FAIL",
        "passed": passed,
        "total": len(checks),
        "checks": checks,
    }


def grade_iteration(iter_dir: Path, dxf_ground_truth: Path | None = None) -> dict[str, Any]:
    selfcheck = kernel_selfcheck()
    ground = cuff_ground_truth_dxf(dxf_ground_truth) if (dxf_ground_truth and dxf_ground_truth.is_file()) else None
    runs: dict[str, Any] = {}
    compare = {"with_skill": {"passed_gates": 0, "total_gates": 0, "wall_seconds": []},
               "without_skill": {"passed_gates": 0, "total_gates": 0, "wall_seconds": []}}

    for eval_dir in sorted(iter_dir.glob("eval-*")):
        if not eval_dir.is_dir():
            continue
        for cfg in ("with_skill", "without_skill"):
            out_dir = eval_dir / cfg / "outputs"
            if not out_dir.is_dir():
                continue
            docs: dict[str, Any] = {}
            parse_errors: list[dict[str, str]] = []
            for jf in sorted(out_dir.rglob("*.json")):
                rel = str(jf.relative_to(out_dir))
                try:
                    docs[rel] = json.loads(jf.read_text(encoding="utf-8"), parse_constant=_reject_json_constant)
                except (ValueError, UnicodeDecodeError) as exc:
                    parse_errors.append({"file": rel, "error": str(exc)})
            fit_res = check_fit_json(docs, parse_errors)
            svg_rows = [check_svg_1to1(p, out_dir) for p in sorted(out_dir.rglob("*.svg"))]
            pat_svgs = [r for r in svg_rows if r["pattern_or_reference"]]
            svg_status = ("PASS" if all(r["status"] == "PASS" for r in pat_svgs) else "FAIL") if pat_svgs else "N/A"
            dxf_res = inspect_dxf_loops(out_dir)
            dxf_status = "PASS" if (dxf_res["total_loops"] == 0 or (dxf_res["valid_closed_loops"] >= 1 and dxf_res["total_self_intersections"] == 0)) else "FAIL"
            astm_res = check_astm_net_priority(docs, ground) if (eval_dir.name.startswith("eval-3-") and ground) else {"status": "N/A"}
            if eval_dir.name.startswith("eval-4-"):
                glb_rows = [check_glb_file(p, out_dir) for p in sorted(out_dir.rglob("*.glb"))]
                glb_status = "FAIL" if any(r["status"] == "FAIL" for r in glb_rows) else ("PASS" if len(glb_rows) >= 2 and all(r["status"] == "PASS" for r in glb_rows) else "UNVERIFIED")
            else:
                glb_rows, glb_status = [], "N/A"

            gate_map = {
                "fit_json": fit_res["status"],
                "dxf_closure": dxf_status,
                "svg_1to1": svg_status,
                "astm_l14_net": astm_res["status"],
                "glb_zero_penetration": glb_status,
            }
            active_gates = {k: v for k, v in gate_map.items() if v != "N/A"}
            passed_n = sum(1 for v in active_gates.values() if v == "PASS")
            total_n = len(active_gates)
            compare[cfg]["passed_gates"] += passed_n
            compare[cfg]["total_gates"] += total_n

            timing_path = eval_dir / cfg / "timing.json"
            wall_s = None
            if timing_path.is_file():
                tdata = json.loads(timing_path.read_text(encoding="utf-8"))
                wall_s = tdata.get("total_duration_seconds")
                if isinstance(wall_s, (int, float)):
                    compare[cfg]["wall_seconds"].append(float(wall_s))

            runs[f"{eval_dir.name}/{cfg}"] = {
                "passed_gates": passed_n,
                "total_gates": total_n,
                "pass_rate": round(passed_n / total_n, 4) if total_n else 0.0,
                "wall_seconds": wall_s,
                "gates": gate_map,
                "fit_json": fit_res,
                "dxf_loops": dxf_res,
                "svg_files": svg_rows,
                "astm_l14_net": astm_res,
                "glb_files": glb_rows,
            }

    summary = {}
    for cfg, acc in compare.items():
        ws = acc["wall_seconds"]
        summary[cfg] = {
            "passed_gates": acc["passed_gates"],
            "total_gates": acc["total_gates"],
            "strict_pass_rate": round(acc["passed_gates"] / acc["total_gates"], 4) if acc["total_gates"] else 0.0,
            "mean_wall_seconds": round(sum(ws) / len(ws), 2) if ws else None,
        }
    if summary["with_skill"]["mean_wall_seconds"] and summary["without_skill"]["mean_wall_seconds"]:
        summary["speedup_ratio"] = round(summary["without_skill"]["mean_wall_seconds"] / summary["with_skill"]["mean_wall_seconds"], 2)
    summary["strict_pass_rate_delta"] = round(summary["with_skill"]["strict_pass_rate"] - summary["without_skill"]["strict_pass_rate"], 4)

    return {
        "contract": "check_garment.strict_grader.v1",
        "kernel_selfcheck": selfcheck,
        "dxf_ground_truth": ground,
        "comparison_summary": summary,
        "runs": runs,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hardened deterministic grader for lite-3d-pattern-checker.")
    parser.add_argument("--selfcheck", action="store_true", help="Run synthetic Moller-Trumbore self-check and exit")
    parser.add_argument("--iteration-dir", type=Path, help="Iteration workspace directory containing eval-1..4")
    parser.add_argument("--dxf", type=Path, help="Ground-truth factory DXF for Eval-3 ASTM Layer 14 check")
    parser.add_argument("--boat-report", type=Path, help="Eval-5 boat_e2e_report.json to grade")
    parser.add_argument("--out", type=Path, help="Optional JSON output report path")
    args = parser.parse_args(argv)

    if args.selfcheck:
        res = kernel_selfcheck()
        print(json.dumps(res, ensure_ascii=False))
        return 0
    if args.boat_report:
        res = grade_boat_e2e_report(args.boat_report)
        text = json.dumps(res, ensure_ascii=False, indent=2) + "\n"
        if args.out:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(text, encoding="utf-8")
        print(text, end="")
        return 0 if res["status"] == "PASS" else 1
    if not args.iteration_dir:
        parser.error("Provide --iteration-dir, --boat-report, or --selfcheck")

    res = grade_iteration(args.iteration_dir, args.dxf)
    text = json.dumps(res, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    print(json.dumps(res["comparison_summary"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
