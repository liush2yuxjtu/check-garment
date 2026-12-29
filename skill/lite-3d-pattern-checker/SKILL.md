---
name: lite-3d-pattern-checker
description: >-
  Run a dual-mode standalone local 3D garment pattern checker CLI (`check-garment --name {SLUG} --args {NUMBER}`),
  standalone Agent Skill, and offline baked HTML playground with BOTH:
  (1) CPU Quick mode (`--mode quick`, ~15mm fast geometry, ~60ms, fail-closed elastic guard) AND
  (2) GPU / WASM High-Precision <=5mm XPBD Physics mode (`--mode gpu-5mm`, real WebGPU WGSL compute/render +
  compiled 7.3 KB Rust `wasm32-unknown-unknown` binary + native Apple Metal GPU compute, simulating elastic
  shirring, stretch-tier gravity droop, and dense <=5mm folds). Covers 5 local sweep/drape specials plus all
  14 special classic 3D garment structures from 《世界经典服装设计与纸样》. Make sure to use this skill
  whenever the user asks for `check-garment`, a lite 3D pattern checker, CPU quick vs GPU/WASM 5mm precision
  comparison, elastic shirring 5mm verification, or baking into Atelier Lite Viewer HTML.
---

# Lite 3D Pattern Checker (`lite-3d-pattern-checker` / `check-garment` v0.3.0)

A **100% standalone**, zero-CDN, dual-precision local 3D garment pattern verification toolkit delivered in **all 3 versions** (CLI + Agent Skill + Offline Baked HTML) with **BOTH** execution tiers:

| Precision Tier | CLI Flag | HTML Toggle | Engine Under the Hood | Best For |
| --- | --- | --- | --- | --- |
| **CPU Quick (~15mm)** | `--mode quick` (default) | `快速` | Pure-Python / JS geometric solver (~750 quads, `<80ms`, zero GPU) | Instant parameter sweeps (`1.5..3.0x`), rapid silhouette pruning; fail-closed blocks `elastic-cuff` |
| **GPU / WASM 5mm XPBD** | `--mode gpu-5mm` | `5mm` | **Browser**: Real WebGPU (`WGSL` compute + depth-buffered render) → embedded **Rust `wasm32` (`cloth_xpbd_5mm.wasm`, 7.3 KB)**. **CLI**: Native **Apple Metal GPU** → **Rust WASM (`cloth_xpbd_5mm.wasm`)** → Python 5mm fallback (`<= 5.0 mm` particle spacing, `3,000–6,045` verts, `72–90` XPBD substeps) | **Elastic shirring (`elastic-cuff`)**, high-precision `<=5mm` cloth folds, strain inspection, final sign-off |

## 1. Dual-Mode Agent CLI Workflow (`check-garment`) — Presets + Your Own Patterns

### A. Input Your Own Pattern File (`.dxf`, ET CAD `.prj`, CLO 3D `.zprj` / `.zpac`, `.svg`, `.json`, `.csv`)

```bash
# Inspect all pieces inside any factory DXF, ET .prj, or CLO3D .zprj project
check-garment --input ./SP-DENIM-BLOUSE-01_M.dxf --list-pieces
check-garment --input ./MYZ1573F6MLZ.prj --list-pieces
check-garment --input ./design.zprj --list-pieces

# Check ONE real piece in 3D with CPU Quick or Apple Metal / Rust WASM <= 5mm XPBD!
check-garment --input ./SP-DENIM-BLOUSE-01_M.dxf --piece sleeve_M --args 2.1 --mode gpu-5mm
check-garment --input ./MYZ1573F6MLZ.prj --piece Sleeve_L --op elastic --args 2.0 --mode gpu-5mm
check-garment --input ./design.zprj --piece Front --op drape --args 1.5 --mode gpu-5mm

# 4-up sweep directly on your own imported piece
check-garment --input ./Vesper.zprj --piece C4 --op tube --args 1.4,1.8,2.2,2.9 --mode gpu-5mm
```

### B. Built-in Presets & Hardware Benchmark

```bash
# CPU Quick Mode (~12ms full PNG)
check-garment --name flare-sleeve --args 2.2 --mode quick
check-garment --name flare-sleeve --args 1.5,1.8,2.2,3.0 --mode quick
check-garment --name elastic-cuff --args 2.0 --mode quick          # -> ESCALATE_5MM_PHYSICS

# GPU / WASM <= 5.0 mm High-Precision XPBD Mode (Metal GPU ~1.5ms / Rust WASM ~3.6ms)
check-garment --name elastic-cuff --args 2.0 --mode gpu-5mm
check-garment --name elastic-cuff --args 2.0 --mode gpu-5mm --backend metal
check-garment --name elastic-cuff --args 2.0 --mode gpu-5mm --backend wasm
check-garment --bench
```

Standalone script fallback (works anywhere by copying this skill folder):

```bash
python3 scripts/lite_pattern_checker.py --name elastic-cuff --args 2.0 --mode gpu-5mm
```

**Agent Vision Rule**: Always inspect the returned `IMAGE:` PNG with `read_file` before reporting parameters. Use `--mode quick` for initial sweeps; automatically escalate to `--mode gpu-5mm` for `elastic-cuff`, high-stretch fabrics, or any `ESCALATE_5MM_PHYSICS` verdict.

## 2. Bake Offline HTML (Embedded Rust WASM + WebGPU WGSL + CPU Quick)

```bash
# Standalone offline interactive HTML (starts in Quick or 5mm mode; toggle live in top bar)
check-garment --bake ./lite-3d-pattern-checker-standalone.html --name flare-sleeve --precision quick
check-garment --bake ./lite-3d-pattern-checker-5mm.html --name elastic-cuff --precision gpu-5mm

# Idempotently inject into any Atelier Lite Viewer baked HTML
check-garment --bake ./atelier-lite-viewer-with-pattern-checker.html \
  --base-lite-viewer ./atelier-batch-compare-5cloths-offline.html
```

## 3. All 19 Canonical Slugs (5 Local Specials + 14 Classic Pattern Book Vol.1–4)

- **Local Specials**: `flare-sleeve`, `pleated-collar`, `local-pleat`, `hem-drape`, `elastic-cuff`
- **Vol.1–2 Classic Specials**: `dart-transfer`, `collar-stand`, `collarless-contour`, `sleeve-setin`, `sleeve-raglan`, `hood-draft`
- **Vol.3–4 Classic Specials**: `skirt-flare`, `trouser-crotch`, `dress-princess`, `suit-lapel`, `coat-outerwear`, `bra-corset`, `lingerie-swim`, `evening-qipao`
- All 22 `$ask-pattern-design-book` `svgKey` names (`snake_case` & `kebab-case`) resolve automatically.

## 4. Verification Gate

```bash
python3 tests/verify_skill.py
```
