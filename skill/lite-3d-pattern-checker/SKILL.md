---
name: lite-3d-pattern-checker
description: >-
  Run a standalone, zero-GPU, zero-avatar, zero-CLO3D lightweight 3D local
  pattern checker CLI (`check-garment --name {SLUG} --args {NUMBER}`), return
  rendered 2D+3D verification PNGs for AI agents, and bake interactive offline
  Atelier Lite Viewer HTML. Covers 5 local sweep/drape specials (flare sleeve,
  pleated collar, local pleat, 4-tier stretch hem drape, and fail-closed 5mm
  elastic shirring guard) plus all 14 special classic garment 3D structures
  from 《世界经典服装设计与纸样》 (dart transfer, collar stand, collarless
  contour, set-in sleeve cap, raglan pitch, hood draft, flared skirt, trouser
  5cm back crotch slope, princess seam, suit lapel, coat lining jumping pleat,
  bra/corset cup, negative-ease/45-deg bias, and qipao side slit). Make sure to
  use this skill whenever the user asks for `check-garment`, a lite 3D pattern
  checker, fast local 3D preview without heavy CLO3D, checking how much
  spread/flare/pleat/slit/slope a 2D pattern piece needs, or baking a local 3D
  pattern checker into Lite Viewer HTML.
---

# Lite 3D Pattern Checker (`lite-3d-pattern-checker` / `check-garment`)

A **100% standalone**, zero-dependency (Python 3.9+ stdlib + pure inline HTML5 Canvas 3D) local 3D garment pattern verification toolkit delivered in **all 3 versions**:
1. **CLI (`check-garment`)**: Input `--name {SLUG} --args {NUMBER}`, immediately returns a rendered **2D+3D verification PNG** (plus structured JSON verdict) that any AI Agent can read with `read_file`.
2. **Standalone Agent Skill**: Copy this skill folder anywhere; runs directly with Python 3.9+ and zero pip installs.
3. **Offline Baked HTML**: Zero-CDN interactive 3D playground (standalone HTML or idempotently injected into any Atelier Lite Viewer baked HTML).

## 1. Fast Agent CLI Loop (`check-garment`)

When an AI agent needs to visually check a local 2D-to-3D pattern parameter without spinning up heavy CLO 3D / GPU:

```bash
# 1. Inspect a single parameter -> returns rendered 2D+3D PNG path + verdict
check-garment --name flare-sleeve --args 2.2
check-garment --name dart-transfer --args 18
check-garment --name trouser-crotch --args 5.0
check-garment --name evening-qipao --args 28

# 2. Sweep 4 candidate values -> returns a 2x2 side-by-side comparison PNG
check-garment --name flare-sleeve --args 1.5,1.8,2.2,3.0

# 3. Verify fail-closed 5mm physics redline on elastic shirring
check-garment --name elastic-cuff --args 2.0

# 4. Machine-readable JSON output for automated loops
check-garment --name collar-stand --args 1.8 --json

# 5. List all 19 canonical slugs (+ textbook aliases)
check-garment --list
```

If `check-garment` is not on `PATH` yet, run the bundled zero-dependency script inside this skill directly:

```bash
python3 scripts/lite_pattern_checker.py --name flare-sleeve --args 2.2
```

**Agent Vision Verification Rule**: Always inspect the returned `IMAGE:` PNG file with your image-reading tool (`read_file`) before recommending a numeric parameter to the user, and NEVER override a fail-closed `ESCALATE_5MM_PHYSICS` verdict (`elastic-cuff` / `--has-elastic`).

## 2. All 19 Canonical Slugs (Local Specials + Classic Pattern Book Vol.1–4)

All 22 `$ask-pattern-design-book` `svgKey` names (both `kebab-case` and `snake_case`) are supported directly or via canonical alias:

| Group | Slug (`--name`) | Parameter (`--args`) | Book / Physics Gate |
| --- | --- | --- | --- |
| Local | `flare-sleeve` | Spread ratio `1.2–3.4x` (rec `2.0–2.4`) | Arc-length conserving bell waves; rejects `>2.85x` |
| Local | `pleated-collar` | Gather ratio `1.2–3.1x` (rec `1.7–2.25`) | Collar strip length & fold crowding guard |
| Local | `local-pleat` | Fold intake `1.0–3.6cm` (rec `1.8–2.3`) | 4-pleat Z-fold depth & overlap rejection (`>=3.2cm`) |
| Local | `hem-drape` | Hem ratio `1.1–2.4x` + `--stretch` | 4 stretch tiers (`无弹 / 微弹 / 中弹 / 高弹`) drop delta |
| Local | `elastic-cuff` | Elastic ratio `1.4–2.8x` | **Fail-closed `ESCALATE_5MM_PHYSICS` (`<=5mm` required)** |
| Vol.1–2 | `dart-transfer` | Dart angle `8–26 deg` (rec `14–20`) | Vol.1 Ch.7–8 p.140 — BP 360° cone depth & 0° conservation |
| Vol.1–2 | `collar-stand` | Collar rise `0.0–4.0cm` (rec `1.2–2.4`) | Vol.2 Ch.1/3 p.14 — Stand rise & 1.4cm cover-seam roll |
| Vol.1–2 | `collarless-contour` | Neck drop `4–18cm` (rec `7–12`) | Vol.2 Ch.2 p.3 — Collarless clavicle contour dart |
| Vol.1–2 | `sleeve-setin` | Cap fullness `1.0–2.4x` (rec `1.4–1.85`) | Vol.2 Ch.4/6 p.159 — Set-in cap height & ease `AS - AH` |
| Vol.1–2 | `sleeve-raglan` | Pitch angle `18–52 deg` (rec `28–40`) | Vol.2 Ch.7 p.216 — Raglan/kimono pitch & underarm gusset |
| Vol.1–2 | `hood-draft` | Hood height `30–42cm` (rec `35–38.5`) | Vol.2 Ch.8–11 p.261 — Cranial dome & shoulder-drag check |
| Vol.3–4 | `skirt-flare` | Flare ratio `1.2–3.4x` (rec `1.8–2.4`) | Vol.3 Ch.3 p.22 — Flared/tiered skirt hemline waves |
| Vol.3–4 | `trouser-crotch` | Back slope `3.5–6.5cm` (rec `4.6–5.4`) | Vol.3 Ch.4 p.70 — 5cm CB inward slope & 1cm crotch drop |
| Vol.3–4 | `dress-princess` | Waist intake `1.0–4.5cm` (rec `2.2–3.2`) | Vol.3 Ch.7–8 p.173 — Princess seam hourglass sculpting |
| Vol.3–4 | `suit-lapel` | Lapel width `5.0–11.0cm` (rec `6.5–9.0`) | Vol.3 Ch.9 p.213 — Shoulder pad lift & lapel roll |
| Vol.3–4 | `coat-outerwear` | Bust ease `10–32cm` (rec `16–26`) | Vol.4 Ch.2 p.316 — Coat layering ease & CB +2cm lining pleat |
| Vol.3–4 | `bra-corset` | Cup diff `10–22cm` (rec `13–18`) | Vol.4 Ch.4–5 p.388 — Dual-cup projection & boning ribs |
| Vol.3–4 | `lingerie-swim` | Ease `-20..+20%` (rec `-16..-6`) | Vol.4 Ch.6–10 p.423 — Negative ease & 45° bias drape |
| Vol.3–4 | `evening-qipao` | Slit height `15–45cm` (rec `24–34`) | Vol.4 Ch.11–12 p.543 — Mandarin collar & walking stride slit |

## 3. Bake Standalone HTML or Inject Into Atelier Lite Viewer

```bash
# Standalone zero-CDN offline interactive 3D playground (all 19 structures)
check-garment --bake ./lite-3d-pattern-checker-standalone.html --name flare-sleeve

# Idempotently inject the 局部快验 plugin into an existing Atelier Lite Viewer HTML
check-garment --bake ./atelier-lite-viewer-with-pattern-checker.html \
  --base-lite-viewer ./atelier-batch-compare-5cloths-offline.html
```

## 4. Verification Gate

```bash
python3 tests/verify_skill.py
```
