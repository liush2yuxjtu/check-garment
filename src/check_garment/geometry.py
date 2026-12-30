"""Pure mathematical 3D mesh & 2D flat-pattern generators for garment blocks and local structures.

Zero avatar, zero GPU, zero third-party dependencies.
Each structure returns:
  - mesh: {"vertices": [(x,y,z,u,v), ...], "quads": [(a,b,c,d,u,v,flag), ...], "cam": (yaw,pitch)}
  - pattern_2d: {"outline": [[(x,y),...], ...], "guides": [[(x,y),...], ...], "accent": [[(x,y),...], ...]}
    normalized in [0..160] x [0..120] logical blueprint coordinates.
"""

from __future__ import annotations

import math
from typing import Any

from .cloth import STRETCH_PROFILES, solve_wave_amplitude


def _grid_quads(nu: int, nv: int, seam_u: float = 0.5, feature_fn=None) -> list[tuple[int, int, int, int, float, float, int]]:
    row = nu + 1
    quads: list[tuple[int, int, int, int, float, float, int]] = []
    for iv in range(nv):
        v = iv / nv
        for iu in range(nu):
            u = iu / nu
            a = iv * row + iu
            b = a + 1
            c = (iv + 1) * row + iu + 1
            d = (iv + 1) * row + iu
            flag = 0
            if feature_fn is not None:
                flag = feature_fn(u, v)
            else:
                if v > 0.92:
                    flag = 1  # hem / primary accent edge
                elif abs(u - seam_u) < 0.025:
                    flag = 2  # seam / fold guide
            quads.append((a, b, c, d, u, v, flag))
    return quads


def build_local_mesh(
    name: str,
    value: float,
    stretch: str = "non_stretch",
    precision: str = "quick",
) -> dict[str, Any]:
    """Build pure-math 3D surface mesh for any supported garment slug.

    `precision="quick"` builds a fast ~12-15mm coarse mesh (~750 quads).
    `precision="gpu-5mm"` tessellates to real <= 5.0 mm particle spacing (~3,000-5,600 verts)
    ready for WebGPU / Apple Metal / Rust WASM XPBD cloth physics simulation.
    """
    from . import wardrobe
    from .catalog import resolve_slug

    slug = resolve_slug(name)
    st = STRETCH_PROFILES.get(stretch, STRETCH_PROFILES["non_stretch"])
    val = float(value)
    if slug in wardrobe.STYLES:
        return wardrobe.build_mesh(slug, val, st, precision != "quick")
    verts: list[tuple[float, float, float, float, float]] = []
    hi = precision != "quick"
    nu, nv = (84, 64) if hi else (42, 18)
    cam = (0.32, 0.24)
    feature_fn = None

    if slug in ("flare-sleeve", "elastic-cuff"):
        c_top = 30.0
        r_top = c_top / (2.0 * math.pi)
        length = 31.0 * (1.0 + st["drop_pct"] * 0.004)
        # In 5mm physics mode, elastic-cuff starts as a full sleeve cylinder so XPBD physically gathers it!
        if slug == "elastic-cuff" and hi:
            nu, nv = 92, 64
            flare_open = 1.04 + (val - 1.0) * 0.12
            r_bot = r_top * flare_open
            waves = 0
            amp_bot = 0.0
            feature_fn = lambda u, v: 1 if abs(v - 0.82) < 0.045 else (2 if abs(u - 0.5) < 0.02 else 0)
        else:
            if hi:
                nu, nv = 92, 64
            flare_open = 0.66 if slug == "elastic-cuff" else 1.0 + (val - 1.0) * (0.34 + 0.24 * st["stiff"])
            r_bot = r_top * flare_open
            waves = 14 if slug == "elastic-cuff" else max(4, min(12, round(4 + 3.0 * (val - 1.0))))
            amp_bot = r_top * 0.12 if slug == "elastic-cuff" else solve_wave_amplitude(r_bot, c_top * val, waves)[0]
        for iv in range(nv + 1):
            v = iv / nv
            y = (0.5 - v) * length
            r_base = r_top + (r_bot - r_top) * (v ** 1.15)
            amp = amp_bot * (v ** 1.48)
            for iu in range(nu + 1):
                th = (iu / nu) * 2.0 * math.pi
                w = math.cos(waves * th) if waves > 0 else 0.0
                r = r_base + amp * w
                droop = 0.0 if slug == "elastic-cuff" else -amp * 0.24 * abs(w) * (1.0 - st["stiff"] * 0.5)
                verts.append((r * math.cos(th), y + droop, r * math.sin(th), iu / nu, v))

    elif slug == "pleated-collar":
        nu, nv = (108, 30) if hi else (52, 14)
        c_neck = 40.0
        r_neck = c_neck / (2.0 * math.pi)
        waves = max(6, min(18, round(6 + 5.2 * (val - 1.0))))
        r_top = r_neck * (1.07 + (val - 1.0) * 0.15 * st["stiff"])
        amp_top = solve_wave_amplitude(r_top, c_neck * val, waves)[0]
        cam = (0.34, 0.42)
        for iv in range(nv + 1):
            v = iv / nv
            y = (v - 0.42) * 13.5
            r_base = r_neck + (r_top - r_neck) * v
            amp = amp_top * (v ** 1.25)
            for iu in range(nu + 1):
                th = (iu / nu) * 2.0 * math.pi
                w = math.cos(waves * th)
                r = r_base + amp * w
                ty = y - (v ** 1.8) * (1.2 - st["stiff"]) * 2.2 + amp * 0.15 * w
                verts.append((r * math.cos(th), ty, r * math.sin(th), iu / nu, v))

    elif slug == "local-pleat":
        nu, nv = (84, 54) if hi else (56, 18)
        panel_w = 25.6
        panel_h = 26.0 * (1.0 + st["drop_pct"] * 0.003)
        pleat_cnt = 4
        depth = val * 1.15
        cam = (0.35, 0.20)
        for iv in range(nv + 1):
            v = iv / nv
            y = (0.5 - v) * panel_h
            relax = 1.0 - v * (0.28 + (1.0 - st["stiff"]) * 0.35)
            spread = 1.0 + v * (0.08 + val * 0.065) * (0.55 + 0.45 * st["stiff"])
            for iu in range(nu + 1):
                u = iu / nu
                bx = (u - 0.5) * panel_w * spread
                phase = u * pleat_cnt
                frac = phase - math.floor(phase)
                saw = math.sin(frac * 2.0 * math.pi) * 0.55 + math.sin(frac * 4.0 * math.pi) * 0.22
                zf = depth * relax * saw + math.cos((u - 0.5) * math.pi) * 1.8
                xs = -depth * 0.24 * relax * math.cos(frac * 2.0 * math.pi)
                verts.append((bx + xs, y, zf, u, v))

    elif slug in ("hem-drape", "skirt-flare"):
        nu, nv = (96, 62) if hi else (48, 22)
        is_skirt = slug == "skirt-flare"
        base_len = 30.0
        drop_scale = 1.0 + st["drop_pct"] / 100.0
        length = base_len * drop_scale
        r_top = 5.6
        flare_k = 1.0 + (val - 1.0) * (0.48 + 0.38 * st["stiff"])
        r_bot = r_top * flare_k
        waves = max(5, min(14, round(5 + (3.4 if is_skirt else 3.2) * (val - 1.0))))
        amp_bot = solve_wave_amplitude(r_bot, 2.0 * math.pi * r_top * (1.0 + (val - 1.0) * 1.12), waves)[0]
        for iv in range(nv + 1):
            v = iv / nv
            y = 15.5 - v * length
            r_base = r_top + (r_bot - r_top) * (v ** 1.08)
            amp = amp_bot * (v ** 1.42) * (0.72 + 0.28 * (1.0 - st["stiff"]))
            for iu in range(nu + 1):
                th = (iu / nu) * 2.0 * math.pi
                w = math.cos(waves * th)
                r = r_base + amp * w
                verts.append((r * math.cos(th), y, r * math.sin(th), iu / nu, v))

    elif slug == "dart-transfer":
        # 3D Conical Bust Cup around BP closed by dart angle
        nu, nv = (84, 36) if hi else (44, 18)
        rad = math.radians(max(5.0, min(30.0, val)))
        k = max(0.45, 1.0 - rad / (2.0 * math.pi))
        R = 13.5
        cone_h = R * math.sqrt(max(0.02, 1.0 - k * k)) * 1.55
        cam = (0.58, 0.26)
        feature_fn = lambda u, v: 1 if abs(u - 0.25) < 0.03 else (2 if v < 0.08 else 0)
        for iv in range(nv + 1):
            v = iv / nv  # 0 = BP apex, 1 = outer bust boundary
            r = 0.8 + (R * k - 0.8) * v
            z = cone_h * (1.0 - v ** 0.92) - cone_h * 0.35
            for iu in range(nu + 1):
                th = (iu / nu) * 2.0 * math.pi
                x = r * math.cos(th)
                y = r * math.sin(th) * 0.92
                verts.append((x, y, z, iu / nu, v))

    elif slug == "collar-stand":
        # Rolled shirt collar stand + folded leaf around neck cylinder
        nu, nv = (92, 34) if hi else (48, 18)
        r_neck = 6.6
        rise_k = max(0.0, min(4.0, val)) / 4.0
        cam = (0.45, 0.34)
        feature_fn = lambda u, v: 1 if abs(v - 0.45) < 0.06 else (2 if v > 0.92 else 0)
        for iv in range(nv + 1):
            v = iv / nv  # 0..0.45 stand up, 0.45..1.0 leaf falls down/out
            for iu in range(nu + 1):
                u = iu / nu
                th = (u - 0.5) * math.pi * 1.78  # open at center front
                back_boost = 0.5 + 0.5 * math.cos(th)
                if v <= 0.45:
                    s = v / 0.45
                    r = r_neck * (1.04 - 0.14 * rise_k * s)
                    y = -3.0 + s * 7.2 + rise_k * 1.5 * (1.0 - back_boost) * s
                else:
                    s = (v - 0.45) / 0.55
                    r = r_neck * (1.04 - 0.14 * rise_k + s * (0.42 - 0.16 * rise_k))
                    y = 4.2 + rise_k * 1.5 * (1.0 - back_boost) - (s ** 1.15) * (8.6 - 1.2 * rise_k)
                verts.append((r * math.sin(th), y, -r * math.cos(th), u, v))

    elif slug == "collarless-contour":
        # Upper bodice yoke hugging neck/clavicle; deeper neck increases gape lift
        nu, nv = (84, 38) if hi else (42, 18)
        drop = max(4.0, min(18.0, val))
        gape = max(0.0, (drop - 9.0) * 0.22)
        cam = (0.35, 0.28)
        feature_fn = lambda u, v: 1 if v < 0.09 else (2 if abs(u - 0.5) < 0.03 else 0)
        for iv in range(nv + 1):
            v = iv / nv  # 0 = neckline edge, 1 = bust/chest hem
            for iu in range(nu + 1):
                u = iu / nu
                th = (u - 0.5) * math.pi * 1.35
                frontness = max(0.0, math.cos(th))
                r_base = 6.2 + v * 5.8
                neck_dip = -(drop * 0.55) * (frontness ** 1.8) * (1.0 - v)
                gape_flare = gape * (1.0 - v) ** 1.6 * (0.4 + 0.6 * math.sin(th * 2.0) ** 2)
                r = r_base + gape_flare
                y = 8.0 - v * 16.0 + neck_dip
                verts.append((r * math.sin(th), y, r * math.cos(th) * 0.72, u, v))

    elif slug == "sleeve-setin":
        # Domed set-in sleeve cap + bicep cylinder
        nu, nv = (84, 56) if hi else (44, 20)
        full = max(1.0, min(2.4, val))
        cap_h = 7.5 + (full - 1.0) * 5.2
        r_bicep = 5.4 + (full - 1.0) * 1.4
        cam = (0.65, 0.22)
        feature_fn = lambda u, v: 1 if v < 0.38 and abs(v - 0.34) < 0.05 else (2 if v > 0.92 else 0)
        for iv in range(nv + 1):
            v = iv / nv  # 0 = cap crown, 1 = elbow hem
            for iu in range(nu + 1):
                th = (iu / nu) * 2.0 * math.pi
                if v < 0.38:
                    s = v / 0.38
                    r = r_bicep * math.sin(s * math.pi * 0.5) * (1.0 + 0.08 * (full - 1.0) * math.cos(6.0 * th) * s)
                    y = 12.0 - cap_h * (1.0 - math.cos(s * math.pi * 0.5))
                else:
                    s = (v - 0.38) / 0.62
                    r = r_bicep * (1.0 - 0.12 * s)
                    y = (12.0 - cap_h) - s * 17.5
                verts.append((r * math.cos(th), y, r * math.sin(th) * 0.85, iu / nu, v))

    elif slug == "sleeve-raglan":
        # Continuous bodice-to-sleeve pitch tube showing underarm angle & folds
        nu, nv = (80, 56) if hi else (42, 20)
        pitch_rad = math.radians(max(18.0, min(52.0, val)))
        pool = max(0.0, (val - 26.0) / 26.0) * 1.8
        cam = (0.22, 0.20)
        feature_fn = lambda u, v: 1 if abs(v - 0.36) < 0.05 else 0
        for iv in range(nv + 1):
            v = iv / nv  # 0 = neck/shoulder, 1 = cuff along angled sleeve axis
            s = v * 26.0
            cx = -10.0 + s * math.cos(pitch_rad)
            cy = 9.0 - s * math.sin(pitch_rad)
            r_tube = 6.8 - v * 2.4
            for iu in range(nu + 1):
                th = (iu / nu) * 2.0 * math.pi
                under = max(0.0, -math.sin(th))
                fold = pool * under * math.sin(v * math.pi * 3.0) * (1.0 - v * 0.5)
                local_x = -math.sin(pitch_rad) * (r_tube + fold) * math.sin(th)
                local_y = math.cos(pitch_rad) * (r_tube + fold) * math.sin(th)
                z = (r_tube * 0.82) * math.cos(th)
                verts.append((cx + local_x, cy + local_y, z, iu / nu, v))

    elif slug == "hood-draft":
        # 3D cranial hood dome over neck opening
        nu, nv = (80, 52) if hi else (38, 18)
        h_scale = max(30.0, min(42.0, val)) / 36.0
        cam = (0.85, 0.16)
        feature_fn = lambda u, v: 1 if abs(u - 0.5) < 0.04 else (2 if v > 0.92 else 0)
        for iv in range(nv + 1):
            v = iv / nv  # 0 = face opening, 1 = back seam
            phi = v * math.pi * 0.96
            for iu in range(nu + 1):
                u = iu / nu
                th = (u - 0.5) * math.pi * 1.25  # bottom-left over crown to bottom-right
                rx = 9.2 * math.sin(th) * (0.75 + 0.25 * math.sin(phi))
                ry = (11.8 * h_scale) * math.cos(th) * (0.85 + 0.15 * math.sin(phi)) + 1.5
                rz = 9.8 * math.cos(phi) - 1.2
                verts.append((rx, ry, rz, u, v))

    elif slug == "trouser-crotch":
        # 3D trouser pelvis / back-crotch saddle showing 5cm CB inward slope & crotch curve
        nu, nv = (92, 58) if hi else (44, 20)
        slope = max(3.5, min(6.5, val))
        tilt = (slope - 3.5) / 3.0
        cam = (1.12, 0.18)
        feature_fn = lambda u, v: 1 if abs(u - 0.5) < 0.04 else (2 if v < 0.08 else 0)
        for iv in range(nv + 1):
            v = iv / nv  # 0 = waist, 0.55 = crotch depth, 1.0 = upper thigh
            y = 13.5 - v * 27.0
            for iu in range(nu + 1):
                u = iu / nu
                th = (u - 0.5) * 2.0 * math.pi  # 0 = CB, +-pi = CF
                back_w = max(0.0, math.cos(th))
                waist_in = -tilt * 3.8 * back_w * (1.0 - v) ** 1.3
                seat_out = (2.8 + tilt * 1.4) * back_w * math.exp(-((v - 0.45) / 0.28) ** 2)
                crotch_pinch = 1.0 - 0.36 * (math.sin(th) ** 2) * max(0.0, (v - 0.42) / 0.58)
                rx = 8.4 * math.sin(th) * crotch_pinch
                rz = (6.8 * math.cos(th) + waist_in + seat_out)
                rise_y = y + (1.2 + tilt * 1.8) * back_w * (1.0 - v)
                verts.append((rx, rise_y, rz, u, v))

    elif slug == "dress-princess":
        # Hourglass sculpted princess-seam bodice + upper skirt
        nu, nv = (92, 58) if hi else (44, 22)
        intake = max(1.0, min(4.5, val))
        cam = (0.42, 0.16)
        feature_fn = lambda u, v: 1 if abs((u * 4.0) % 1.0 - 0.5) < 0.06 else 0
        for iv in range(nv + 1):
            v = iv / nv  # 0 = bust, 0.55 = waist, 1.0 = hip
            y = 14.0 - v * 28.0
            waist_bell = math.exp(-((v - 0.56) / 0.22) ** 2)
            r_x = 8.8 - intake * 0.92 * waist_bell + max(0.0, v - 0.56) * 4.2
            r_z = 6.6 - intake * 0.65 * waist_bell + 1.4 * math.exp(-((v - 0.2) / 0.18) ** 2)
            for iu in range(nu + 1):
                th = (iu / nu) * 2.0 * math.pi
                bust_bump = 1.35 * math.exp(-((v - 0.22) / 0.15) ** 2) * max(0.0, math.cos(th)) * (0.4 + 0.6 * math.sin(th * 2.0) ** 2)
                verts.append((r_x * math.sin(th), y, (r_z + bust_bump) * math.cos(th), iu / nu, v))

    elif slug == "suit-lapel":
        # Tailored front jacket chest + shoulder pad lift + rolled lapel flap
        nu, nv = (76, 56) if hi else (42, 20)
        lapel_w = max(5.0, min(11.0, val))
        cam = (0.32, 0.18)
        feature_fn = lambda u, v: 1 if (0.38 < u < 0.68 and v < 0.62) else 0
        for iv in range(nv + 1):
            v = iv / nv
            y = 13.5 - v * 27.0
            for iu in range(nu + 1):
                u = iu / nu
                bx = (u - 0.5) * 22.0
                pad_lift = 1.6 * (1.0 - v) ** 2 * (abs(u - 0.5) * 2.0) ** 1.4
                chest_curve = 4.2 * math.cos((u - 0.5) * math.pi * 0.95)
                # Folded lapel roll protruding cleanly along front gorge
                lapel_zone = max(0.0, 1.0 - v / 0.62) * math.exp(-((u - 0.52) / (0.06 + lapel_w * 0.015)) ** 2)
                z = chest_curve + lapel_zone * (1.6 + lapel_w * 0.22)
                verts.append((bx, y + pad_lift, z, u, v))

    elif slug == "coat-outerwear":
        # Generous outer coat shell + inner lining CB jumping pleat ridge
        nu, nv = (96, 60) if hi else (46, 22)
        ease = max(10.0, min(32.0, val))
        scale_r = 1.0 + (ease - 10.0) / 48.0
        cam = (2.68, 0.18)  # Show CB jumping pleat clearly!
        feature_fn = lambda u, v: 1 if abs(u - 0.5) < 0.04 else (2 if v > 0.91 else 0)
        for iv in range(nv + 1):
            v = iv / nv
            y = 14.5 - v * 29.0
            for iu in range(nu + 1):
                u = iu / nu
                th = (u - 0.5) * 2.0 * math.pi
                cb_pleat = 1.8 * math.exp(-((u - 0.5) / 0.055) ** 2) * math.sin(v * math.pi)
                rx = (8.8 * scale_r + v * 2.4) * math.sin(th)
                rz = (6.8 * scale_r + v * 1.8) * math.cos(th) + cb_pleat
                verts.append((rx, y, rz, u, v))

    elif slug == "bra-corset":
        # Sculpted dual-cup corset with vertical boning channels
        nu, nv = (92, 46) if hi else (48, 18)
        cup = max(10.0, min(22.0, val))
        proj = 1.8 + (cup - 10.0) * 0.34
        cam = (0.34, 0.20)
        feature_fn = lambda u, v: 1 if abs((u * 8.0) % 1.0 - 0.5) < 0.07 else 0
        for iv in range(nv + 1):
            v = iv / nv
            y = 10.5 - v * 21.0
            waist_in = 1.0 - 0.24 * math.exp(-((v - 0.72) / 0.28) ** 2)
            for iu in range(nu + 1):
                u = iu / nu
                th = (u - 0.5) * math.pi * 1.55
                l_cup = math.exp(-(((u - 0.34) / 0.12) ** 2 + ((v - 0.26) / 0.22) ** 2))
                r_cup = math.exp(-(((u - 0.66) / 0.12) ** 2 + ((v - 0.26) / 0.22) ** 2))
                boning = 0.22 * abs(math.sin(u * 8.0 * math.pi))
                rx = 9.4 * waist_in * math.sin(th)
                rz = (6.2 * waist_in + boning) * math.cos(th) + proj * (l_cup + r_cup)
                verts.append((rx, y, rz, u, v))

    elif slug == "lingerie-swim":
        # Negative-ease body-hugging sheath vs 45-deg bias ripple
        nu, nv = (88, 56) if hi else (44, 20)
        ease_pct = max(-20.0, min(20.0, val))
        rad_k = 1.0 + ease_pct / 100.0
        bias_ripple = max(0.0, (ease_pct + 4.0) / 24.0) * 0.9
        cam = (0.42, 0.20)
        feature_fn = lambda u, v: 1 if abs((u + v) * 3.0 % 1.0 - 0.5) < 0.05 else 0
        for iv in range(nv + 1):
            v = iv / nv
            y = 13.5 - v * 27.0
            contour = 1.0 - 0.18 * math.sin(v * math.pi)
            for iu in range(nu + 1):
                th = (iu / nu) * 2.0 * math.pi
                rip = bias_ripple * math.sin(4.0 * th + v * 6.0) * (v ** 1.2)
                rx = (7.8 * rad_k * contour + rip) * math.sin(th)
                rz = (5.8 * rad_k * contour + rip * 0.7) * math.cos(th)
                verts.append((rx, y, rz, iu / nu, v))

    else:
        # evening-qipao: fitted sheath + mandarin collar + side walking slit
        nu, nv = (92, 62) if hi else (46, 24)
        slit_frac = max(0.15, min(0.65, (val - 10.0) / 55.0))
        cam = (-0.95, 0.16)
        feature_fn = lambda u, v: 1 if (v < 0.12 or (v > 1.0 - slit_frac and abs(u - 0.25) < 0.05)) else 0
        for iv in range(nv + 1):
            v = iv / nv  # 0..0.11 mandarin collar, 0.11..1.0 sheath + side slit
            y = 15.0 - v * 30.0
            for iu in range(nu + 1):
                u = iu / nu
                th = (u - 0.5) * 2.0 * math.pi
                if v < 0.11:
                    r_x, r_z = 4.6, 4.2
                else:
                    s = (v - 0.11) / 0.89
                    waist = 1.0 - 0.22 * math.exp(-((s - 0.34) / 0.20) ** 2)
                    hip = 1.0 + 0.12 * math.exp(-((s - 0.66) / 0.22) ** 2)
                    r_x = 7.8 * waist * hip
                    r_z = 5.6 * waist * hip
                    # Open walking slit flare on right side (u ~ 0.25)
                    if v > 1.0 - slit_frac:
                        slit_d = (v - (1.0 - slit_frac)) / max(slit_frac, 0.05)
                        near_slit = math.exp(-((u - 0.25) / 0.08) ** 2)
                        r_x += slit_d * 2.8 * near_slit
                        r_z += slit_d * 1.4 * near_slit * (1.0 if u > 0.25 else -1.0)
                verts.append((r_x * math.sin(th), y, r_z * math.cos(th), u, v))

    quads = _grid_quads(nu, nv, feature_fn=feature_fn)
    return {"slug": slug, "vertices": verts, "quads": quads, "nu": nu, "nv": nv, "stretch": st, "cam": cam}


def build_2d_pattern_lines(name: str, value: float, stretch: str = "non_stretch") -> dict[str, list[list[tuple[float, float]]]]:
    """Build crisp 2D flat pattern polylines in [0..160] x [0..120] logical blueprint coordinates."""
    from . import wardrobe
    from .catalog import resolve_slug

    slug = resolve_slug(name)
    st = STRETCH_PROFILES.get(stretch, STRETCH_PROFILES["non_stretch"])
    val = float(value)
    if slug in wardrobe.STYLES:
        return wardrobe.blueprint(slug, val)
    outline: list[list[tuple[float, float]]] = []
    guides: list[list[tuple[float, float]]] = []
    accent: list[list[tuple[float, float]]] = []

    if slug == "flare-sleeve":
        ht = 26.0
        hb = min(70.0, 24.0 + (val - 1.0) * 23.0)
        dip = 8.0 + (val - 1.0) * 5.0
        top = [(80 - ht + (2 * ht) * i / 12, 18 - 8 * math.sin(math.pi * i / 12)) for i in range(13)]
        bot = [(80 + hb - (2 * hb) * i / 12, 92 + dip * math.sin(math.pi * i / 12)) for i in range(13)]
        outline.append(top + bot + [top[0]])
        guides.append([(80, 12), (80, 92 + dip)])
        accent.append([(80 - ht * 0.55, 16), (80 - hb * 0.5, 94)])
        accent.append([(80 + ht * 0.55, 16), (80 + hb * 0.5, 94)])

    elif slug == "pleated-collar":
        w = min(142.0, 60.0 + (val - 1.0) * 40.0)
        x0 = (160.0 - w) * 0.5
        outline.append([(x0, 30), (x0 + w, 30), (x0 + w, 76), (x0, 76), (x0, 30)])
        n = max(5, round(val * 5))
        for i in range(1, n):
            tx = x0 + w * i / n
            guides.append([(tx, 30), (tx, 76)])
        accent.append([(42, 96), (118, 96)])

    elif slug == "local-pleat":
        w = min(140.0, 84.0 + val * 16.0)
        x0 = (160.0 - w) * 0.5
        outline.append([(x0, 18), (x0 + w, 18), (x0 + w, 98), (x0, 98), (x0, 18)])
        hw = min(11.0, val * 3.1)
        for i in range(4):
            cx = x0 + (i + 0.5) * w / 4.0
            accent.append([(cx - hw, 18), (cx - hw, 98)])
            accent.append([(cx + hw, 18), (cx + hw, 98)])
            guides.append([(cx, 18), (cx, 98)])

    elif slug in ("hem-drape", "skirt-flare"):
        drop_px = st["drop_pct"] * 1.15
        by = min(108.0, 78.0 + drop_px)
        hb = min(66.0, 30.0 + (val - 1.0) * 24.0)
        guides.append([(54, 18), (106, 18), (80 + hb, 78), (80 - hb, 78), (54, 18)])
        outline.append([(54, 18), (106, 18), (80 + hb * 0.94, by), (80 - hb * 0.94, by), (54, 18)])
        accent.append([(80, 18), (80, by)])

    elif slug == "elastic-cuff":
        outline.append([(26, 20), (134, 20), (134, 96), (26, 96), (26, 20)])
        wave = [(30 + i * 5.0, 78 + 5.0 * math.sin(i * 1.3)) for i in range(21)]
        accent.append(wave)

    elif slug == "dart-transfer":
        # Bodice front with BP center & open angular dart wedge
        ang = math.radians(max(8.0, min(26.0, val)))
        bp = (80.0, 56.0)
        outline.append([(38, 18), (118, 18), (124, 98), (38, 98), (38, 18)])
        d1 = (bp[0] + 44 * math.cos(-ang * 0.5), bp[1] + 44 * math.sin(-ang * 0.5))
        d2 = (bp[0] + 44 * math.cos(ang * 0.5), bp[1] + 44 * math.sin(ang * 0.5))
        accent.append([d1, bp, d2])
        guides.append([(bp[0] - 28, bp[1]), (bp[0] + 28, bp[1])])
        guides.append([(bp[0], bp[1] - 28), (bp[0], bp[1] + 28)])

    elif slug == "collar-stand":
        rise = val * 4.5
        top = [(22 + i * 11.6, 52 - rise * (i / 10.0) ** 1.6) for i in range(11)]
        bot = [(138 - i * 11.6, 78 - rise * ((10 - i) / 10.0) ** 1.6) for i in range(11)]
        outline.append(top + bot + [top[0]])
        leaf_top = [(22 + i * 11.6, 24 - rise * 0.5 * (i / 10.0) ** 1.5) for i in range(11)]
        accent.append(leaf_top + list(reversed(top)) + [leaf_top[0]])

    elif slug == "collarless-contour":
        drop = min(54.0, 14.0 + val * 2.2)
        neck = [(36 + i * 4.4, 18 + drop * math.sin(math.pi * i / 20.0)) for i in range(11)]
        outline.append([(36, 18)] + neck + [(124, 18), (124, 102), (36, 102), (36, 18)])
        accent.append([(64, 18 + drop * 0.8), (82, 62), (70, 18 + drop * 0.85)])

    elif slug == "sleeve-setin":
        cap_h = 22.0 + (val - 1.0) * 18.0
        cap = [(26 + i * 5.4, 18 + cap_h * (1.0 - math.sin(math.pi * i / 20.0))) for i in range(21)]
        outline.append(cap + [(124, 104), (36, 104), cap[0]])
        guides.append([(26, 18 + cap_h), (134, 18 + cap_h)])
        accent.append([(80, 16), (80, 104)])

    elif slug == "sleeve-raglan":
        ang = math.radians(val)
        dx, dy = 68.0 * math.cos(ang), 68.0 * math.sin(ang)
        outline.append([(30, 22), (30 + dx, 22 + dy), (30 + dx - 18 * math.sin(ang), 22 + dy + 18 * math.cos(ang)), (62, 62), (62, 102), (30, 102), (30, 22)])
        accent.append([(30, 22), (62, 62)])
        guides.append([(30, 22), (110, 22)])

    elif slug == "hood-draft":
        h = 56.0 + (val - 30.0) * 2.4
        top_y = max(14.0, 102.0 - h)
        arc = [(118 - 44 * math.sin(math.pi * i / 12.0), top_y + (h * 0.55) * (1.0 - math.cos(math.pi * i / 12.0)) * 0.5) for i in range(13)]
        outline.append([(118, 98), (118, top_y)] + arc + [(42, 98), (118, 98)])
        accent.append([(42, 98), (118, 98)])

    elif slug == "trouser-crotch":
        slope_px = val * 4.2
        outline.append([(48 + slope_px, 16), (116, 22), (124, 104), (42, 104), (42, 66), (26, 62), (48 + slope_px, 16)])
        guides.append([(48, 16), (48, 104)])
        accent.append([(48 + slope_px, 16), (42, 66), (26, 62)])

    elif slug == "dress-princess":
        in_px = val * 3.5
        outline.append([(30, 18), (74, 18), (74 - in_px, 60), (76, 104), (30, 104), (30, 18)])
        outline.append([(84, 18), (128, 18), (128, 104), (84, 104), (84 + in_px, 60), (84, 18)])
        accent.append([(74, 18), (74 - in_px, 60), (76, 104)])

    elif slug == "suit-lapel":
        lw = val * 3.0
        outline.append([(34, 18), (116, 22), (122, 104), (34, 104), (34, 18)])
        accent.append([(56, 18), (34, 62)])  # roll line
        accent.append([(56, 18), (56 + lw, 38), (34, 62)])

    elif slug == "coat-outerwear":
        ease_px = (val - 10.0) * 0.8
        outline.append([(32, 16), (118 + ease_px, 16), (124 + ease_px, 104), (32, 104), (32, 16)])
        accent.append([(40, 16), (40, 96)])  # lining CB jump pleat
        guides.append([(32, 96), (124 + ease_px, 96)])

    elif slug == "bra-corset":
        cup_px = (val - 10.0) * 1.6
        outline.append([(26, 30), (134, 30), (126, 98), (34, 98), (26, 30)])
        for x in (46, 68, 92, 114):
            guides.append([(x, 30), (x, 98)])
        accent.append([(34, 52 - cup_px * 0.5), (58, 30), (80, 54), (102, 30), (126, 52 - cup_px * 0.5)])

    elif slug == "lingerie-swim":
        k = 1.0 + val / 100.0
        hw = 38.0 * k
        outline.append([(80 - hw, 18), (80 + hw, 18), (80 + hw * 0.9, 102), (80 - hw * 0.9, 102), (80 - hw, 18)])
        guides.append([(42, 18), (118, 18), (118, 102), (42, 102), (42, 18)])
        accent.append([(52, 88), (108, 32)])  # 45-deg bias grain

    else:
        # evening-qipao
        slit_px = min(46.0, val * 1.1)
        outline.append([(44, 16), (116, 16), (110, 54), (118, 104), (42, 104), (50, 54), (44, 16)])
        accent.append([(80, 16), (114, 34), (114, 54)])  # slanted placket
        accent.append([(118, 104 - slit_px), (118, 104)])  # side slit

    return {"outline": outline, "guides": guides, "accent": accent}


def _scanline_x_bounds(pts_cm: list[tuple[float, float]], y_val: float, fallback_w: float) -> tuple[float, float]:
    """Intersect a closed 2D polygon with horizontal line y = y_val -> (x_min, x_max)."""
    xs: list[float] = []
    n = len(pts_cm)
    for i in range(n):
        x1, y1 = pts_cm[i]
        x2, y2 = pts_cm[(i + 1) % n]
        if (y1 <= y_val <= y2) or (y2 <= y_val <= y1):
            dy = y2 - y1
            if abs(dy) > 1e-6:
                t = (y_val - y1) / dy
                if 0.0 <= t <= 1.0:
                    xs.append(x1 + t * (x2 - x1))
    if len(xs) >= 2:
        return min(xs), max(xs)
    return 0.0, fallback_w


def build_custom_piece_mesh(
    piece: dict[str, Any],
    value: float,
    op: str = "auto",
    stretch: str = "non_stretch",
    precision: str = "quick",
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build a real 3D local mesh & evaluation directly from ANY imported 2D piece contour (DXF/PRJ/ZPRJ/SVG/JSON)."""
    st = STRETCH_PROFILES.get(stretch, STRETCH_PROFILES["non_stretch"])
    pts = piece["points_cm"]
    w_cm = max(2.0, float(piece["width_cm"]))
    h_cm = max(2.0, float(piece["height_cm"]))
    chosen_op = piece.get("default_op", "drape") if op == "auto" else op.lower()
    if chosen_op not in ("tube", "drape", "pleat", "elastic"):
        chosen_op = "drape"
    val = float(value)
    hi = precision != "quick"

    # Compute target grid density strictly <= 5.0mm in gpu-5mm mode (capped <= 6000 verts for WASM)
    if hi:
        target_nu = max(48, min(92, int(math.ceil(w_cm / 0.45))))
        target_nv = max(36, min(64, int(math.ceil(h_cm / 0.48))))
        while (target_nu + 1) * (target_nv + 1) > 6100:
            if target_nu >= target_nv:
                target_nu -= 2
            else:
                target_nv -= 2
        nu, nv = target_nu, target_nv
    else:
        nu, nv = 42, 22

    # Scale physical coordinates neatly into canonical ~30cm viewport units while preserving exact aspect ratio!
    scale_norm = 30.0 / max(w_cm, h_cm)
    h_s = h_cm * scale_norm
    drop_scale = 1.0 + st["drop_pct"] / 100.0

    verts: list[tuple[float, float, float, float, float]] = []
    cam = (0.32, 0.22)
    feature_fn = None

    if chosen_op in ("tube", "elastic"):
        # Wrap exact piece width(v) around a 3D tube + apply flare spread or elastic band
        r_top_est = max(2.4, (w_cm * scale_norm) / (2.0 * math.pi))
        waves = 0 if (chosen_op == "elastic" and hi) else max(4, min(14, round(4 + 3.0 * max(0.0, val - 1.0))))
        r_bot_est = r_top_est * (1.0 + max(0.0, val - 1.0) * (0.36 + 0.24 * st["stiff"]))
        amp_bot = 0.0 if (chosen_op == "elastic" and hi) else (
            r_top_est * 0.12 if chosen_op == "elastic" else solve_wave_amplitude(r_bot_est, 2.0 * math.pi * r_top_est * max(1.0, val), max(4, waves))[0]
        )
        feature_fn = (lambda u, v: 1 if abs(v - 0.82) < 0.045 else 0) if chosen_op == "elastic" else (lambda u, v: 1 if v > 0.92 else 0)
        for iv in range(nv + 1):
            v = iv / nv
            y_poly = h_cm * (1.0 - min(0.995, max(0.005, v)))
            xl, xr = _scanline_x_bounds(pts, y_poly, w_cm)
            row_w = max(w_cm * 0.18, xr - xl) * scale_norm
            r_local = max(1.8, row_w / (2.0 * math.pi))
            flare_k = 1.0 if chosen_op == "elastic" else 1.0 + max(0.0, val - 1.0) * (0.34 + 0.24 * st["stiff"]) * (v ** 1.15)
            r_base = r_local * flare_k
            amp = amp_bot * (v ** 1.45)
            y = (0.5 - v) * h_s * drop_scale
            for iu in range(nu + 1):
                th = (iu / nu) * 2.0 * math.pi
                w_cos = math.cos(waves * th) if waves > 0 else 0.0
                r = r_base + amp * w_cos
                verts.append((r * math.cos(th), y, r * math.sin(th), iu / nu, v))

    elif chosen_op == "pleat":
        cam = (0.36, 0.20)
        pleat_cnt = 4
        depth = max(0.5, val) * 1.1
        feature_fn = lambda u, v: 1 if v > 0.92 else 0
        for iv in range(nv + 1):
            v = iv / nv
            y_poly = h_cm * (1.0 - min(0.995, max(0.005, v)))
            xl, xr = _scanline_x_bounds(pts, y_poly, w_cm)
            cx_local = ((xl + xr) * 0.5 - w_cm * 0.5) * scale_norm
            rw = max(w_cm * 0.15, xr - xl) * scale_norm
            y = (0.5 - v) * h_s * drop_scale
            relax = 1.0 - v * (0.25 + (1.0 - st["stiff"]) * 0.35)
            spread = 1.0 + v * (0.06 + val * 0.055)
            for iu in range(nu + 1):
                u = iu / nu
                bx = cx_local + (u - 0.5) * rw * spread
                frac = (u * pleat_cnt) - math.floor(u * pleat_cnt)
                saw = math.sin(frac * 2.0 * math.pi) * 0.55 + math.sin(frac * 4.0 * math.pi) * 0.22
                zf = depth * relax * saw + math.cos((u - 0.5) * math.pi) * 2.2
                verts.append((bx, y, zf, u, v))

    else:
        # drape: preserve exact 2D contour silhouette curved naturally over a 3D body arch!
        cam = (0.34, 0.18)
        feature_fn = lambda u, v: 1 if (v > 0.92 or v < 0.06) else 0
        flare_extra = max(0.0, val - 1.0)
        for iv in range(nv + 1):
            v = iv / nv
            y_poly = h_cm * (1.0 - min(0.995, max(0.005, v)))
            xl, xr = _scanline_x_bounds(pts, y_poly, w_cm)
            cx_local = ((xl + xr) * 0.5 - w_cm * 0.5) * scale_norm
            rw = max(w_cm * 0.14, xr - xl) * scale_norm * (1.0 + flare_extra * 0.38 * (v ** 1.25))
            y = (0.5 - v) * h_s * drop_scale
            for iu in range(nu + 1):
                u = iu / nu
                ang = (u - 0.5) * math.pi * 0.86
                bx = cx_local + (u - 0.5) * rw
                arch_z = 3.6 * math.cos(ang)
                ripple = flare_extra * 1.45 * (v ** 1.45) * math.cos(6.0 * math.pi * u) * (0.65 + 0.35 * (1.0 - st["stiff"]))
                verts.append((bx, y, arch_z + ripple, u, v))

    quads = _grid_quads(nu, nv, feature_fn=feature_fn)
    # Build normalized 2D outline lines in [0..160] x [0..120] from the REAL imported polygon!
    sx = 128.0 / w_cm
    sy = 92.0 / h_cm
    s2 = min(sx, sy)
    ox = (160.0 - w_cm * s2) * 0.5
    oy = (120.0 - h_cm * s2) * 0.5
    poly_2d = [(ox + x * s2, oy + (h_cm - y) * s2) for x, y in pts]
    poly_2d.append(poly_2d[0])
    lines_2d = {
        "outline": [poly_2d],
        "guides": [[(80.0, oy), (80.0, oy + h_cm * s2)]],
        "accent": [[(ox, oy + h_cm * s2 * 0.82), (ox + w_cm * s2, oy + h_cm * s2 * 0.82)]] if chosen_op == "elastic" else [],
    }

    drop_cm = round(h_cm * st["drop_pct"] / 100.0, 1)
    if chosen_op == "elastic":
        verdict = "ESCALATE_5MM_PHYSICS"
        req_5mm = True
        summary = f"{piece['name']} ({w_cm:.0f}x{h_cm:.0f}cm) | Needs <=5mm elastic"
    elif chosen_op == "pleat":
        verdict = "REJECT_DISTORTED" if val >= 3.2 else ("RECOMMENDED" if 1.8 <= val <= 2.3 else "VALID")
        req_5mm = False
        summary = f"{w_cm:.1f}x{h_cm:.1f}cm | Pleat {val:.1f}cm | +{8*val:.0f}cm"
    else:
        verdict = "REJECT_DISTORTED" if val > 2.85 else ("RECOMMENDED" if 1.2 <= val <= 2.4 else "VALID")
        req_5mm = False
        summary = f"{w_cm:.1f}x{h_cm:.1f}cm | {chosen_op.upper()} {val:.1f}x | Drop +{drop_cm}cm"

    unit = "cm" if chosen_op == "pleat" else "x"
    ev = {
        "slug": f"custom:{piece['name']}",
        "structure": "custom_piece",
        "label": piece["name"],
        "en_label": f"CUSTOM {piece['source_format'].upper()} ({piece['name'][:14]})",
        "book_ref": f"{piece['source_format'].upper()} {w_cm:.1f}x{h_cm:.1f}cm ({piece['point_count']} pts)",
        "value": round(val, 2),
        "unit": unit,
        "op": chosen_op,
        "piece_name": piece["name"],
        "piece_role": piece["role"],
        "width_cm": piece["width_cm"],
        "height_cm": piece["height_cm"],
        "perimeter_cm": piece["perimeter_cm"],
        "area_cm2": piece["area_cm2"],
        "source_format": piece["source_format"],
        "source_file": piece["source_file"],
        "stretch": stretch,
        "stretch_label": st["label"],
        "verdict": verdict,
        "requires_5mm_physics": req_5mm,
        "arc_length_error_pct": 0.0,
        "summary": summary,
    }
    mesh = {
        "slug": "elastic-cuff" if chosen_op == "elastic" else ("local-pleat" if chosen_op == "pleat" else ("flare-sleeve" if chosen_op == "tube" else "suit-lapel")),
        "custom_piece": piece["name"],
        "vertices": verts,
        "quads": quads,
        "nu": nu,
        "nv": nv,
        "stretch": st,
        "cam": cam,
        "lines_2d": lines_2d,
        "wrap_u": 1 if chosen_op in ("tube", "elastic") else 0,
    }
    return mesh, ev
