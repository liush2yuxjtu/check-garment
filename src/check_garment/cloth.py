"""Shared material profiles and rim geometry for local measurements."""
from __future__ import annotations

import math
from typing import Any

STRETCH_PROFILES: dict[str, dict[str, Any]] = {
    "non_stretch": {"label": "无弹", "en": "Non-Stretch", "tier": 4, "drop_pct": 0.0, "stiff": 0.85},
    "low_stretch": {"label": "微弹", "en": "Low-Stretch", "tier": 3, "drop_pct": 4.2, "stiff": 0.62},
    "mid_stretch": {"label": "中弹", "en": "Mid-Stretch", "tier": 2, "drop_pct": 9.5, "stiff": 0.40},
    "high_stretch": {"label": "高弹", "en": "High-Stretch", "tier": 1, "drop_pct": 16.8, "stiff": 0.22},
}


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
