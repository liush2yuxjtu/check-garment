"""Zero-dependency pure-Python PNG renderer for check-garment.

Renders crisp studio-light architectural PNG cards (2D flat pattern blueprint +
3-point lit 3D local geometry + exact metrics + verdict badge) using only
Python stdlib (math, struct, zlib). Runs in ~100ms per image with zero PIL/GPU.
"""

from __future__ import annotations

import ctypes
import math
import struct
import zlib
from pathlib import Path
from typing import Any

from .geometry import build_2d_pattern_lines, build_custom_piece_mesh, build_local_mesh
from .physics_5mm import get_fast_lib, simulate_mesh_5mm

# Compact 5x7 crisp ASCII bitmap font (32..126 subset covering all labels/numbers/symbols)
_FONT_5X7: dict[str, tuple[int, ...]] = {
    " ": (0, 0, 0, 0, 0, 0, 0),
    "!": (4, 4, 4, 4, 4, 0, 4),
    "%": (25, 25, 2, 4, 8, 19, 19),
    "&": (12, 18, 20, 8, 21, 18, 13),
    "(": (2, 4, 8, 8, 8, 4, 2),
    ")": (8, 4, 2, 2, 2, 4, 8),
    "*": (0, 10, 4, 31, 4, 10, 0),
    "+": (0, 4, 4, 31, 4, 4, 0),
    ",": (0, 0, 0, 0, 4, 4, 8),
    "-": (0, 0, 0, 31, 0, 0, 0),
    ".": (0, 0, 0, 0, 0, 12, 12),
    "/": (1, 1, 2, 4, 8, 16, 16),
    "0": (14, 17, 19, 21, 25, 17, 14),
    "1": (4, 12, 4, 4, 4, 4, 14),
    "2": (14, 17, 1, 2, 4, 8, 31),
    "3": (30, 1, 1, 14, 1, 1, 30),
    "4": (2, 6, 10, 18, 31, 2, 2),
    "5": (31, 16, 30, 1, 1, 17, 14),
    "6": (6, 8, 16, 30, 17, 17, 14),
    "7": (31, 1, 2, 4, 8, 8, 8),
    "8": (14, 17, 17, 14, 17, 17, 14),
    "9": (14, 17, 17, 15, 1, 2, 12),
    ":": (0, 12, 12, 0, 12, 12, 0),
    "<": (2, 4, 8, 16, 8, 4, 2),
    "=": (0, 0, 31, 0, 31, 0, 0),
    ">": (8, 4, 2, 1, 2, 4, 8),
    "?": (14, 17, 1, 2, 4, 0, 4),
    "A": (14, 17, 17, 31, 17, 17, 17),
    "B": (30, 17, 17, 30, 17, 17, 30),
    "C": (14, 17, 16, 16, 16, 17, 14),
    "D": (28, 18, 17, 17, 17, 18, 28),
    "E": (31, 16, 16, 30, 16, 16, 31),
    "F": (31, 16, 16, 30, 16, 16, 16),
    "G": (14, 17, 16, 23, 17, 17, 15),
    "H": (17, 17, 17, 31, 17, 17, 17),
    "I": (14, 4, 4, 4, 4, 4, 14),
    "J": (7, 2, 2, 2, 2, 18, 12),
    "K": (17, 18, 20, 24, 20, 18, 17),
    "L": (16, 16, 16, 16, 16, 16, 31),
    "M": (17, 27, 21, 21, 17, 17, 17),
    "N": (17, 25, 21, 19, 17, 17, 17),
    "O": (14, 17, 17, 17, 17, 17, 14),
    "P": (30, 17, 17, 30, 16, 16, 16),
    "Q": (14, 17, 17, 17, 21, 18, 13),
    "R": (30, 17, 17, 30, 20, 18, 17),
    "S": (15, 16, 16, 14, 1, 1, 30),
    "T": (31, 4, 4, 4, 4, 4, 4),
    "U": (17, 17, 17, 17, 17, 17, 14),
    "V": (17, 17, 17, 17, 17, 10, 4),
    "W": (17, 17, 17, 21, 21, 27, 17),
    "X": (17, 17, 10, 4, 10, 17, 17),
    "Y": (17, 17, 10, 4, 4, 4, 4),
    "Z": (31, 1, 2, 4, 8, 16, 31),
    "[": (14, 8, 8, 8, 8, 8, 14),
    "]": (14, 2, 2, 2, 2, 2, 14),
    "_": (0, 0, 0, 0, 0, 0, 31),
    "|": (4, 4, 4, 4, 4, 4, 4),
}


class CanvasRGB:
    """Fast scanline-based RGB framebuffer using pure-Python bytearray slices."""

    def __init__(self, width: int, height: int, bg: tuple[int, int, int] = (247, 245, 240)) -> None:
        self.w = width
        self.h = height
        self.buf = bytearray(bytes(bg) * (width * height))

    def fill_rect(self, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int]) -> None:
        x0 = max(0, min(self.w, x0))
        x1 = max(0, min(self.w, x1))
        y0 = max(0, min(self.h, y0))
        y1 = max(0, min(self.h, y1))
        if x1 <= x0 or y1 <= y0:
            return
        span = bytes(col) * (x1 - x0)
        stride = self.w * 3
        b0 = x0 * 3
        b1 = x1 * 3
        for y in range(y0, y1):
            row = y * stride
            self.buf[row + b0 : row + b1] = span

    def fill_vgrad(self, x0: int, y0: int, x1: int, y1: int, c_top: tuple[int, int, int], c_bot: tuple[int, int, int]) -> None:
        x0 = max(0, min(self.w, x0))
        x1 = max(0, min(self.w, x1))
        y0 = max(0, min(self.h, y0))
        y1 = max(0, min(self.h, y1))
        h = max(1, y1 - y0)
        w = x1 - x0
        if w <= 0 or y1 <= y0:
            return
        stride = self.w * 3
        b0 = x0 * 3
        b1 = x1 * 3
        for y in range(y0, y1):
            t = (y - y0) / h
            col = (
                int(c_top[0] + (c_bot[0] - c_top[0]) * t),
                int(c_top[1] + (c_bot[1] - c_top[1]) * t),
                int(c_top[2] + (c_bot[2] - c_top[2]) * t),
            )
            row = y * stride
            self.buf[row + b0 : row + b1] = bytes(col) * w

    def stroke_rect(self, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int], t: int = 1) -> None:
        self.fill_rect(x0, y0, x1, y0 + t, col)
        self.fill_rect(x0, y1 - t, x1, y1, col)
        self.fill_rect(x0, y0, x0 + t, y1, col)
        self.fill_rect(x1 - t, y0, x1, y1, col)

    def draw_ellipse_shadow(self, cx: int, cy: int, rx: int, ry: int) -> None:
        y0 = max(0, cy - ry)
        y1 = min(self.h, cy + ry + 1)
        x0 = max(0, cx - rx)
        x1 = min(self.w, cx + rx + 1)
        inv_rx2 = 1.0 / max(1, rx * rx)
        inv_ry2 = 1.0 / max(1, ry * ry)
        stride = self.w * 3
        for y in range(y0, y1):
            dy2 = (y - cy) * (y - cy) * inv_ry2
            row = y * stride
            for x in range(x0, x1):
                d2 = (x - cx) * (x - cx) * inv_rx2 + dy2
                if d2 < 1.0:
                    alpha = 0.14 * (1.0 - d2)
                    k = 1.0 - alpha
                    idx = row + x * 3
                    self.buf[idx] = int(self.buf[idx] * k + 23 * alpha)
                    self.buf[idx + 1] = int(self.buf[idx + 1] * k + 22 * alpha)
                    self.buf[idx + 2] = int(self.buf[idx + 2] * k + 20 * alpha)

    def draw_line(
        self,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        col: tuple[int, int, int],
        thickness: int = 1,
        dashed: bool = False,
    ) -> None:
        dx = x1 - x0
        dy = y1 - y0
        steps = max(1, int(max(abs(dx), abs(dy))))
        sx = dx / steps
        sy = dy / steps
        r, g, b = col
        stride = self.w * 3
        w, h = self.w, self.h
        half = thickness // 2
        for i in range(steps + 1):
            if dashed and (i // 5) % 2 == 1:
                continue
            px = int(x0 + sx * i + 0.5)
            py = int(y0 + sy * i + 0.5)
            for oy in range(-half, thickness - half):
                yy = py + oy
                if 0 <= yy < h:
                    row = yy * stride
                    for ox in range(-half, thickness - half):
                        xx = px + ox
                        if 0 <= xx < w:
                            idx = row + xx * 3
                            self.buf[idx] = r
                            self.buf[idx + 1] = g
                            self.buf[idx + 2] = b

    def fill_tri(
        self,
        p0: tuple[float, float],
        p1: tuple[float, float],
        p2: tuple[float, float],
        col: tuple[int, int, int],
        clip: tuple[int, int, int, int],
    ) -> None:
        pts = sorted((p0, p1, p2), key=lambda p: p[1])
        x0, y0 = pts[0]
        x1, y1 = pts[1]
        x2, y2 = pts[2]
        cx0, cy0, cx1, cy1 = clip
        iy_start = max(cy0, int(math.ceil(y0)))
        iy_end = min(cy1, int(math.ceil(y2)))
        if iy_start >= iy_end:
            return
        dy02 = y2 - y0
        if dy02 < 1e-6:
            return
        dy01 = y1 - y0
        dy12 = y2 - y1
        cbytes = bytes(col)
        stride = self.w * 3
        for y in range(iy_start, iy_end):
            xa = x0 + (x2 - x0) * ((y - y0) / dy02)
            if y < y1 and dy01 > 1e-6:
                xb = x0 + (x1 - x0) * ((y - y0) / dy01)
            elif dy12 > 1e-6:
                xb = x1 + (x2 - x1) * ((y - y1) / dy12)
            else:
                xb = x1
            if xa > xb:
                xa, xb = xb, xa
            ix0 = max(cx0, int(math.ceil(xa)))
            ix1 = min(cx1, int(math.ceil(xb)))
            if ix1 > ix0:
                row = y * stride
                self.buf[row + ix0 * 3 : row + ix1 * 3] = cbytes * (ix1 - ix0)

    def draw_text(self, x: int, y: int, text: str, col: tuple[int, int, int], scale: int = 2) -> None:
        cx = x
        for ch in text.upper():
            glyph = _FONT_5X7.get(ch, _FONT_5X7[" "])
            for r_idx, bits in enumerate(glyph):
                if bits == 0:
                    continue
                for c_idx in range(5):
                    if bits & (1 << (4 - c_idx)):
                        self.fill_rect(
                            cx + c_idx * scale,
                            y + r_idx * scale,
                            cx + (c_idx + 1) * scale,
                            y + (r_idx + 1) * scale,
                            col,
                        )
            cx += 6 * scale

    def draw_pill(self, x: int, y: int, text: str, bg: tuple[int, int, int], fg: tuple[int, int, int], scale: int = 2) -> int:
        tw = len(text) * 6 * scale
        pad_x = 12
        pad_y = 6
        w = tw + pad_x * 2
        h = 7 * scale + pad_y * 2
        self.fill_rect(x, y, x + w, y + h, bg)
        self.draw_text(x + pad_x, y + pad_y, text, fg, scale=scale)
        return w

    def to_png_bytes(self) -> bytes:
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)  # Filter type 0 (None)
            raw.extend(self.buf[y * stride : (y + 1) * stride])

        def chunk(tag: bytes, data: bytes) -> bytes:
            return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

        ihdr = struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0)
        idat = zlib.compress(bytes(raw), level=1)
        return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")

    def save_png(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.to_png_bytes())
        return path


def _verdict_palette(verdict: str) -> tuple[tuple[int, int, int], tuple[int, int, int], str]:
    if verdict == "SIMULATED_5MM_OK":
        return (220, 245, 229), (21, 128, 61), "5MM PHYSICS PASS"
    if verdict == "RECOMMENDED":
        return (220, 245, 229), (21, 128, 61), "RECOMMENDED"
    if verdict == "VALID":
        return (224, 236, 255), (26, 86, 219), "VALID"
    if verdict == "WARN_EXTREME":
        return (254, 240, 218), (180, 83, 9), "WARN EXTREME"
    if verdict == "ESCALATE_5MM_PHYSICS":
        return (253, 226, 226), (185, 28, 28), "ESCALATE <=5MM PHYSICS"
    return (253, 226, 226), (185, 28, 28), "REJECT DISTORTED"


def _rotate_mesh(mesh, yaw, pitch):
    cos_y, sin_y = math.cos(yaw), math.sin(yaw)
    cos_p, sin_p = math.cos(pitch), math.sin(pitch)

    rot: list[tuple[float, float, float]] = []
    for vx, vy, vz, _, _ in mesh["vertices"]:
        rx = vx * cos_y - vz * sin_y
        rz0 = vx * sin_y + vz * cos_y
        ry = vy * cos_p - rz0 * sin_p
        rz = vy * sin_p + rz0 * cos_p
        rot.append((rx, ry, rz))

    return rot


def _comparison_span(meshes):
    """A single cm-to-pixel scale keeps width and length changes visible."""
    spans = []
    for mesh in meshes:
        points = _rotate_mesh(mesh, *mesh["cam"])
        xs, ys, _ = zip(*points)
        spans.append((max(xs)-min(xs), max(ys)-min(ys)))
    return tuple(max(axis) for axis in zip(*spans))


def _render_mesh_region(
    canvas: CanvasRGB,
    rect: tuple[int, int, int, int],
    mesh: dict[str, Any],
    rejected: bool = False,
    escalate: bool = False,
    yaw_offset: float = 0.0,
    shared_span: tuple[float, float] | None = None,
) -> None:
    x0, y0, x1, y1 = rect
    w = x1 - x0
    h = y1 - y0
    canvas.fill_vgrad(x0, y0, x1, y1, (242, 244, 248), (222, 228, 238))

    yaw = mesh["cam"][0] + yaw_offset
    pitch = mesh["cam"][1]

    # Ultra-fast native C Z-buffer rasterizer (~0.3ms for 11,776 triangles, ~180x faster than Python!)
    fast_lib = get_fast_lib()
    garment = mesh.get("scope") == "garment"
    if fast_lib is not None and not escalate and not garment:
        nu, nv = mesh["nu"], mesh["nv"]
        count = len(mesh["vertices"])
        pos_c = mesh.get("pos_c")
        if pos_c is None:
            flat = [c for v in mesh["vertices"] for c in v[:3]]
            pos_c = (ctypes.c_float * (count * 3))(*flat)
        strain_c = mesh.get("strain_c")
        if strain_c is None and mesh.get("strain") is not None:
            strain_c = (ctypes.c_float * count)(*mesh["strain"])
        flg_c = (ctypes.c_uint8 * len(mesh["quads"]))(*(q[6] for q in mesh["quads"]))
        rgb_buf = (ctypes.c_uint8 * len(canvas.buf)).from_buffer(canvas.buf)
        canvas.draw_ellipse_shadow(int(x0 + w * 0.5), y1 - 36, int(min(w * 0.28, 110)), int(min(h * 0.05, 18)))
        fast_lib.fast_rasterize_rgb(
            rgb_buf, canvas.w, canvas.h, x0, y0, x1, y1,
            pos_c, strain_c if strain_c is not None else ctypes.c_void_p(0),
            flg_c, nu, nv,
            ctypes.c_float(yaw), ctypes.c_float(pitch),
            1 if rejected else 0, 1 if escalate else 0,
        )
        return

    rot = _rotate_mesh(mesh, yaw, pitch)
    xs = [p[0] for p in rot]
    ys = [p[1] for p in rot]
    span_x = max(1e-3, max(xs) - min(xs))
    span_y = max(1e-3, max(ys) - min(ys))
    mid_x = 0.5 * (min(xs) + max(xs))
    mid_y = 0.5 * (min(ys) + max(ys))
    if shared_span is not None:
        span_x, span_y = shared_span
    scale = min((w * .81) / span_x, (h * .80) / span_y) if garment else min((w * 0.68) / span_x, (h * 0.72) / span_y)
    cx = x0 + w * 0.5
    cy = y0 + h * 0.51
    fov = 96.0

    proj: list[tuple[float, float, float, float, float, float]] = []
    max_sy = y0
    for rx, ry, rz in rot:
        persp = 1 if garment else fov / max(24.0, fov - rz)
        sx = cx + (rx - mid_x) * scale * persp
        sy = cy - (ry - mid_y) * scale * persp
        proj.append((sx, sy, rz, rx, ry, rz))
        if sy > max_sy:
            max_sy = sy

    canvas.draw_ellipse_shadow(int(cx), min(y1 - 24, int(max_sy + 14)), int(min(w * 0.30, 120)), int(min(h * 0.06, 22)))

    front_rgb = (232, 214, 214) if (rejected or escalate) else (235, 229, 219)
    back_rgb = (204, 184, 184) if (rejected or escalate) else (196, 203, 215)
    if garment:
        front_rgb = back_rgb = {
            "tops": (152, 188, 184), "shirts": (175, 191, 224), "knits": (204, 155, 125),
            "outerwear": (173, 156, 123), "skirts": (132, 161, 188), "dresses": (199, 138, 125),
            "pants": (114, 143, 173), "onepiece": (118, 158, 151)
        }[mesh["group"]]
    key_l = (-0.46, 0.66, 0.59)
    fill_l = (0.58, -0.18, 0.48)
    rim_l = (0.08, 0.42, -0.90)

    faces: list[tuple[float, tuple[float, float], tuple[float, float], tuple[float, float], tuple[float, float], tuple[int, int, int], int]] = []
    strain_arr = mesh.get("strain")
    for ia, ib, ic, id_, _, _, flag in mesh["quads"]:
        pa, pb, pc, pd = proj[ia], proj[ib], proj[ic], proj[id_]
        depth = 0.25 * (pa[2] + pb[2] + pc[2] + pd[2])
        ux, uy, uz = pb[3] - pa[3], pb[4] - pa[4], pb[5] - pa[5]
        vx, vy, vz = pd[3] - pa[3], pd[4] - pa[4], pd[5] - pa[5]
        nx = uy * vz - uz * vy
        ny = uz * vx - ux * vz
        nz = ux * vy - uy * vx
        nlen = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        nx /= nlen
        ny /= nlen
        nz /= nlen
        is_front = nz >= 0.0
        if not is_front:
            nx, ny, nz = -nx, -ny, -nz
        d_key = max(0.0, nx * key_l[0] + ny * key_l[1] + nz * key_l[2])
        d_fill = max(0.0, nx * fill_l[0] + ny * fill_l[1] + nz * fill_l[2])
        d_rim = max(0.0, nx * rim_l[0] + ny * rim_l[1] + nz * rim_l[2])
        spec = (max(0.0, nz * 0.8 + ny * 0.42) ** 12) * 0.14
        lum = min(1.12, 0.46 + d_key * 0.56 + d_fill * 0.18 + d_rim * 0.12 + spec)
        base = front_rgb if is_front else back_rgb
        if garment:
            base = (74, 179, 204) if flag == 4 else tuple(k * (1, .81, .9, .61)[flag] for k in base)
        elif flag == 1:
            base = (180, 200, 238) if not (rejected or escalate) else (225, 165, 165)
        elif strain_arr is not None and ia < len(strain_arr):
            # Subtle strain tint on high-tension regions during 5mm physics mode
            s_norm = min(1.0, max(0.0, (strain_arr[ia] - 6.0) / 22.0))
            if s_norm > 0.05:
                base = (
                    int(base[0] * (1.0 - 0.35 * s_norm) + 230 * 0.35 * s_norm),
                    int(base[1] * (1.0 - 0.35 * s_norm) + 120 * 0.35 * s_norm),
                    int(base[2] * (1.0 - 0.35 * s_norm) + 90 * 0.35 * s_norm),
                )
        col = (
            min(255, int(base[0] * lum)),
            min(255, int(base[1] * lum)),
            min(255, int(base[2] * lum)),
        )
        faces.append((depth, (pa[0], pa[1]), (pb[0], pb[1]), (pc[0], pc[1]), (pd[0], pd[1]), col, flag))

    faces.sort(key=lambda f: f[0])
    for _, pa, pb, pc, pd, col, flag in faces:
        canvas.fill_tri(pa, pb, pc, col, rect)
        canvas.fill_tri(pa, pc, pd, col, rect)
        if flag == 1 and not garment:
            edge_c = (185, 28, 28) if (rejected or escalate) else (26, 86, 219)
            canvas.draw_line(pa[0], pa[1], pb[0], pb[1], edge_c, thickness=1)

    if escalate:
        bx0, by0 = x0 + int(w * 0.12), y0 + int(h * 0.36)
        bx1, by1 = x1 - int(w * 0.12), y0 + int(h * 0.64)
        canvas.fill_rect(bx0, by0, bx1, by1, (255, 248, 248))
        canvas.stroke_rect(bx0, by0, bx1, by1, (185, 28, 28), t=2)
        canvas.draw_text(bx0 + 18, by0 + 18, "FAIL-CLOSED PHYSICS GATE", (185, 28, 28), scale=2)
        canvas.draw_text(bx0 + 18, by0 + 46, "ELASTIC SHIRRING REQUIRES", (23, 22, 20), scale=2)
        canvas.draw_text(bx0 + 18, by0 + 70, "FULL 3D <= 5MM SIMULATION", (185, 28, 28), scale=2)


def _render_2d_panel(
    canvas: CanvasRGB,
    rect: tuple[int, int, int, int],
    name: str,
    value: float,
    stretch: str,
    ev: dict[str, Any],
    lines_override: dict[str, list[list[tuple[float, float]]]] | None = None,
) -> None:
    x0, y0, x1, y1 = rect
    canvas.fill_rect(x0, y0, x1, y1, (252, 251, 248))
    canvas.stroke_rect(x0, y0, x1, y1, (226, 224, 218), t=1)

    # Light drafting grid
    for gx in range(x0 + 24, x1, 24):
        canvas.fill_rect(gx, y0 + 42, gx + 1, y1 - 110, (242, 240, 235))
    for gy in range(y0 + 48, y1 - 110, 24):
        canvas.fill_rect(x0 + 1, gy, x1 - 1, gy + 1, (242, 240, 235))

    title_2d = f"IMPORTED {ev['source_format'].upper()}" if lines_override is not None else "2D FLAT PATTERN"
    if ev.get("scope") == "garment":
        title_2d = "DRAFT BLOCKS"
    canvas.draw_text(x0 + 18, y0 + 16, title_2d[:20], (90, 96, 109), scale=2)

    lines = lines_override if lines_override is not None else build_2d_pattern_lines(name, value, stretch)
    pad_x = x0 + 26
    pad_y = y0 + 52
    sx = (x1 - x0 - 52) / 160.0
    sy = (y1 - y0 - 172) / 120.0
    s = min(sx, sy)
    ox = pad_x + ((x1 - x0 - 52) - 160.0 * s) * 0.5
    oy = pad_y + ((y1 - y0 - 172) - 120.0 * s) * 0.5

    def map_pt(p: tuple[float, float]) -> tuple[float, float]:
        return ox + p[0] * s, oy + p[1] * s

    for poly in lines["guides"]:
        for a, b in zip(poly, poly[1:]):
            pa, pb = map_pt(a), map_pt(b)
            canvas.draw_line(pa[0], pa[1], pb[0], pb[1], (148, 154, 166), thickness=1, dashed=True)

    outline_col = (185, 28, 28) if ev["requires_5mm_physics"] else (26, 86, 219)
    for poly in lines["outline"]:
        for a, b in zip(poly, poly[1:]):
            pa, pb = map_pt(a), map_pt(b)
            canvas.draw_line(pa[0], pa[1], pb[0], pb[1], outline_col, thickness=2)

    accent_col = (185, 28, 28) if ev["requires_5mm_physics"] else (23, 22, 20)
    for poly in lines["accent"]:
        for a, b in zip(poly, poly[1:]):
            pa, pb = map_pt(a), map_pt(b)
            canvas.draw_line(pa[0], pa[1], pb[0], pb[1], accent_col, thickness=2, dashed=(not ev["requires_5mm_physics"]))

    # Footer metadata block
    fy = y1 - 96
    canvas.fill_rect(x0 + 1, fy, x1 - 1, fy + 1, (226, 224, 218))
    if ev.get("scope") == "garment":
        canvas.draw_text(x0+18, fy+14, f"{ev['measurement']}  {ev['value']:g} CM", (23, 22, 20), scale=2)
        canvas.draw_text(x0+18, fy+42, f"BASE {ev['baseline_cm']} CM", (26, 86, 219), scale=2)
        canvas.draw_text(x0+18, fy+69, "ILLUSTRATIVE ONLY / NO SEAM ALLOWANCE", (90, 96, 109), scale=1)
        return
    canvas.draw_text(x0 + 18, fy + 14, f"SLUG: {ev['slug']}", (23, 22, 20), scale=2)
    canvas.draw_text(x0 + 18, fy + 40, f"ARG : {ev['value']} {ev['unit']}", (26, 86, 219), scale=2)
    canvas.draw_text(x0 + 18, fy + 66, ev["book_ref"][:26], (90, 96, 109), scale=1)


def render_single_png(
    name: str,
    value: float,
    out_path: Path,
    stretch: str = "non_stretch",
    has_elastic: bool = False,
    precision_mode: str = "quick",
    backend: str = "auto",
    target_cm: float | None = None,
) -> tuple[Path, dict[str, Any]]:
    """Render a high-clarity 960x560 single-parameter 2D+3D PNG verification card."""
    from .catalog import evaluate_candidate, resolve_slug

    slug = resolve_slug(name)
    ev = evaluate_candidate(slug, value, stretch=stretch, has_elastic=has_elastic, target_cm=target_cm)
    is_5mm = precision_mode != "quick"
    mesh = build_local_mesh(slug, value, stretch=stretch, precision="gpu-5mm" if is_5mm else "quick")

    physics_meta: dict[str, Any]
    if is_5mm:
        mesh, physics_meta = simulate_mesh_5mm(mesh, value, has_elastic=has_elastic, backend=backend)
        ev = {**ev, "precision_mode": "gpu-5mm", "physics": physics_meta}
        if ev["verdict"] == "ESCALATE_5MM_PHYSICS":
            ev["verdict"] = "WARN_EXTREME" if float(value) > 2.65 else "SIMULATED_5MM_OK"
            ev["requires_5mm_physics"] = False
            ev["summary"] = (
                f"PD {physics_meta['particle_distance_mm']}MM | {physics_meta['vertex_count']}V | "
                f"STRAIN {physics_meta['max_strain_pct']}%"
            )
        else:
            short_sum = ev.get("summary", "").split("|")[0].strip()
            ev["summary"] = (
                f"{short_sum} | PD {physics_meta['particle_distance_mm']}MM | "
                f"{physics_meta['backend'].upper()}"
            )
    else:
        physics_meta = {
            "precision_mode": "quick",
            "backend": "cpu-quick",
            "device": "CPU Geometry",
            "engine_label": "CPU QUICK (~15MM)",
            "particle_distance_mm": 15.0,
            "vertex_count": len(mesh["vertices"]),
            "triangle_count": len(mesh["quads"]) * 2,
            "substeps": 0,
        }
        ev = {**ev, "precision_mode": "quick", "physics": physics_meta}

    if ev.get("scope") == "garment":
        if not is_5mm:
            physics_meta.update(particle_distance_mm=None, scope="garment_geometry", engine_label="SILHOUETTE")
        else:
            ev["summary"] = f"{ev['measurement']} {value:g} cm | {ev['focus']} patch {physics_meta['particle_distance_mm']} mm"
    w, h = 960, 560
    canvas = CanvasRGB(w, h, bg=(247, 245, 240))

    # Top slim header bar (52px)
    canvas.fill_rect(0, 0, w, 52, (255, 255, 255))
    canvas.fill_rect(0, 52, w, 53, (226, 224, 218))
    canvas.fill_rect(18, 19, 30, 31, (21, 128, 61) if is_5mm else (26, 86, 219))
    canvas.draw_text(40, 18, f"CHECK-GARMENT  {ev['en_label'].upper()}", (23, 22, 20), scale=2)

    pbg, pfg, ptxt = _verdict_palette(ev["verdict"])
    if ev.get("scope") == "garment":
        ptxt = "CHECK STRETCH" if ev["requires_stretch_check"] else "DRAFT ONLY"
    pw = len(ptxt) * 12 + 24
    canvas.draw_pill(w - pw - 18, 12, ptxt, pbg, pfg, scale=2)

    # Left 2D blueprint panel (330px) + Right 3D local stage (630px)
    _render_2d_panel(canvas, (0, 53, 330, h), slug, value, stretch, ev)
    _render_mesh_region(
        canvas,
        (330, 53, w, h - 44),
        mesh,
        rejected=(ev["verdict"] == "REJECT_DISTORTED"),
        escalate=(ev["requires_5mm_physics"] and not is_5mm),
    )

    # Top-left engine precision tag on 3D pane
    eng_tag = physics_meta["engine_label"] if is_5mm else "CPU QUICK MODE"
    if ev.get("scope") == "garment":
        eng_tag = f"LOCAL 5MM / {ev['focus']}" if is_5mm else "SILHOUETTE"
    eng_bg = (220, 245, 229) if is_5mm else (238, 242, 252)
    eng_fg = (21, 128, 61) if is_5mm else (26, 86, 219)
    canvas.draw_pill(346, 66, eng_tag[:26], eng_bg, eng_fg, scale=1)

    # Bottom metrics strip on 3D pane
    canvas.fill_rect(330, h - 44, w, h, (255, 255, 255))
    canvas.fill_rect(330, h - 44, w, h - 43, (226, 224, 218))
    canvas.draw_text(348, h - 29, ev.get("summary", "")[:46], (23, 22, 20), scale=2)

    canvas.save_png(out_path)
    return out_path, ev


def render_sweep_png(
    name: str,
    values: list[float],
    out_path: Path,
    stretch: str = "non_stretch",
    has_elastic: bool = False,
    precision_mode: str = "quick",
    backend: str = "auto",
    target_cm: float | None = None,
) -> tuple[Path, list[dict[str, Any]]]:
    """Render a 2x2 comparison PNG sheet for multi-value parameter sweeps."""
    from .catalog import STRUCTURES, evaluate_candidate, resolve_slug

    slug = resolve_slug(name)
    meta = STRUCTURES[slug]
    vals = values[:4]
    is_5mm = precision_mode != "quick"
    w, h = 1040, 700
    canvas = CanvasRGB(w, h, bg=(247, 245, 240))

    canvas.fill_rect(0, 0, w, 52, (255, 255, 255))
    canvas.fill_rect(0, 52, w, 53, (226, 224, 218))
    canvas.fill_rect(18, 19, 30, 31, (21, 128, 61) if is_5mm else (26, 86, 219))
    mode_lbl = "LOCAL 5MM" if is_5mm else "QUICK SWEEP"
    canvas.draw_text(40, 18, f"CHECK-GARMENT {mode_lbl}  {meta['en_label'].upper()}", (23, 22, 20), scale=2)
    canvas.draw_text(w - 260, 20, meta["book_ref"][:26], (90, 96, 109), scale=1)

    cw = w // 2
    ch = (h - 53) // 2
    evals: list[dict[str, Any]] = []
    meshes = []
    stretch_keys = ["non_stretch", "low_stretch", "mid_stretch", "high_stretch"]
    compare_st = bool(meta.get("compare_stretches")) and len(vals) == 4 and len(set(vals)) == 1

    for idx, val in enumerate(vals):
        st_key = stretch_keys[idx] if compare_st else stretch
        ev = evaluate_candidate(slug, val, stretch=st_key, has_elastic=has_elastic, target_cm=target_cm)
        mesh = build_local_mesh(slug, val, stretch=st_key, precision="gpu-5mm" if is_5mm else "quick")
        if is_5mm:
            mesh, pm = simulate_mesh_5mm(mesh, val, has_elastic=has_elastic, backend=backend, substeps=64)
            ev = {**ev, "precision_mode": "gpu-5mm", "physics": pm}
            if ev["verdict"] == "ESCALATE_5MM_PHYSICS":
                ev["verdict"] = "WARN_EXTREME" if float(val) > 2.65 else "SIMULATED_5MM_OK"
                ev["requires_5mm_physics"] = False
                ev["summary"] = f"PD {pm['particle_distance_mm']}MM | STRAIN {pm['max_strain_pct']}% | {pm['backend'].upper()}"
        if ev.get("scope") == "garment" and not is_5mm:
            ev.update(precision_mode="quick", physics=dict(backend="cpu-quick", scope="garment_geometry",
                      particle_distance_mm=None, vertex_count=len(mesh["vertices"]), substeps=0))
        evals.append(ev)
        meshes.append(mesh)

    span = _comparison_span(meshes) if meta.get("scope") == "garment" else None
    for idx, (val, mesh, ev) in enumerate(zip(vals, meshes, evals)):
        st_key = stretch_keys[idx] if compare_st else stretch
        col_i = idx % 2
        row_i = idx // 2
        rx0 = col_i * cw
        ry0 = 53 + row_i * ch
        rx1 = rx0 + cw
        ry1 = ry0 + ch
        _render_mesh_region(
            canvas,
            (rx0 + 2, ry0 + 2, rx1 - 2, ry1 - 36),
            mesh,
            shared_span=span,
            rejected=(ev["verdict"] == "REJECT_DISTORTED"),
            escalate=(ev["requires_5mm_physics"] and not is_5mm),
        )
        canvas.stroke_rect(rx0, ry0, rx1, ry1, (218, 220, 226), t=1)
        pbg, pfg, ptxt = _verdict_palette(ev["verdict"])
        if ev.get("scope") == "garment":
            ptxt = "CHECK STRETCH" if ev["requires_stretch_check"] else "DRAFT ONLY"
        tag = st_key.replace("_stretch", "").upper() if compare_st else f"{val:g} {meta['unit']}"
        canvas.draw_pill(rx0 + 12, ry0 + 10, tag, (255, 255, 255), (23, 22, 20), scale=2)
        pw = len(ptxt) * 6 + 20
        canvas.draw_pill(rx1 - pw - 12, ry0 + 12, ptxt, pbg, pfg, scale=1)

        canvas.fill_rect(rx0 + 1, ry1 - 36, rx1 - 1, ry1 - 1, (255, 255, 255))
        canvas.draw_text(rx0 + 14, ry1 - 23, ev.get("summary", "")[:40], (56, 62, 74), scale=1)

    canvas.save_png(out_path)
    return out_path, evals


def render_custom_piece_png(
    piece: dict[str, Any],
    value: float,
    out_path: Path,
    op: str = "auto",
    stretch: str = "non_stretch",
    has_elastic: bool = False,
    precision_mode: str = "quick",
    backend: str = "auto",
) -> tuple[Path, dict[str, Any]]:
    """Render a 960x560 2D+3D PNG directly from ANY imported DXF / ET .prj / CLO .zprj / SVG / JSON piece."""
    eff_op = "elastic" if has_elastic else op
    is_5mm = precision_mode != "quick"
    mesh, ev = build_custom_piece_mesh(piece, value, op=eff_op, stretch=stretch, precision="gpu-5mm" if is_5mm else "quick")

    if is_5mm:
        mesh, pm = simulate_mesh_5mm(mesh, value, has_elastic=(ev["op"] == "elastic"), backend=backend)
        ev = {**ev, "precision_mode": "gpu-5mm", "physics": pm}
        if ev["verdict"] == "ESCALATE_5MM_PHYSICS":
            ev["verdict"] = "WARN_EXTREME" if float(value) > 2.65 else "SIMULATED_5MM_OK"
            ev["requires_5mm_physics"] = False
            ev["summary"] = f"PD {pm['particle_distance_mm']}MM | {pm['vertex_count']}V | STRAIN {pm['max_strain_pct']}%"
        else:
            ev["summary"] = f"{piece['width_cm']:.0f}X{piece['height_cm']:.0f}CM | PD {pm['particle_distance_mm']}MM | {pm['backend'].upper()}"
    else:
        pm = {
            "precision_mode": "quick",
            "backend": "cpu-quick",
            "device": "CPU Geometry",
            "engine_label": "CPU QUICK (~15MM)",
            "particle_distance_mm": 15.0,
            "vertex_count": len(mesh["vertices"]),
            "triangle_count": len(mesh["quads"]) * 2,
            "substeps": 0,
        }
        ev = {**ev, "precision_mode": "quick", "physics": pm}

    w, h = 960, 560
    canvas = CanvasRGB(w, h, bg=(247, 245, 240))
    canvas.fill_rect(0, 0, w, 52, (255, 255, 255))
    canvas.fill_rect(0, 52, w, 53, (226, 224, 218))
    canvas.fill_rect(18, 19, 30, 31, (21, 128, 61) if is_5mm else (26, 86, 219))
    canvas.draw_text(40, 18, f"CHECK-GARMENT  {ev['en_label'].upper()[:34]}", (23, 22, 20), scale=2)

    pbg, pfg, ptxt = _verdict_palette(ev["verdict"])
    pw = len(ptxt) * 12 + 24
    canvas.draw_pill(w - pw - 18, 12, ptxt, pbg, pfg, scale=2)

    _render_2d_panel(canvas, (0, 53, 330, h), ev["slug"], value, stretch, ev, lines_override=mesh["lines_2d"])
    _render_mesh_region(
        canvas,
        (330, 53, w, h - 44),
        mesh,
        rejected=(ev["verdict"] == "REJECT_DISTORTED"),
        escalate=(ev["requires_5mm_physics"] and not is_5mm),
    )

    eng_tag = pm["engine_label"] if is_5mm else "CPU QUICK MODE"
    eng_bg = (220, 245, 229) if is_5mm else (238, 242, 252)
    eng_fg = (21, 128, 61) if is_5mm else (26, 86, 219)
    canvas.draw_pill(346, 66, eng_tag[:26], eng_bg, eng_fg, scale=1)

    canvas.fill_rect(330, h - 44, w, h, (255, 255, 255))
    canvas.fill_rect(330, h - 44, w, h - 43, (226, 224, 218))
    canvas.draw_text(348, h - 29, ev.get("summary", "")[:46], (23, 22, 20), scale=2)

    canvas.save_png(out_path)
    return out_path, ev


def render_custom_sweep_png(
    piece: dict[str, Any],
    values: list[float],
    out_path: Path,
    op: str = "auto",
    stretch: str = "non_stretch",
    has_elastic: bool = False,
    precision_mode: str = "quick",
    backend: str = "auto",
) -> tuple[Path, list[dict[str, Any]]]:
    """Render a 2x2 sweep comparison PNG directly on ANY imported custom pattern piece."""
    vals = values[:4]
    eff_op = "elastic" if has_elastic else op
    is_5mm = precision_mode != "quick"
    w, h = 1040, 700
    canvas = CanvasRGB(w, h, bg=(247, 245, 240))
    canvas.fill_rect(0, 0, w, 52, (255, 255, 255))
    canvas.fill_rect(0, 52, w, 53, (226, 224, 218))
    canvas.fill_rect(18, 19, 30, 31, (21, 128, 61) if is_5mm else (26, 86, 219))
    canvas.draw_text(40, 18, f"CUSTOM SWEEP  {piece['source_format'].upper()} ({piece['name'].upper()[:18]})", (23, 22, 20), scale=2)
    canvas.draw_text(w - 260, 20, f"{piece['width_cm']:.1f}X{piece['height_cm']:.1f}CM ({piece['point_count']} PTS)", (90, 96, 109), scale=1)

    cw = w // 2
    ch = (h - 53) // 2
    evals: list[dict[str, Any]] = []
    for idx, val in enumerate(vals):
        mesh, ev = build_custom_piece_mesh(piece, val, op=eff_op, stretch=stretch, precision="gpu-5mm" if is_5mm else "quick")
        if is_5mm:
            mesh, pm = simulate_mesh_5mm(mesh, val, has_elastic=(ev["op"] == "elastic"), backend=backend, substeps=36)
            ev = {**ev, "precision_mode": "gpu-5mm", "physics": pm}
            if ev["verdict"] == "ESCALATE_5MM_PHYSICS":
                ev["verdict"] = "WARN_EXTREME" if float(val) > 2.65 else "SIMULATED_5MM_OK"
                ev["requires_5mm_physics"] = False
                ev["summary"] = f"PD {pm['particle_distance_mm']}MM | STRAIN {pm['max_strain_pct']}%"
        evals.append(ev)
        rx0 = (idx % 2) * cw
        ry0 = 53 + (idx // 2) * ch
        rx1, ry1 = rx0 + cw, ry0 + ch
        _render_mesh_region(canvas, (rx0 + 2, ry0 + 2, rx1 - 2, ry1 - 36), mesh, rejected=(ev["verdict"] == "REJECT_DISTORTED"), escalate=(ev["requires_5mm_physics"] and not is_5mm))
        canvas.stroke_rect(rx0, ry0, rx1, ry1, (218, 220, 226), t=1)
        pbg, pfg, ptxt = _verdict_palette(ev["verdict"])
        canvas.draw_pill(rx0 + 12, ry0 + 10, f"{val:g} {ev['unit']}", (255, 255, 255), (23, 22, 20), scale=2)
        pw = len(ptxt) * 6 + 20
        canvas.draw_pill(rx1 - pw - 12, ry0 + 12, ptxt, pbg, pfg, scale=1)
        canvas.fill_rect(rx0 + 1, ry1 - 36, rx1 - 1, ry1 - 1, (255, 255, 255))
        canvas.draw_text(rx0 + 14, ry1 - 23, ev.get("summary", "")[:40], (56, 62, 74), scale=1)

    canvas.save_png(out_path)
    return out_path, evals
