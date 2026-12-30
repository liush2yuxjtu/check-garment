---
name: lite-3d-pattern-checker
description: >-
  Use check-garment to compare 68 example garment blocks across 8 families,
  inspect 19 local structures, or load a pattern piece. Produce measured
  drafting suggestions, a PNG, an offline 3D gallery, or a Lite Viewer plugin.
  Use quick geometry for silhouettes and local 5 mm physics for folds.
---

# Lite 3D Pattern Checker · 0.6.0

## Garment blocks

1. Read the list with `check-garment --garments --json`.
2. Match the requested garment to a label or slug. Check its adjustable measurement and range.
3. Compare the four sizes at one scale using `--args sweep`.
4. Use `--target-cm` only for a known finished measurement. A positive delta means add length or width.
5. Inspect the PNG. Review the chosen measurement against the reference before exporting a block.

```bash
check-garment --group dresses
check-garment --name wide-leg-pants --args sweep --target-cm 80 --out pants.png --json
check-garment --name 阔腿裤 --args 80 --pattern-out pants.json --out chosen.png --json
check-garment --input pants.json --list-pieces
check-garment --name puff-dress --args 29 --mode gpu-5mm --json
check-garment --bake wardrobe.html
```

Use `python3 scripts/lite_pattern_checker.py` in place of `check-garment` inside the standalone skill.
Use one of `tops`, `shirts`, `knits`, `outerwear`, `skirts`, `dresses`, `pants`, or `onepiece` with `--group`.

Each example adjusts one finished dimension in cm. The other measurements are illustrative.
The 2D outlines omit seam allowances. Check the selected `measurement`, `target_delta_cm`, and `target_in_range`.
Without a target or outside the range, leave the selection open.
The 3D silhouette uses graded sections. In garment mode, the 5 mm solver runs only on the highlighted region.
Report the actual backend and the tested region. Keep `fit_verified` false.
Use a matched avatar, seams and native CLO simulation for full fit, pressure or collision decisions.
Check imported files one piece at a time. A block import restores its flat pieces.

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

Inspect the rendered PNG before reporting parameters. Start local sweeps with `--mode quick`. Use `--mode gpu-5mm` for elastic shirring and any `ESCALATE_5MM_PHYSICS` result.

## 2. Bake Offline HTML (Embedded Rust WASM + WebGPU WGSL + CPU Quick)

```bash
# Standalone offline interactive HTML (starts in Quick or 5mm mode; toggle live in top bar)
check-garment --bake ./lite-3d-pattern-checker-standalone.html --name flare-sleeve --precision quick
check-garment --bake ./lite-3d-pattern-checker-5mm.html --name elastic-cuff --precision gpu-5mm

# Idempotently inject into any Atelier Lite Viewer baked HTML
check-garment --bake ./atelier-lite-viewer-with-pattern-checker.html \
  --base-lite-viewer ./atelier-batch-compare-5cloths-offline.html
```

## 3. 19 Local Structures (5 Local Specials + 14 Classic Pattern Book Vol.1–4)

- **Local Specials**: `flare-sleeve`, `pleated-collar`, `local-pleat`, `hem-drape`, `elastic-cuff`
- **Vol.1–2 Classic Specials**: `dart-transfer`, `collar-stand`, `collarless-contour`, `sleeve-setin`, `sleeve-raglan`, `hood-draft`
- **Vol.3–4 Classic Specials**: `skirt-flare`, `trouser-crotch`, `dress-princess`, `suit-lapel`, `coat-outerwear`, `bra-corset`, `lingerie-swim`, `evening-qipao`
- All 22 `$ask-pattern-design-book` `svgKey` names (`snake_case` & `kebab-case`) resolve automatically.

## 4. Verification Gate

```bash
python3 tests/verify_skill.py
```
