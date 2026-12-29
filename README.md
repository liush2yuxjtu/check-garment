# check-garment

> **Zero-dependency, zero-GPU, zero-avatar, zero-CLO3D** local 3D garment pattern checker — shipped in **all 3 versions**:
> 1. **CLI (`check-garment`)** — Input `--name {SLUG} --args {NUMBER}`, get an instant rendered **2D + 3D verification PNG** + structured JSON verdict for AI Agents & patternmakers.
> 2. **Standalone Agent Skill (`skill/lite-3d-pattern-checker/`)** — Drop into `.agents/skills/` or `.cursor/skills/`; runs anywhere with Python 3.9+ stdlib.
> 3. **Offline Baked HTML (`dist/check-garment-playground.html`)** — Single-file, zero-CDN interactive 3D playground (plus idempotent plugin injector for Atelier Lite Viewer baked HTML).

Covers **5 core Lite-3D local sweep/drape specials** (including a fail-closed `<= 5mm` physics redline for elastic shirring) plus **all 14 special classic 3D garment structures** (and all 22 `svgKey` aliases) from *Classic World Garment Design & Patternmaking* (`《世界经典服装设计与纸样》`, Vol. 1–4).

---

## Visual Examples (Rendered by `check-garment` Pure-Python CLI)

| Single Parameter Check (`flare-sleeve --args 2.2`) | 4-Up Sweep Comparison (`--args 1.5,1.8,2.2,3.0`) |
| --- | --- |
| ![Flare Sleeve 2.2x](examples/flare-sleeve_2.2.png) | ![Flare Sleeve Sweep](examples/flare-sleeve_sweep.png) |

| Classic Trouser Back Crotch (`trouser-crotch --args 5.0`) | Qipao Collar & Side Slit (`evening-qipao --args 28`) |
| --- | --- |
| ![Trouser Crotch 5.0cm](examples/trouser-crotch_5.0.png) | ![Evening Qipao 28cm](examples/evening-qipao_28.png) |

| BP 360° Dart Cone (`dart-transfer --args 18`) | Fail-Closed `<=5mm` Physics Gate (`elastic-cuff --args 2.0`) |
| --- | --- |
| ![Dart Transfer 18 deg](examples/dart-transfer_18.png) | ![Elastic Cuff Escalation](examples/elastic-cuff_2.0.png) |

---

## Quick Start

### 1. Install CLI (Python 3.9+, zero dependencies)

```bash
pip install .
# or with uv:
uv tool install .
```

### 2. Run `check-garment --name {SLUG} --args {NUMBER}`

```bash
# Single local 2D + 3D verification PNG (~100ms, zero GPU)
check-garment --name flare-sleeve --args 2.2

# 4-up comparison sheet PNG (automatically flags distorted extremes)
check-garment --name flare-sleeve --args 1.5,1.8,2.2,3.0

# Classic Patternmaking Vol.1-4 special structures
check-garment --name dart-transfer --args 18
check-garment --name collar-stand --args 1.8
check-garment --name trouser-crotch --args 5.0
check-garment --name coat-outerwear --args 20
check-garment --name evening-qipao --args 28

# Fail-closed 5mm physics gate (never fakes a green pass on elastic shirring)
check-garment --name elastic-cuff --args 2.0

# Machine-readable JSON for AI Agents (includes `image_path` + `verdict`)
check-garment --name flare-sleeve --args 2.2 --json

# List all 19 canonical slugs (+ textbook aliases)
check-garment --list
```

### 3. Bake Offline Interactive HTML

```bash
# Standalone zero-CDN offline 3D playground (double-click to play)
check-garment --bake ./check-garment-playground.html --name flare-sleeve

# Inject the interactive plugin into any existing Atelier Lite Viewer baked HTML
check-garment --bake ./atelier-with-checker.html --base-lite-viewer ./atelier-lite-viewer.html
```

---

## Supported Garment Slugs (19 Canonical + All 22 Classic Textbook Keys)

| Group | `--name` Slug | `--args` Parameter | Default | Reference / Gate |
| --- | --- | --- | --- | --- |
| Local | `flare-sleeve` | Spread ratio `1.2..3.4x` | `2.2` | Arc-length conserving bell waves; rejects `>2.85x` |
| Local | `pleated-collar` | Gather ratio `1.2..3.1x` | `2.0` | Collar strip length & fold crowding guard |
| Local | `local-pleat` | Fold intake `1.0..3.6cm` | `2.0` | 4-pleat Z-fold depth & overlap rejection |
| Local | `hem-drape` | Hem ratio `1.1..2.4x` | `1.5` | 4-tier stretch gravity elongation (`--stretch`) |
| Local | `elastic-cuff` | Elastic ratio `1.4..2.8x` | `2.0` | **Fail-closed `ESCALATE_5MM_PHYSICS`** |
| Vol.1–2 | `dart-transfer` | Dart angle `8..26 deg` | `18` | Vol.1 Ch.7–8 p.140 — BP 360° cone depth |
| Vol.1–2 | `collar-stand` | Collar rise `0..4 cm` | `1.8` | Vol.2 Ch.1/3 p.14 — Stand rise & leaf roll |
| Vol.1–2 | `collarless-contour` | Neck drop `4..18 cm` | `10` | Vol.2 Ch.2 p.3 — Collarless clavicle contour dart |
| Vol.1–2 | `sleeve-setin` | Cap fullness `1.0..2.4x` | `1.6` | Vol.2 Ch.4/6 p.159 — Cap height & ease `AS - AH` |
| Vol.1–2 | `sleeve-raglan` | Pitch angle `18..52 deg` | `34` | Vol.2 Ch.7 p.216 — Raglan/kimono pitch & gusset |
| Vol.1–2 | `hood-draft` | Hood height `30..42 cm` | `36` | Vol.2 Ch.8–11 p.261 — Cranial dome & drag check |
| Vol.3–4 | `skirt-flare` | Flare ratio `1.2..3.4x` | `2.0` | Vol.3 Ch.3 p.22 — Flared/tiered skirt waves |
| Vol.3–4 | `trouser-crotch` | Back slope `3.5..6.5 cm` | `5.0` | Vol.3 Ch.4 p.70 — 5cm CB inward slope & 1cm drop |
| Vol.3–4 | `dress-princess` | Waist intake `1.0..4.5 cm` | `2.8` | Vol.3 Ch.7–8 p.173 — Princess seam hourglass |
| Vol.3–4 | `suit-lapel` | Lapel width `5..11 cm` | `7.5` | Vol.3 Ch.9 p.213 — Pad lift & lapel roll |
| Vol.3–4 | `coat-outerwear` | Bust ease `10..32 cm` | `20` | Vol.4 Ch.2 p.316 — Layering ease & CB +2cm pleat |
| Vol.3–4 | `bra-corset` | Cup diff `10..22 cm` | `15` | Vol.4 Ch.4–5 p.388 — Cup projection & boning |
| Vol.3–4 | `lingerie-swim` | Ease `-20..+20 %` | `-12` | Vol.4 Ch.6–10 p.423 — Negative ease & 45° bias |
| Vol.3–4 | `evening-qipao` | Slit height `15..45 cm` | `28` | Vol.4 Ch.11–12 p.543 — Mandarin collar & slit |

All `snake_case` variants and remaining textbook keys (`block_bodice`, `anatomy_sizing`, `sizing_chart`, `drafting_symbols`, `sleeveless_armhole`, `culotte_draft`, `shirt_blouse`, `vest_waistcoat`) are automatically resolved.

---

## Using With AI Agents

1. Copy [`skill/lite-3d-pattern-checker/`](skill/lite-3d-pattern-checker/) into your `.agents/skills/` or `.cursor/skills/` directory.
2. The agent runs `check-garment --name <slug> --args <number> --json`, reads `image_path` directly with its vision tool, checks `verdict`, and stops immediately if `requires_5mm_physics: true`.

---

## Verification

```bash
python3 -m unittest discover -s tests -v
python3 skill/lite-3d-pattern-checker/tests/verify_skill.py
```

## License

MIT
