# check-garment

> **Dual-Mode Local 3D Garment Pattern Checker** — **CPU Quick (~15mm)** AND **GPU / WASM High-Precision (`<= 5.0 mm` XPBD)** — shipped in **all 3 versions**:
> 1. **CLI (`check-garment`)** — Input `--name {SLUG} --args {NUMBER} --mode quick|gpu-5mm`, get an instant rendered **2D + 3D verification PNG** + structured JSON verdict for AI Agents.
> 2. **Standalone Agent Skill (`skill/lite-3d-pattern-checker/`)** — Drop into `.agents/skills/` or `.cursor/skills/`; zero pip installs.
> 3. **Offline Baked HTML (`dist/check-garment-playground.html`)** — Zero-CDN single-file interactive 3D playground with **real WebGPU WGSL Compute + Depth-Buffered Render** AND an **embedded 7.3 KB compiled Rust `wasm32-unknown-unknown` 5mm XPBD engine** (`cloth_xpbd_5mm.wasm`).

Covers **5 core Lite-3D local sweep/drape specials** plus **all 14 special classic 3D garment structures** (and all 22 `svgKey` aliases) from *Classic World Garment Design & Patternmaking* (`《世界经典服装设计与纸样》`, Vol. 1–4).

---

## Dual-Precision Engine Matrix & Measured 100x Benchmarks (v0.4.0, Apple M5)

| Pipeline Stage | v0.3.0 Baseline | v0.4.0 Optimized Engine | Real Speedup |
| --- | --- | --- | --- |
| **<=5mm XPBD Batch (64 garments, 386,880 verts)** | `118.3 ms/item` (WASM CLI) / `38.5 ms/item` (Metal CLI) | **`0.418 ms/garment`** (`2,394 garments/s`, zero-alloc Metal batch) | **`92x – 283x faster`** |
| **Single-Garment <=5mm XPBD Solve (6,045 verts)** | `118.3 ms` (Node WASM) / `38.5 ms` (Metal spawn) | **`1.38 ms` GPU kernel / `1.56 ms` wall** (in-process persistent Metal) | **`25x – 76x faster`** |
| **3D Triangle Rasterizer (11,776 triangles)** | `58.0 ms` (Python Painter's Algo) | **`0.31 ms`** (Native C11 Z-buffer) | **`187x faster`** |
| **Browser WASM 5mm Render (640×480, 11,776 tris)** | `~45.0 ms` (5,000 JS Canvas calls) | **`0.74 ms`** (Compiled Rust WASM Z-buffer `putImageData`, ~1,350 FPS) | **`61x faster`** |
| **Browser WASM 5mm XPBD Solve (6,045 verts)** | `62.2 ms` (SW sqrt + redundant sin) | **`3.60 ms`** (Rust `+simd128` HW `f32.sqrt` + wave LUT) | **`17x faster`** |
| **Full 2D+3D 5mm PNG End-to-End** | `177.1 ms` (WASM) / `98.1 ms` (Metal) | **`16.91 ms`** (Metal GPU + C Z-buffer + fast zlib) | **`6x – 10.5x faster`** |

Run the live hardware benchmark on your own machine anytime:

```bash
check-garment --bench
```

| Mode | CLI Flag | HTML Toggle | Precision | Execution Engine |
| --- | --- | --- | --- | --- |
| **CPU Quick** | `--mode quick` | `快速` | `~15 mm` (~800 verts) | Zero-dependency CPU geometry (~12ms full PNG). Fail-closed `ESCALATE_5MM_PHYSICS` on elastic shirring. |
| **GPU / WASM 5mm** | `--mode gpu-5mm` | `5mm` | **`<= 5.0 mm`** (`3,000–6,045` verts, `36` convergent XPBD substeps) | **Browser**: Persistent zero-alloc WebGPU (`WGSL` compute + render) → embedded `8.9 KB` Rust `+simd128` WASM (`cloth_xpbd_5mm.wasm` + `0.74ms` WASM Z-buffer). **CLI**: In-process persistent Apple Metal GPU (`libcheck_garment_fast.dylib`) → Native C11 SIMD → Rust WASM → Python fallback. |

---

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

| Real Factory DXF Sleeve (`--input *.dxf --piece sleeve_M`) | Real ET CAD `.prj` Sleeve + 5mm Elastic (`--input *.prj`) |
| --- | --- |
| ![Custom DXF Sleeve 5mm](examples/custom_dxf_sleeve_5mm.png) | ![Custom ET PRJ Elastic 5mm](examples/custom_et_prj_sleeve_elastic_5mm.png) |

| Real CLO 3D `.zprj` Front Bodice (`--input *.zprj --piece Front`) | Couture CLO 3D `Vesper.zprj` Panel C4 4-Up 5mm Sweep |
| --- | --- |
| ![Custom CLO ZPRJ Front 5mm](examples/custom_clo_zprj_front_5mm.png) | ![Custom CLO Vesper Sweep](examples/custom_clo_vesper_c4_sweep.png) |

---

## Visual Examples: CPU Quick vs. GPU / WASM `<= 5 mm` XPBD

| CPU Quick Mode (`elastic-cuff --mode quick`) — Fail-Closed Gate | GPU `<=5mm` Mode (`elastic-cuff --mode gpu-5mm --backend metal`) |
| --- | --- |
| ![Elastic Quick Gate](examples/elastic-cuff_2.0.png) | ![Elastic Metal GPU 5mm](examples/elastic-cuff_2.0_gpu5mm.png) |

| Compiled Rust WASM `<=5mm` (`--backend wasm`) | Metal GPU `<=5mm` Smooth Drape (`flare-sleeve --args 2.2 --mode gpu-5mm`) |
| --- | --- |
| ![Elastic Rust WASM 5mm](examples/elastic-cuff_2.0_wasm5mm.png) | ![Flare Sleeve GPU 5mm](examples/flare-sleeve_2.2_gpu5mm.png) |

| CPU Quick 4-Up Sweep (`flare-sleeve --args 1.5,1.8,2.2,3.0`) | Classic Trouser Back Crotch (`trouser-crotch --args 5.0`) |
| --- | --- |
| ![Flare Sleeve Sweep](examples/flare-sleeve_sweep.png) | ![Trouser Crotch 5.0cm](examples/trouser-crotch_5.0.png) |

| BP 360° Dart Cone (`dart-transfer --args 18`) | Qipao Collar & Side Slit (`evening-qipao --args 28`) |
| --- | --- |
| ![Dart Transfer 18 deg](examples/dart-transfer_18.png) | ![Evening Qipao 28cm](examples/evening-qipao_28.png) |

---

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

# List all 19 canonical slugs & detected 5mm backends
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

The precompiled portable `7.3 KB` Rust WASM binary (`src/check_garment/assets/cloth_xpbd_5mm.wasm`) is bundled in the repo. You can rebuild both native accelerators from source at any time:

```bash
# Rebuild zero-dependency #![no_std] Rust -> wasm32-unknown-unknown binary
rustc --target wasm32-unknown-unknown --crate-type=cdylib -C opt-level=3 -C lto=yes -C panic=abort \
  native/rust_wasm/src/lib.rs -o src/check_garment/assets/cloth_xpbd_5mm.wasm

# Rebuild macOS Apple Silicon Metal GPU compute accelerator (zero Xcode required)
clang -O3 -fobjc-arc -framework Foundation -framework Metal \
  native/metal_gpu/metal_xpbd_5mm.m -o src/check_garment/assets/check-garment-metal-gpu
```

---

## Supported Garment Slugs (19 Canonical + 35 Classic Textbook Aliases)

- **Local Specials**: `flare-sleeve`, `pleated-collar`, `local-pleat`, `hem-drape`, `elastic-cuff`
- **Vol.1–2 Classic Specials**: `dart-transfer`, `collar-stand`, `collarless-contour`, `sleeve-setin`, `sleeve-raglan`, `hood-draft`
- **Vol.3–4 Classic Specials**: `skirt-flare`, `trouser-crotch`, `dress-princess`, `suit-lapel`, `coat-outerwear`, `bra-corset`, `lingerie-swim`, `evening-qipao`

## Verification

```bash
python3 -m unittest discover -s tests -v
python3 skill/lite-3d-pattern-checker/tests/verify_skill.py
```

## License

MIT
