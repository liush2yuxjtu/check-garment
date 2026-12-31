# check-garment 0.10.0

Install with `python3 -m pip install .`. Open the [live 80-piece garment-impact workbench](https://liush2yuxjtu.github.io/check-garment/), [download the offline 80-piece workbench](https://raw.githubusercontent.com/liush2yuxjtu/check-garment/main/dist/check-garment-real80-impact.html), or [download the offline pattern atlas](https://raw.githubusercontent.com/liush2yuxjtu/check-garment/main/dist/check-garment-atlas.html).

## 80-piece garment-impact workbench (0.10)

Open [https://liush2yuxjtu.github.io/check-garment/](https://liush2yuxjtu.github.io/check-garment/) or [dist/check-garment-real80-impact.html](dist/check-garment-real80-impact.html) offline. Select any of the 80 factory ETCAD pattern pieces to pair the real garment photo and highlighted garment zone beside the original DXF sheet and live 3D piece. Scrub the slider or click the three consequence buttons to compare the low extreme, reference value and high extreme across 12 physically driven parameter operators (hem/leg flare, sleeve fullness, ruffle ratio, rib tension ratio, collar roll width, facing understitch, contrast panel width, placket width, pocket gusset depth, lining jumping pleat, chest gather ratio and strap length). Drag and drop your own `.dxf` or ETCAD `.prj` files to inspect custom pieces locally. Run `node tools/real80/test_real80_counterfactual.cjs` to verify zero external URLs and 80/80 counterfactual mesh sensitivity. Full-garment wear pressure and CLO 3D cloth simulation remain separate steps.

## Agent measurements

```bash
check-garment pieces --input top.dxf
check-garment measure --input top.dxf --piece sleeve_M
check-garment measure --input top.dxf --piece sleeve_M --arm-mm 239 --stretch mid_stretch --backend wasm
check-garment measure --input blouse.dxf --piece sleeve_M --band-piece cuff_band_M --out cuff.png
```

The caller supplies one net pattern. Use the exact piece name from `pieces`. The free edge must be a continuous horizontal segment at the bottom. Pass a separate cuff strip with `--band-piece`. Provide `--arm-mm` only where the opening rests on the arm. For a front armhole use `--armhole-points-mm HX HY AX AY` with the shoulder-neck point and underarm vertex in mm from the lower left of the front half, Y up.

Read one JSON object on stdout. Check the exit code, `input_sha256`, `contract` and `measurement.physics.converged` before using a result. The contract `check_garment.measure.v1` returns lengths in mm. `flat_mm` measures the net pattern. `observed_mm` estimates local drape. Read `limitations` along with the estimate. Contact uses a 4 mm offset on a convex arm section. Band transfer depends on the chosen stretch profile. An unsupported front panel cannot predict shoulder placement.

The calling agent sets the target, drafts alternatives and decides which pattern to use. Keep those decisions outside the tool. Full-garment fitting and validation are separate steps. No gallery, network, CLO project or benchmark is required. Python 3.9+ supports CPU operation. WASM uses Node.js. Only `--out` writes a PNG.

Version 0.8 replaces `--guide-mm` with `measure`. Remove the target argument and read `measurement`. The command supplies no edit amount or ranking. The optional HTML viewer shows the net opening and estimated circumference under **袖口**.


Build a compact agent skill with `python3 tools/package_skill.py --agent-only --out agent.zip`. The complete package also accepts the older preview flags. Run `check-garment preview --help` for these options.

## Pattern atlas

Open **图谱** in any checker HTML or bake a page that opens directly there. The command line and the page share the same catalog, measurement checks and drawing engines. The HTML works offline. CLI drafting and numeric checks need Node.js 22+ on PATH. Python 3.9+ alone can search and bake the index.

```bash
check-garment --bake atlas.html --view atlas
check-garment --atlas --json
check-garment --kind sample --search 贴袋 --json
check-garment --item P05-03 --settings '{"measurements":{"width":145,"height":180}}' --pattern-out pocket.dxf --json
check-garment --item sample:P05-03 --pattern-out pocket.svg --json
check-garment --kind inspection --json
check-garment --item K01-03 --json
check-garment --item K01-03 --measure '{"dx":3,"dy":4,"limit":5,"motif":true}' --json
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

1. Search first. Use `--kind` for families, categories, garments, pieces, parts, samples, sleeves, collars, crafts, operations, tags, local previews, designs, FreeSewing pieces and book entries. Run `check-garment preview --help` for exact names. Follow `links` for related examples. They can illustrate one feature of a category.
2. Use `--axis` to see the complete 278-tag index. Its 12 axes include 57 categories (V1), 37 neck details (V2), 36 sleeve and shoulder details (V3) and 67 construction details (V5). The 57 categories include C001–C057. The other 221 entries have kind `tag`. Use S02 for the two-piece sleeve and C02 for the V neckline. An unqualified N02 is ambiguous.
3. The 22 families organize examples. There are 68 adjustable garment blocks with 244 default piece entries, 19 local previews, 157 component terms, 19 sleeve types, 34 neckline and collar types, 184 craft entries and 27 drafting operations. Operations are references. The same idea can occur in several indexes.
4. Read the `fields` of an `--item` before providing `--measure`. Use the unit on each field. Net seam pairs use cm. Subtract intended gathers from the cap before testing ease. Supply explicit tolerances for spec checks. Read `status`, `missing` and `results`. PASS applies to the entered readings. A reference, missing inputs or incompatible limits remain UNVERIFIED. All atlas responses for a selection retain `fit_verified: false`.
5. Use `--fs` for the 74 designs in `@freesewing/collection` 4.11.0. These include blocks, accessories, toys and the Library examples. The 618 design-qualified definitions comprise 410 default drawings, 61 optional drawings (including 6 Library examples), 141 hidden dependencies and 6 calculation references. Respect the owning design in inherited keys such as `fs:simone/simon.collar`. A part can be hidden by the requested configuration. The stock sample model is only a starting point. Inspect `required` and `warnings`. Supply actual measurements in mm and shoulderSlope in degrees. Use FreeSewing option values, e.g. 0.15 for 15%.
6. Export original drawing paths as full-scale SVG. Use JSON for flattened closed contours in cm with Y up. One pattern piece may have several contours. Polly preview and Waralee mini are line drawings only. Check `omitted` before importing an entire design. Hidden references have no independent cut. Review fold lines, cut counts, notches, allowances and assembly separately before cutting.
7. The 2009 edition of 《世界经典服装设计与纸样》 supplies the volume, printed page and PDF page index for 44 chapters and 705 sections. Its 22 families of illustrative drafts use default body values of 160/84/68/90/38 cm (height/bust/waist/hip/backLen). SVG and DXF are in mm. Related sections may reuse the same geometry. Geometry checks apply to the drawn contours. They cannot verify sewing or fit. No scanned pages or textbook paragraphs are bundled.

### Component samples and inspection records

Each of the 157 component terms links to a drawing. 77 point to existing pieces. The other 80 have an adjustable study. Use the part ID to keep the specification check or its `sample:` ID for the drawing alone. Set the bounding width and height in mm (5–5000). The example scales as a whole. Check its material, grain, cut count and note. A positioning mark or a trim study can illustrate just one local detail. All examples omit seam allowance and use illustrative sizes.

In 图谱 select 部件样片 or search for a part. Edit 宽 and 高 for immediate redrawing. 导出样片 saves a scale drawing (SVG), a net outline with open guides (DXF layers 1 and 5, mm), or a single-piece contour (JSON, cm, Y up). 试单片 opens a local preview. Verify adjacent seams and actual ease before making a production pattern.

All 184 crafts accept readings. Choose 工艺记录 or use `--kind inspection` to see the 47 record forms. The standalone atlas accepts `#sample` and `#inspection` as starting views. The 47 inspection forms cover operations such as pattern matching, dart transfer, fusing, pull tests and needle detection. Supply the specification limits and actual readings from the same order. Use true and false for boolean fields. Missing readings keep the result UNVERIFIED. Invalid inputs return a command error. PASS and FAIL apply only to that record. For example, the offsets 3 and 4 mm above reach the inclusive 5 mm limit. A 4.1 mm vertical offset exceeds it. No result constitutes a physical test, safety release or fit approval.

### Verify the 80 studies and 47 inspection forms

Run `node tests/atlas-components.cjs` for field boundaries and resized examples. Run `python3 tests/export-components.py proof` for 240 CLI exports with dimension readback and 141 craft cases. With Playwright and Chromium installed, run `node tests/browser-components.cjs atlas.html proof` for the corresponding offline controls, downloads and re-import.

### Rebuild the FreeSewing assets

From `tools/freesewing` run `npm ci` and `npm run build`. The lockfile pins the collection and build tool. The bundle keeps the MIT notices and design credits. From the repository root run `node tests/atlas-all.cjs` for the complete configured part inventory. Run `node tests/browser-atlas.cjs atlas.html proof` with Playwright and Chromium installed for the offline round trip.

## Garment blocks

Compare **68 garment styles** in an offline 3D gallery. Each style has one adjustable finished dimension in centimetres and four examples shown at a common scale. The original **19 local structures** and single-piece imports are also available.

```bash
python3 -m pip install .
check-garment --bake wardrobe.html
check-garment --garments --json
check-garment --group pants
check-garment --name wide-leg-pants --args sweep --target-cm 80 --out comparison.png --json
check-garment --name 阔腿裤 --args 80 --pattern-out trousers.json --out single.png --json
check-garment --input trousers.json --list-pieces
check-garment --name puff-dress --args 29 --mode gpu-5mm --json
```

Open the HTML and search by Chinese or English name. Select a garment, rotate it, adjust the slider, or pick a size from the comparison. Tap the flat diagram to expand it. Export a single selection to save the measurements and outlines. Importing that file loads the individual pieces.

| Group | Styles | Examples |
| --- | ---: | --- |
| `tops` | 8 | Crew tee, camisole, polo |
| `shirts` | 8 | Camp shirt, puff blouse, wrap top |
| `knits` | 8 | Hoodie, cardigan, poncho |
| `outerwear` | 8 | Trench coat, blazer, puffer jacket |
| `skirts` | 8 | Pleated, circle and tiered skirts |
| `dresses` | 10 | Slip dress, mermaid gown, qipao |
| `pants` | 12 | Jeans, culottes, shorts |
| `onepiece` | 6 | Jumpsuit, romper, coverall |

### Reading a result

Use the `measurement` field to identify the finished dimension. The other values are examples. For a leg opening of 80 cm the closest preset is 78 cm. The remaining 2 cm corresponds to 1 cm each on the front and back hem widths of one leg. The CLI only selects a closest candidate for an explicit target inside the supported range. A positive `target_delta_cm` means add. The examples omit seam allowances.

The 3D silhouette and the 2D outlines share graded measurements. They do not model assembled seams or a particular body. The highlighted area is the only part of a garment solved by `--mode gpu-5mm`. Read `physics.scope`, `physics.part` and `physics.backend` for the actual run. `fit_verified` stays false. Verify fit on an assembled garment and a matched avatar in CLO.

### Standalone skill

```bash
python3 tools/package_skill.py --out lite-3d-pattern-checker.zip
```

Extract this archive to your skills directory. It contains the full runtime. The source checkout uses relative links. Run `python3 scripts/lite_pattern_checker.py --garments` from the extracted folder.

### Extending the catalog

Edit `tools/build_wardrobe.py` and run `python3 tools/build_wardrobe.py`. Python and the offline viewer interpolate the same control sections and cutting lines. Regenerate any distributed HTML and skill archives after changing the catalog.

## Input Your Own Patterns (`.dxf` · ET CAD `.prj` · CLO 3D `.zprj` / `.zpac` · `.svg` · `.json` / `.csv`)

In **all 3 versions** (CLI, Standalone Agent Skill, and Offline Baked HTML via the `导入` button or drag-and-drop), you can import **your own real production garment pieces** and run BOTH `CPU Quick` and `GPU / WASM <= 5 mm` XPBD physics directly on them — zero CLO 3D or ET CAD installation required:

```bash
# Inspect all pieces inside any real DXF, ET .prj, or CLO .zprj
check-garment --input ./SP-DENIM-BLOUSE-01_M.dxf --list-pieces
check-garment --input ./MYZ1573F6MLZ.prj --list-pieces
check-garment --input ./design.zprj --list-pieces

# Test ONE real imported piece in <= 5mm GPU / WASM physics
check-garment --input ./SP-DENIM-BLOUSE-01_M.dxf --piece sleeve_M --args 2.1 --mode gpu-5mm
check-garment --input ./MYZ1573F6MLZ.prj --piece Sleeve_L --op elastic --args 2.0 --mode gpu-5mm
check-garment --input ./design.zprj --piece Front --op drape --args 1.5 --mode gpu-5mm
check-garment --input ./Vesper.zprj --piece C4 --op tube --args 1.4,1.8,2.2,2.9 --mode gpu-5mm
```

## Quick Start

### 1. Install CLI (Python 3.9+, zero Python dependencies)

```bash
pip install .
# or:
uv tool install .
```

### 2. Run BOTH Modes (`--mode quick` & `--mode gpu-5mm`)

```bash
# CPU Quick (~60ms, fast coarse sweep)
check-garment --name flare-sleeve --args 2.2 --mode quick
check-garment --name flare-sleeve --args 1.5,1.8,2.2,3.0 --mode quick
check-garment --name elastic-cuff --args 2.0 --mode quick           # -> ESCALATE_5MM_PHYSICS

# GPU / WASM <= 5.0 mm High-Precision XPBD Cloth & Elastic Simulation
check-garment --name elastic-cuff --args 2.0 --mode gpu-5mm         # -> Auto Metal GPU / Rust WASM
check-garment --name elastic-cuff --args 2.0 --mode gpu-5mm --backend metal
check-garment --name elastic-cuff --args 2.0 --mode gpu-5mm --backend wasm
check-garment --name flare-sleeve --args 2.2 --mode gpu-5mm
check-garment --name trouser-crotch --args 5.0 --mode gpu-5mm

# Machine-readable JSON for AI Agents (returns image_path, verdict, particle_distance_mm, backend)
check-garment --name elastic-cuff --args 2.0 --mode gpu-5mm --json

# List all garment blocks, local details and detected 5mm backends
check-garment --list
```

### 3. Bake Offline HTML (Embedded Rust WASM + WebGPU WGSL)

```bash
# Standalone offline 3D playground (Quick & 5mm toggle inside top bar)
check-garment --bake ./check-garment-playground.html --name flare-sleeve
check-garment --bake ./check-garment-5mm.html --name elastic-cuff --precision gpu-5mm

# Idempotently inject into any Atelier Lite Viewer baked HTML
check-garment --bake ./atelier-with-checker.html --base-lite-viewer ./atelier-lite-viewer.html
```

---

## Rebuilding Native WASM & Metal GPU Binaries From Source

The precompiled portable Rust WASM binary (`src/check_garment/assets/cloth_xpbd_5mm.wasm`) is bundled in the repo. You can rebuild both native accelerators from source at any time:

```bash
# Rebuild zero-dependency #![no_std] Rust -> wasm32-unknown-unknown binary
rustc --target wasm32-unknown-unknown --crate-type=cdylib -C opt-level=3 -C lto=yes -C panic=abort \
  native/rust_wasm/src/lib.rs -o src/check_garment/assets/cloth_xpbd_5mm.wasm

# Rebuild macOS Apple Silicon Metal GPU compute accelerator (zero Xcode required)
clang -O3 -fobjc-arc -framework Foundation -framework Metal \
  native/metal_gpu/metal_xpbd_5mm.m -o src/check_garment/assets/check-garment-metal-gpu
```

---

## Local structure slugs

- **Local Specials**: `flare-sleeve`, `pleated-collar`, `local-pleat`, `hem-drape`, `elastic-cuff`
- **Vol.1–2 Classic Specials**: `dart-transfer`, `collar-stand`, `collarless-contour`, `sleeve-setin`, `sleeve-raglan`, `hood-draft`
- **Vol.3–4 Classic Specials**: `skirt-flare`, `trouser-crotch`, `dress-princess`, `suit-lapel`, `coat-outerwear`, `bra-corset`, `lingerie-swim`, `evening-qipao`

## Verification

```bash
python3 tools/build_wardrobe.py --check
python3 -m unittest discover -s tests -v
python3 skill/lite-3d-pattern-checker/tests/verify_skill.py
```

Run the optional browser check with Playwright and Chrome on a remote test machine. Bake the default gallery to `wardrobe.html` and run `node tests/browser-wardrobe.cjs wardrobe.html`. Set `CHROME` to override the browser path. Set `WEBGPU=1` to exercise the WebGPU path with SwiftShader.

## License

MIT
