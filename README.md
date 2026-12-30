# check-garment 0.6.0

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
