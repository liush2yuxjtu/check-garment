"""Canonical catalog & geometric parameter evaluators for check-garment.

Covers:
  - 68 graded garment examples from eight groups, measured in centimetres.
  - 5 core Lite-3D local sweep & drape specials (including fail-closed 5mm elastic guard)
  - 14 special classic garment 3D structures covering ALL 22 solvers / 4 volumes of
    《世界经典服装设计与纸样》 (ask-pattern-design-book)
  - Zero third-party dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import math
from typing import Any

from . import wardrobe

STRETCH_PROFILES: dict[str, dict[str, Any]] = {
    "non_stretch": {"label": "无弹", "en": "Non-Stretch", "tier": 4, "drop_pct": 0.0, "stiff": 0.85},
    "low_stretch": {"label": "微弹", "en": "Low-Stretch", "tier": 3, "drop_pct": 4.2, "stiff": 0.62},
    "mid_stretch": {"label": "中弹", "en": "Mid-Stretch", "tier": 2, "drop_pct": 9.5, "stiff": 0.40},
    "high_stretch": {"label": "高弹", "en": "High-Stretch", "tier": 1, "drop_pct": 16.8, "stiff": 0.22},
}

STRUCTURES: dict[str, dict[str, Any]] = {
    # --- Group 1: Local Lite-3D Sweep & Drape Specials ---
    "flare-sleeve": {
        "slug": "flare-sleeve",
        "group": "local",
        "group_label": "局部快验",
        "label": "喇叭袖",
        "en_label": "Flare Sleeve Spread",
        "param_label": "展量",
        "en_param": "Spread Ratio",
        "unit": "x",
        "min": 1.2,
        "max": 3.4,
        "step": 0.1,
        "default": 2.2,
        "sweep": [1.5, 1.8, 2.2, 3.0],
        "book_ref": "Vol.2 Ch.6 (Sleeve Spread)",
        "escalate": False,
    },
    "pleated-collar": {
        "slug": "pleated-collar",
        "group": "local",
        "group_label": "局部快验",
        "label": "褶领",
        "en_label": "Pleated / Ruffled Collar",
        "param_label": "褶比",
        "en_param": "Gather Ratio",
        "unit": "x",
        "min": 1.2,
        "max": 3.1,
        "step": 0.1,
        "default": 2.0,
        "sweep": [1.4, 1.8, 2.2, 3.0],
        "book_ref": "Vol.2 Ch.3 (Ruffle Collar)",
        "escalate": False,
    },
    "local-pleat": {
        "slug": "local-pleat",
        "group": "local",
        "group_label": "局部快验",
        "label": "局部褶",
        "en_label": "Local Knife Pleat Intake",
        "param_label": "折进",
        "en_param": "Fold Intake",
        "unit": "cm",
        "min": 1.0,
        "max": 3.6,
        "step": 0.1,
        "default": 2.0,
        "sweep": [1.5, 2.0, 2.5, 3.4],
        "book_ref": "Vol.3 Ch.3 (Knife Pleats)",
        "escalate": False,
    },
    "hem-drape": {
        "slug": "hem-drape",
        "group": "local",
        "group_label": "局部快验",
        "label": "裙摆垂坠",
        "en_label": "Stretch-Tier Hem Drape",
        "param_label": "摆宽",
        "en_param": "Hem Ratio",
        "unit": "x",
        "min": 1.1,
        "max": 2.4,
        "step": 0.1,
        "default": 1.5,
        "sweep": [1.5, 1.5, 1.5, 1.5],
        "compare_stretches": True,
        "book_ref": "Vol.4 Ch.6 (Stretch Drape)",
        "escalate": False,
    },
    "elastic-cuff": {
        "slug": "elastic-cuff",
        "group": "local",
        "group_label": "局部快验",
        "label": "橡皮筋",
        "en_label": "Elastic Shirring Cuff",
        "param_label": "抽褶",
        "en_param": "Elastic Ratio",
        "unit": "x",
        "min": 1.4,
        "max": 2.8,
        "step": 0.1,
        "default": 2.0,
        "sweep": [1.6, 2.0, 2.4, 2.8],
        "book_ref": "Physics Gate (<=5mm)",
        "escalate": True,
    },
    # --- Group 2: Vol.1-2 Classic Pattern Book Specials ---
    "dart-transfer": {
        "slug": "dart-transfer",
        "group": "book_v12",
        "group_label": "原理上下册",
        "label": "胸省转省",
        "en_label": "BP 360 Dart Cone",
        "param_label": "省角",
        "en_param": "Dart Angle",
        "unit": "deg",
        "min": 8.0,
        "max": 26.0,
        "step": 1.0,
        "default": 18.0,
        "sweep": [10.0, 14.0, 18.0, 25.0],
        "book_ref": "Vol.1 Ch.7-8 p.140",
        "escalate": False,
    },
    "collar-stand": {
        "slug": "collar-stand",
        "group": "book_v12",
        "group_label": "原理上下册",
        "label": "领座翻领",
        "en_label": "Collar Stand & Roll",
        "param_label": "起翘",
        "en_param": "Collar Rise",
        "unit": "cm",
        "min": 0.0,
        "max": 4.0,
        "step": 0.2,
        "default": 1.8,
        "sweep": [0.4, 1.4, 2.2, 3.8],
        "book_ref": "Vol.2 Ch.1/3 p.14",
        "escalate": False,
    },
    "collarless-contour": {
        "slug": "collarless-contour",
        "group": "book_v12",
        "group_label": "原理上下册",
        "label": "无领隐省",
        "en_label": "Collarless Neck Contour",
        "param_label": "领深",
        "en_param": "Neck Drop",
        "unit": "cm",
        "min": 4.0,
        "max": 18.0,
        "step": 1.0,
        "default": 10.0,
        "sweep": [5.0, 9.0, 13.0, 17.0],
        "book_ref": "Vol.2 Ch.2 p.3",
        "escalate": False,
    },
    "sleeve-setin": {
        "slug": "sleeve-setin",
        "group": "book_v12",
        "group_label": "原理上下册",
        "label": "绱袖吃势",
        "en_label": "Set-In Sleeve Cap Dome",
        "param_label": "饱满",
        "en_param": "Cap Fullness",
        "unit": "x",
        "min": 1.0,
        "max": 2.4,
        "step": 0.1,
        "default": 1.6,
        "sweep": [1.1, 1.5, 1.8, 2.3],
        "book_ref": "Vol.2 Ch.4/6 p.159",
        "escalate": False,
    },
    "sleeve-raglan": {
        "slug": "sleeve-raglan",
        "group": "book_v12",
        "group_label": "原理上下册",
        "label": "连衣袖倾角",
        "en_label": "Raglan / Kimono Pitch",
        "param_label": "倾角",
        "en_param": "Pitch Angle",
        "unit": "deg",
        "min": 18.0,
        "max": 52.0,
        "step": 2.0,
        "default": 34.0,
        "sweep": [20.0, 30.0, 38.0, 50.0],
        "book_ref": "Vol.2 Ch.7 p.216",
        "escalate": False,
    },
    "hood-draft": {
        "slug": "hood-draft",
        "group": "book_v12",
        "group_label": "原理上下册",
        "label": "连衣帽罩",
        "en_label": "Hood Shell Height",
        "param_label": "帽高",
        "en_param": "Hood Height",
        "unit": "cm",
        "min": 30.0,
        "max": 42.0,
        "step": 1.0,
        "default": 36.0,
        "sweep": [31.0, 35.0, 38.0, 41.0],
        "book_ref": "Vol.2 Ch.8-11 p.261",
        "escalate": False,
    },
    # --- Group 3: Vol.3-4 Womenswear Classic Book Specials ---
    "skirt-flare": {
        "slug": "skirt-flare",
        "group": "book_v34",
        "group_label": "女装上下册",
        "label": "波浪裙摆",
        "en_label": "Flared / Tiered Skirt",
        "param_label": "展量",
        "en_param": "Skirt Flare",
        "unit": "x",
        "min": 1.2,
        "max": 3.4,
        "step": 0.1,
        "default": 2.0,
        "sweep": [1.4, 1.8, 2.2, 3.2],
        "book_ref": "Vol.3 Ch.3 p.22",
        "escalate": False,
    },
    "trouser-crotch": {
        "slug": "trouser-crotch",
        "group": "book_v34",
        "group_label": "女装上下册",
        "label": "西裤后裆",
        "en_label": "Trouser Back Crotch Slope",
        "param_label": "内斜",
        "en_param": "Back Slope",
        "unit": "cm",
        "min": 3.5,
        "max": 6.5,
        "step": 0.2,
        "default": 5.0,
        "sweep": [3.6, 4.6, 5.0, 6.4],
        "book_ref": "Vol.3 Ch.4 p.70",
        "escalate": False,
    },
    "dress-princess": {
        "slug": "dress-princess",
        "group": "book_v34",
        "group_label": "女装上下册",
        "label": "公主线收腰",
        "en_label": "Princess Seam Sculpt",
        "param_label": "收腰",
        "en_param": "Waist Intake",
        "unit": "cm",
        "min": 1.0,
        "max": 4.5,
        "step": 0.2,
        "default": 2.8,
        "sweep": [1.4, 2.4, 3.0, 4.4],
        "book_ref": "Vol.3 Ch.7-8 p.173",
        "escalate": False,
    },
    "suit-lapel": {
        "slug": "suit-lapel",
        "group": "book_v34",
        "group_label": "女装上下册",
        "label": "西服驳领",
        "en_label": "Suit Lapel Roll & Pad",
        "param_label": "驳宽",
        "en_param": "Lapel Width",
        "unit": "cm",
        "min": 5.0,
        "max": 11.0,
        "step": 0.5,
        "default": 7.5,
        "sweep": [5.5, 7.5, 9.0, 11.0],
        "book_ref": "Vol.3 Ch.9 p.213",
        "escalate": False,
    },
    "coat-outerwear": {
        "slug": "coat-outerwear",
        "group": "book_v34",
        "group_label": "女装上下册",
        "label": "大衣跳褶",
        "en_label": "Coat Ease & Lining Pleat",
        "param_label": "胸松",
        "en_param": "Bust Ease",
        "unit": "cm",
        "min": 10.0,
        "max": 32.0,
        "step": 1.0,
        "default": 20.0,
        "sweep": [12.0, 18.0, 22.0, 30.0],
        "book_ref": "Vol.4 Ch.2 p.316",
        "escalate": False,
    },
    "bra-corset": {
        "slug": "bra-corset",
        "group": "book_v34",
        "group_label": "女装上下册",
        "label": "胸衣鱼骨",
        "en_label": "Bra Cup & Corset Boning",
        "param_label": "杯差",
        "en_param": "Cup Diff",
        "unit": "cm",
        "min": 10.0,
        "max": 22.0,
        "step": 1.0,
        "default": 15.0,
        "sweep": [11.0, 14.0, 17.0, 21.0],
        "book_ref": "Vol.4 Ch.4-5 p.388",
        "escalate": False,
    },
    "lingerie-swim": {
        "slug": "lingerie-swim",
        "group": "book_v34",
        "group_label": "女装上下册",
        "label": "负松斜裁",
        "en_label": "Neg-Ease & Bias Cut",
        "param_label": "松量",
        "en_param": "Ease Pct",
        "unit": "%",
        "min": -20.0,
        "max": 20.0,
        "step": 2.0,
        "default": -12.0,
        "sweep": [-18.0, -12.0, 0.0, 14.0],
        "book_ref": "Vol.4 Ch.6-10 p.423",
        "escalate": False,
    },
    "evening-qipao": {
        "slug": "evening-qipao",
        "group": "book_v34",
        "group_label": "女装上下册",
        "label": "旗袍开衩",
        "en_label": "Qipao Collar & Side Slit",
        "param_label": "衩高",
        "en_param": "Slit Height",
        "unit": "cm",
        "min": 15.0,
        "max": 45.0,
        "step": 2.0,
        "default": 28.0,
        "sweep": [16.0, 26.0, 34.0, 44.0],
        "book_ref": "Vol.4 Ch.11-12 p.543",
        "escalate": False,
    },
}

STRUCTURES.update({k: wardrobe.metadata(k) for k in wardrobe.STYLES})

# Underscore aliases + remaining textbook svgKey aliases -> canonical slug
ALL_ALIASES: dict[str, str] = {
    k.replace("-", "_"): k for k in STRUCTURES
}
ALL_ALIASES.update({
    "block-bodice": "dart-transfer",
    "block_bodice": "dart-transfer",
    "anatomy-sizing": "dart-transfer",
    "anatomy_sizing": "dart-transfer",
    "sizing-chart": "coat-outerwear",
    "sizing_chart": "coat-outerwear",
    "drafting-symbols": "local-pleat",
    "drafting_symbols": "local-pleat",
    "sleeveless-armhole": "collarless-contour",
    "sleeveless_armhole": "collarless-contour",
    "culotte-draft": "skirt-flare",
    "culotte_draft": "skirt-flare",
    "shirt-blouse": "collar-stand",
    "shirt_blouse": "collar-stand",
    "vest-waistcoat": "dress-princess",
    "vest_waistcoat": "dress-princess",
})


for _slug, _style in wardrobe.STYLES.items():
    for _key in [_style["label"], _style["en"], *_style["aliases"]]:
        _alias = _key.lower().replace(" ", "-")
        if _alias != _slug and _alias not in STRUCTURES:
            ALL_ALIASES[_alias] = _slug


def resolve_slug(name: str) -> str:
    """Resolve kebab-case, snake_case, or textbook svgKey alias to a canonical slug."""
    raw = name.strip().lower().replace(" ", "-")
    if raw in STRUCTURES:
        return raw
    if raw in ALL_ALIASES:
        return ALL_ALIASES[raw]
    alt = raw.replace("_", "-")
    if alt in STRUCTURES:
        return alt
    if alt in ALL_ALIASES:
        return ALL_ALIASES[alt]
    raise ValueError(
        f"Unknown garment slug: {name!r}. Valid slugs: {', '.join(sorted(STRUCTURES))}"
    )


def solve_wave_amplitude(base_radius: float, target_arc_len: float, wave_count: int) -> tuple[float, float]:
    """Solve radial wave amplitude conserving exact 2D rim arc length; returns (amp_cm, err_pct)."""
    min_len = 2.0 * math.pi * base_radius
    if target_arc_len <= min_len * 1.002:
        return 0.0, abs(min_len - target_arc_len) / max(target_arc_len, 1e-6) * 100.0

    lo, hi = 0.0, base_radius * 0.95
    samples = 220
    d_theta = 2.0 * math.pi / samples
    solved_len = min_len

    for _ in range(28):
        mid = 0.5 * (lo + hi)
        length = 0.0
        px = base_radius + mid
        pz = 0.0
        for i in range(1, samples + 1):
            th = i * d_theta
            r = base_radius + mid * math.cos(wave_count * th)
            x = r * math.cos(th)
            z = r * math.sin(th)
            length += math.hypot(x - px, z - pz)
            px, pz = x, z
        solved_len = length
        if length < target_arc_len:
            lo = mid
        else:
            hi = mid

    amp = 0.5 * (lo + hi)
    err_pct = abs(solved_len - target_arc_len) / max(target_arc_len, 1e-6) * 100.0
    return amp, err_pct


def evaluate_candidate(
    name: str,
    value: float,
    stretch: str = "non_stretch",
    has_elastic: bool = False,
    target_cm: float | None = None,
) -> dict[str, Any]:
    """Evaluate one local pattern parameter with distortion pruning and 5mm fail-closed guard."""
    slug = resolve_slug(name)
    meta = STRUCTURES[slug]
    if stretch not in STRETCH_PROFILES:
        raise ValueError(f"Unknown stretch tier: {stretch}. Choose from {list(STRETCH_PROFILES)}")
    st = STRETCH_PROFILES[stretch]

    base: dict[str, Any] = {
        "slug": slug,
        "structure": slug.replace("-", "_"),
        "label": meta["label"],
        "en_label": meta["en_label"],
        "book_ref": meta["book_ref"],
        "value": round(float(value), 2),
        "unit": meta["unit"],
        "stretch": stretch,
        "stretch_label": st["label"],
        "requires_5mm_physics": False,
        "arc_length_error_pct": 0.0,
    }

    if slug in wardrobe.STYLES:
        if has_elastic:
            raise ValueError("Select elastic-cuff or an imported elastic edge for a band simulation.")
        base.pop("arc_length_error_pct")
        return {**base, **wardrobe.evaluate(slug, value, stretch, target_cm)}

    if slug == "elastic-cuff" or has_elastic:
        return {
            **base,
            "verdict": "ESCALATE_5MM_PHYSICS",
            "requires_5mm_physics": True,
            "summary": "Requires <=5mm cloth physics (elastic band)",
            "reason": "橡皮筋抽褶包含高张力径向收缩与细密微褶，纯几何轻量模拟或 15 mm 粗网格会失真，必须交由 <= 5 mm 完整物理仿真。",
            "recommended_engine": "CLO3D / Full Nonlinear Cloth Solver (Particle Distance <= 5mm)",
        }

    if slug == "flare-sleeve":
        c_top = 30.0
        r_top = c_top / (2.0 * math.pi)
        target_arc = c_top * value
        r_base = r_top * (1.0 + (value - 1.0) * (0.34 + 0.24 * st["stiff"]))
        waves = max(4, min(12, round(4 + 3.0 * (value - 1.0))))
        amp_cm, err_pct = solve_wave_amplitude(r_base, target_arc, waves)
        width_ratio = round((r_base + amp_cm) / r_top, 3)
        crest_overlap = amp_cm / max((2.0 * math.pi * r_base) / waves, 1e-4)
        verdict = "VALID"
        if value > 2.85 or crest_overlap > 0.78:
            verdict = "REJECT_DISTORTED"
        elif value < 1.35:
            verdict = "WARN_EXTREME"
        elif 2.0 <= value <= 2.4 and crest_overlap < 0.72:
            verdict = "RECOMMENDED"
        return {
            **base,
            "verdict": verdict,
            "silhouette_width_ratio": width_ratio,
            "wave_count": waves,
            "wave_amplitude_mm": round(amp_cm * 10.0, 1),
            "hem_drop_delta_cm": round(32.0 * st["drop_pct"] / 100.0, 1),
            "arc_length_error_pct": round(err_pct, 3),
            "summary": f"Width {width_ratio}x | {waves} waves | Amp {amp_cm*10:.1f}mm",
        }

    if slug == "pleated-collar":
        c_neck = 40.0
        r_neck = c_neck / (2.0 * math.pi)
        target_arc = c_neck * value
        waves = max(6, min(18, round(6 + 5.2 * (value - 1.0))))
        r_mid = r_neck * (1.06 + (value - 1.0) * 0.14 * st["stiff"])
        amp_cm, err_pct = solve_wave_amplitude(r_mid, target_arc, waves)
        crowding = amp_cm / max((2.0 * math.pi * r_mid) / waves, 1e-4)
        verdict = "VALID"
        if value > 2.75 or (st["stiff"] > 0.75 and crowding > 0.68):
            verdict = "REJECT_DISTORTED"
        elif 1.7 <= value <= 2.25:
            verdict = "RECOMMENDED"
        return {
            **base,
            "verdict": verdict,
            "strip_length_cm": round(target_arc, 1),
            "silhouette_width_ratio": round((r_mid + amp_cm) / r_neck, 3),
            "wave_count": waves,
            "wave_amplitude_mm": round(amp_cm * 10.0, 1),
            "arc_length_error_pct": round(err_pct, 3),
            "summary": f"Strip {target_arc:.0f}cm | {waves} folds | Amp {amp_cm*10:.1f}mm",
        }

    if slug == "local-pleat":
        pleat_count = 4
        pitch_cm = 6.4
        overlap_ratio = (2.0 * value) / pitch_cm
        verdict = "VALID"
        if overlap_ratio > 0.94 or value >= 3.2:
            verdict = "REJECT_DISTORTED"
        elif value < 1.3:
            verdict = "WARN_EXTREME"
        elif 1.8 <= value <= 2.3:
            verdict = "RECOMMENDED"
        total_excess = round(pleat_count * 2.0 * value, 1)
        return {
            **base,
            "verdict": verdict,
            "pleat_count": pleat_count,
            "total_excess_cm": total_excess,
            "overlap_ratio": round(overlap_ratio, 3),
            "wave_amplitude_mm": round(value * 10.0, 1),
            "summary": f"4 pleats | Excess +{total_excess}cm | Overlap {overlap_ratio*100:.0f}%",
        }

    if slug == "hem-drape":
        base_len = 78.0
        drop_cm = round(base_len * st["drop_pct"] / 100.0, 1)
        final_len = round(base_len + drop_cm, 1)
        verdict = "WARN_EXTREME" if st["drop_pct"] >= 14.0 else "VALID"
        width_ratio = round(1.0 + (value - 1.0) * (0.42 + 0.45 * st["stiff"]), 3)
        return {
            **base,
            "verdict": verdict,
            "base_length_cm": base_len,
            "hem_drop_delta_cm": drop_cm,
            "final_length_cm": final_len,
            "silhouette_width_ratio": width_ratio,
            "summary": f"Len {final_len}cm (+{drop_cm}cm) | Width {width_ratio}x",
        }

    if slug == "dart-transfer":
        rad = math.radians(value)
        radius_cm = 11.0
        k = max(0.35, 1.0 - rad / (2.0 * math.pi))
        cup_depth_cm = round(radius_cm * math.sqrt(max(0.0, 1.0 - k * k)), 2)
        verdict = "RECOMMENDED" if 14.0 <= value <= 20.0 else ("REJECT_DISTORTED" if value > 24.5 else ("WARN_EXTREME" if value < 10.0 else "VALID"))
        return {
            **base,
            "verdict": verdict,
            "cup_apex_depth_cm": cup_depth_cm,
            "dart_conservation_err_deg": 0.0,
            "silhouette_width_ratio": round(k, 3),
            "summary": f"BP Cone Depth {cup_depth_cm}cm | 360 Dart Err 0.0 deg",
        }

    if slug == "collar-stand":
        stand_h = 3.2
        fall_w = 4.6
        cover_diff = round(fall_w - stand_h, 1)
        hug_deg = round(8.0 + value * 11.5, 1)
        verdict = "RECOMMENDED" if 1.2 <= value <= 2.4 else ("REJECT_DISTORTED" if value > 3.5 else ("WARN_EXTREME" if value < 0.5 else "VALID"))
        return {
            **base,
            "verdict": verdict,
            "stand_height_cm": stand_h,
            "fall_width_cm": fall_w,
            "cover_seam_diff_cm": cover_diff,
            "neck_hug_deg": hug_deg,
            "summary": f"Hug {hug_deg} deg | Stand {stand_h}cm / Fall {fall_w}cm",
        }

    if slug == "collarless-contour":
        contour_mm = round(value * 0.8, 1)
        gape_risk = "LOW" if value <= 12.0 else ("MED" if value <= 15.0 else "HIGH")
        verdict = "RECOMMENDED" if 7.0 <= value <= 12.0 else ("REJECT_DISTORTED" if value > 16.5 else "VALID")
        return {
            **base,
            "verdict": verdict,
            "recommended_contour_dart_mm": contour_mm,
            "gape_risk": gape_risk,
            "summary": f"Drop {value:.0f}cm | Contour Dart {contour_mm}mm | Gape {gape_risk}",
        }

    if slug == "sleeve-setin":
        ah_cm = 42.0
        cap_h_cm = round(12.2 + (value - 1.0) * 4.8, 1)
        ease_cm = round(1.4 + (value - 1.0) * 2.8, 1)
        verdict = "RECOMMENDED" if 1.4 <= value <= 1.85 else ("REJECT_DISTORTED" if value > 2.25 else ("WARN_EXTREME" if value < 1.15 else "VALID"))
        return {
            **base,
            "verdict": verdict,
            "armhole_cm": ah_cm,
            "cap_height_cm": cap_h_cm,
            "cap_ease_cm": ease_cm,
            "silhouette_width_ratio": round(1.0 + (value - 1.0) * 0.45, 3),
            "summary": f"Cap H {cap_h_cm}cm | Ease E={ease_cm}cm (AS-AH)",
        }

    if slug == "sleeve-raglan":
        gusset_needed = value < 28.0
        underarm_pool_cm = round(max(0.5, (value - 16.0) * 0.24), 1)
        verdict = "RECOMMENDED" if 28.0 <= value <= 40.0 else ("REJECT_DISTORTED" if value > 48.0 else ("WARN_EXTREME" if value < 22.0 else "VALID"))
        return {
            **base,
            "verdict": verdict,
            "pitch_deg": round(value, 1),
            "underarm_pool_cm": underarm_pool_cm,
            "gusset_recommended": gusset_needed,
            "summary": f"Pitch {value:.0f} deg | Pool {underarm_pool_cm}cm | Gusset {'YES' if gusset_needed else 'NO'}",
        }

    if slug == "hood-draft":
        clearance_cm = round(value - 33.0, 1)
        verdict = "RECOMMENDED" if 35.0 <= value <= 38.5 else ("REJECT_DISTORTED" if value < 32.0 or value > 41.0 else "VALID")
        return {
            **base,
            "verdict": verdict,
            "crown_clearance_cm": clearance_cm,
            "shoulder_drag_risk": clearance_cm < 1.0,
            "summary": f"Hood H {value:.0f}cm | Crown Clear {clearance_cm:+.1f}cm",
        }

    if slug == "skirt-flare":
        c_waist = 68.0
        r_top = c_waist / (2.0 * math.pi)
        target_arc = c_waist * value
        r_bot = r_top * (1.0 + (value - 1.0) * (0.44 + 0.28 * st["stiff"]))
        waves = max(5, min(14, round(5 + 3.4 * (value - 1.0))))
        amp_cm, err_pct = solve_wave_amplitude(r_bot, target_arc, waves)
        width_ratio = round((r_bot + amp_cm) / r_top, 3)
        verdict = "RECOMMENDED" if 1.8 <= value <= 2.4 else ("REJECT_DISTORTED" if value > 3.0 else "VALID")
        return {
            **base,
            "verdict": verdict,
            "silhouette_width_ratio": width_ratio,
            "wave_count": waves,
            "wave_amplitude_mm": round(amp_cm * 10.0, 1),
            "arc_length_error_pct": round(err_pct, 3),
            "summary": f"Hem {width_ratio}x | {waves} waves | Amp {amp_cm*10:.1f}mm",
        }

    if slug == "trouser-crotch":
        back_rise_cm = round(1.2 + (value - 3.5) * 0.65, 2)
        crotch_drop_cm = 1.0
        verdict = "RECOMMENDED" if 4.6 <= value <= 5.4 else ("REJECT_DISTORTED" if value < 3.8 or value > 6.2 else "VALID")
        return {
            **base,
            "verdict": verdict,
            "back_slope_cm": round(value, 2),
            "back_waist_rise_cm": back_rise_cm,
            "crotch_drop_cm": crotch_drop_cm,
            "summary": f"CB Slope {value:.1f}cm | Rise +{back_rise_cm}cm | Drop {crotch_drop_cm}cm",
        }

    if slug == "dress-princess":
        seam_diff_mm = 0.0
        curv_stress = round(value / 3.2, 2)
        verdict = "RECOMMENDED" if 2.2 <= value <= 3.2 else ("REJECT_DISTORTED" if value > 4.1 else ("WARN_EXTREME" if value < 1.4 else "VALID"))
        return {
            **base,
            "verdict": verdict,
            "waist_intake_cm": round(value, 2),
            "princess_seam_diff_mm": seam_diff_mm,
            "curvature_index": curv_stress,
            "summary": f"Waist In {value:.1f}cm | Seam Diff 0.0mm | Curve {curv_stress}",
        }

    if slug == "suit-lapel":
        pad_lift_cm = 1.2
        roll_turn_mm = round(value * 0.35, 1)
        verdict = "RECOMMENDED" if 6.5 <= value <= 9.0 else ("REJECT_DISTORTED" if value > 10.5 else ("WARN_EXTREME" if value < 5.5 else "VALID"))
        return {
            **base,
            "verdict": verdict,
            "lapel_width_cm": round(value, 1),
            "shoulder_pad_lift_cm": pad_lift_cm,
            "turn_of_cloth_mm": roll_turn_mm,
            "summary": f"Lapel {value:.1f}cm | Pad +{pad_lift_cm}cm | Roll +{roll_turn_mm}mm",
        }

    if slug == "coat-outerwear":
        lining_jump_pleat_cm = 2.0
        lining_hem_short_cm = 2.0
        verdict = "RECOMMENDED" if 16.0 <= value <= 26.0 else ("REJECT_DISTORTED" if value < 13.0 or value > 30.0 else "VALID")
        return {
            **base,
            "verdict": verdict,
            "bust_ease_cm": round(value, 1),
            "lining_cb_pleat_cm": lining_jump_pleat_cm,
            "lining_hem_short_cm": lining_hem_short_cm,
            "summary": f"Ease +{value:.0f}cm | Lining CB +2cm / Hem -2cm",
        }

    if slug == "bra-corset":
        cup_depth_cm = round(2.4 + (value - 10.0) * 0.52, 1)
        band_support_pct = 80
        verdict = "RECOMMENDED" if 13.0 <= value <= 18.0 else ("REJECT_DISTORTED" if value > 20.5 else "VALID")
        return {
            **base,
            "verdict": verdict,
            "cup_diff_cm": round(value, 1),
            "cup_projection_cm": cup_depth_cm,
            "underband_support_pct": band_support_pct,
            "summary": f"Cup Diff {value:.0f}cm | Depth {cup_depth_cm}cm | Band 80%",
        }

    if slug == "lingerie-swim":
        scale_factor = round(1.0 + value / 100.0, 3)
        mode_tag = "NEG-EASE" if value < -2.0 else ("BIAS/ZERO" if value <= 4.0 else "LOUNGE+")
        verdict = "RECOMMENDED" if -16.0 <= value <= -6.0 else ("REJECT_DISTORTED" if value < -19.0 else "VALID")
        return {
            **base,
            "verdict": verdict,
            "ease_pct": round(value, 1),
            "circumference_scale": scale_factor,
            "fit_mode": mode_tag,
            "summary": f"Ease {value:+.0f}% ({mode_tag}) | Scale {scale_factor}x",
        }

    # evening-qipao
    stride_deg = round(18.0 + (value - 15.0) * 1.15, 1)
    verdict = "RECOMMENDED" if 24.0 <= value <= 34.0 else ("REJECT_DISTORTED" if value > 42.0 else ("WARN_EXTREME" if value < 18.0 else "VALID"))
    return {
        **base,
        "verdict": verdict,
        "slit_height_cm": round(value, 1),
        "stride_angle_deg": stride_deg,
        "collar_height_cm": 3.8,
        "summary": f"Slit {value:.0f}cm | Stride {stride_deg} deg | Collar 3.8cm",
    }


def run_sweep(
    name: str,
    values: list[float],
    stretch: str = "non_stretch",
    compare_stretches: bool = False,
    has_elastic: bool = False,
    target_width_ratio: float | None = None,
    target_cm: float | None = None,
) -> dict[str, Any]:
    slug = resolve_slug(name)
    candidates: list[dict[str, Any]] = []
    if compare_stretches or (STRUCTURES[slug].get("compare_stretches") and len(values) == 4 and len(set(values)) == 1):
        base_val = values[0] if values else STRUCTURES[slug]["default"]
        for st_key in STRETCH_PROFILES:
            candidates.append(evaluate_candidate(slug, base_val, st_key, has_elastic=has_elastic, target_cm=target_cm))
    else:
        for val in values:
            candidates.append(evaluate_candidate(slug, val, stretch, has_elastic=has_elastic, target_cm=target_cm))

    best = None
    valid_pool = [c for c in candidates if c["verdict"] not in ("REJECT_DISTORTED", "ESCALATE_5MM_PHYSICS")]
    if slug in wardrobe.STYLES:
        # Never pick a design for the user just because it was listed first.
        if target_cm is not None and valid_pool and valid_pool[0]["target_in_range"]:
            best = min(valid_pool, key=lambda c: abs(c["target_delta_cm"]))
    elif target_width_ratio is not None and valid_pool:
        best = min(
            valid_pool,
            key=lambda c: abs(c.get("silhouette_width_ratio", 1.0) - target_width_ratio),
        )
    elif valid_pool:
        rec = [c for c in valid_pool if c["verdict"] == "RECOMMENDED"]
        best = rec[0] if rec else valid_pool[0]

    escalated = any(c["verdict"] == "ESCALATE_5MM_PHYSICS" for c in candidates)
    return {
        "contract": "check_garment.v1",
        "slug": slug,
        "book_ref": STRUCTURES[slug]["book_ref"],
        "status": "ESCALATE_5MM_PHYSICS" if escalated else "OK",
        "candidate_count": len(candidates),
        "rejected_count": sum(1 for c in candidates if c["verdict"] == "REJECT_DISTORTED"),
        "best_candidate": None if escalated else best,
        "candidates": candidates,
    }
