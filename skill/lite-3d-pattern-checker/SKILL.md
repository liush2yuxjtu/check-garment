---
name: lite-3d-pattern-checker
description: >-
  Search garment categories, components, collars, sleeves and construction. Draft FreeSewing JS designs and individual pattern pieces. Find textbook references.
  Use check-garment to compare 68 example garment blocks across 8 families,
  inspect 19 local structures, or load a pattern piece. Produce measured
  drafting suggestions, a PNG, an offline 3D gallery, or a Lite Viewer plugin.
  Use quick geometry for silhouettes and local 5 mm physics for folds.
---

# Lite 3D Pattern Checker · 0.7.0

## Pattern atlas

Open **图谱** in any checker HTML or bake a page that opens directly there. The command line and the page share the same catalog, measurement checks and drawing engines. The HTML works offline. CLI drafting and numeric checks need Node.js 22+ on PATH. Python 3.9+ alone can search and bake the index.

```bash
check-garment --bake atlas.html --view atlas
check-garment --atlas --json
check-garment --axis V1 --json
check-garment --axis V5 --search 袖口
check-garment --item exp_slv_N02 --json
check-garment --search '领座' --kind fs-piece
check-garment --fs simon --list-pieces
check-garment --fs simon --piece collar --settings '{"measurements":{"neck":440}}' --pattern-out collar.json --json
check-garment --input collar.json --list-pieces
check-garment --fs simon --piece buttonPlacket --pattern-out placket.svg
check-garment --item S07 --measure '{"frontCap":21,"frontHole":20,"backCap":24,"backHole":22,"knit":true}' --json
check-garment --item v2_c6_s1_l6 --settings '{"params":{"capLift":0.573}}' --pattern-out sleeve.dxf
```

1. Search first. Use `--kind` for families, categories, garments, pieces, parts, sleeves, collars, crafts, operations, tags, local previews, designs, FreeSewing pieces and book entries. Run `--help` for exact names. Follow `links` for related examples. They can illustrate one feature of a category.
2. Use `--axis` to see the complete 278-tag index. Its 12 axes include 57 categories (V1), 37 neck details (V2), 36 sleeve and shoulder details (V3) and 67 construction details (V5). The 57 categories include C001–C057. The other 221 entries have kind `tag`. Use S02 for the two-piece sleeve and C02 for the V neckline. An unqualified N02 is ambiguous.
3. The 22 families organize examples. There are 68 adjustable garment blocks with 244 default piece entries, 19 local previews, 157 component terms, 19 sleeve types, 34 neckline and collar types, 184 craft entries and 27 drafting operations. Operations are references. The same idea can occur in several indexes.
4. Read the `fields` of an `--item` before providing `--measure`. Use net seam lengths in cm. Subtract intended gathers from the cap before testing ease. Supply explicit tolerances for spec checks. Read `status`, `missing` and `results`. PASS applies to the entered readings. A reference, missing inputs or incompatible limits remain UNVERIFIED. All atlas responses for a selection retain `fit_verified: false`.
5. Use `--fs` for the 74 designs in `@freesewing/collection` 4.11.0. These include blocks, accessories, toys and the Library examples. The 618 design-qualified definitions comprise 410 default drawings, 61 optional drawings (including 6 Library examples), 141 hidden dependencies and 6 calculation references. Respect the owning design in inherited keys such as `fs:simone/simon.collar`. A part can be hidden by the requested configuration. The stock sample model is only a starting point. Inspect `required` and `warnings`. Supply actual measurements in mm and shoulderSlope in degrees. Use FreeSewing option values, e.g. 0.15 for 15%.
6. Export original drawing paths as full-scale SVG. Use JSON for flattened closed contours in cm with Y up. One pattern piece may have several contours. Polly preview and Waralee mini are line drawings only. Check `omitted` before importing an entire design. Hidden references have no independent cut. Review fold lines, cut counts, notches, allowances and assembly separately before cutting.
7. The 2009 edition of 《世界经典服装设计与纸样》 supplies the volume, printed page and PDF page index for 44 chapters and 705 sections. Its 22 families of illustrative drafts use default body values of 160/84/68/90/38 cm (height/bust/waist/hip/backLen). SVG and DXF are in mm. Related sections may reuse the same geometry. Geometry checks apply to the drawn contours. They cannot verify sewing or fit. No scanned pages or textbook paragraphs are bundled.


## Local drafting guidance

Start with a **net** pattern with a single straight free edge at the bottom. Read each piece name with `--list-pieces`. A band must be a separate strip. Provide the local body girth only for a sleeve resting on the arm. Measure in millimetres.

```bash
check-garment --input top.dxf --piece sleeve_M --guide-mm 265 --arm-mm 239 --stretch mid_stretch --backend wasm --json
check-garment --input blouse.dxf --piece sleeve_M --band-piece cuff_band_M --guide-mm 240 --stretch mid_stretch --out band.png --json
```

The local solver reads the free rim. For a band it includes a material-dependent share of the difference between the sleeve join and the band. The contact approximation offsets a convex arm section by 4 mm. These assumptions require fitting validation. A positive `delta_mm` enlarges the net opening. Resize both joined edges in proportion. Follow `action` and `reason` before cutting. A hold means keep the baseline. It does not certify the fit.

For a half front add `--armhole-points-mm HX HY AX AY` with shoulder-neck and underarm outline vertices in millimetres from the lower left, Y up. The unsupported local drape gives a diagnostic only. The checker holds the baseline until a supported torso can be assessed.

In the offline viewer import the sleeve, select it and open **袖口**. Choose a separate band when present. Enter the finished circumference and optional local arm girth. The exported receipt includes the guidance for that piece and material. The sleeve probe uses the original net dimensions with WASM. Preview slider changes do not rescale the net pattern.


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
