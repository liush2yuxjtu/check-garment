# check-garment 0.10.1

Lightweight 3D pattern & garment-impact verification across three aligned surfaces: **App**, **CLI**, and **User Skill**. Zero Python dependencies. Works 100% offline.

> This README documents **latest (`0.10.1`) only**. For release history and earlier version notes, see [CHANGELOG.md](CHANGELOG.md) (User) · [CHANGELOG.DX.md](CHANGELOG.DX.md) (Developer) · [CHANGELOG.AX.md](CHANGELOG.AX.md) (Agent).

---

## 1. App (Web & Offline `dist/` HTML)

| App | Live / Offline Entry | What It Does |
| --- | --- | --- |
| **80-Piece Garment-Impact Workbench** | [Live GitHub Pages](https://liush2yuxjtu.github.io/check-garment/) · [dist/check-garment-real80-impact.html](dist/check-garment-real80-impact.html) (`1.23 MB`) | Inspect all 80 real factory ETCAD pieces paired with real garment photos, original DXF sheets, 12 physical parameter operators, 3-state consequence buttons, 1-draw-call 60 FPS WebGL, and drag-and-drop `.dxf` / ETCAD `.prj` import. |
| **Full Pattern Atlas & 5mm XPBD Playground** | [dist/check-garment-atlas.html](dist/check-garment-atlas.html) (`2.78 MB`) | Offline 2,573-item catalog: 68 garment blocks, 19 local 5mm Rust WASM / WebGPU structures, 157 component terms (80 adjustable samples), 184 craft checks (47 record forms), 74 FreeSewing 4.11.0 designs (618 definitions), and 4-volume textbook index. |

Both HTML apps in `dist/` are zero-CDN, single-file baked bundles—double-click offline or host statically on any web server.

---

## 2. CLI (`check-garment 0.10.1`)

Install (Python 3.9+, zero Python dependencies; Node.js 22+ optional for WASM/atlas drafting):

```bash
python3 -m pip install .
# or: uv tool install .
```

Every subcommand emits **one JSON object on stdout** (exit `0`) or an error on stderr (exit `2`), with `fit_verified: false` boundary reminders. Run `check-garment -h` or `check-garment <cmd> -h` for exact output schemas.

```bash
# 1. Inspect 80 real factory ETCAD pieces & 12 parameter-to-garment consequences
check-garment impact --list
check-garment impact --piece "#36" --arg 0.0     # lo consequence
check-garment impact --piece "#36" --arg 1.0     # hi consequence
check-garment impact --piece ZMZ0735H1ZJY --value 2.9

# 2. List & measure real imported net pieces (.dxf, ET .prj, CLO .zprj/.zpac, .svg, .json, .csv)
check-garment pieces --input top.dxf
check-garment measure --input top.dxf --piece sleeve_M --arm-mm 239 --stretch mid_stretch --backend wasm
check-garment measure --input blouse.dxf --piece sleeve_M --band-piece cuff_band_M --out cuff.png

# 3. Rough sloper estimation & 10-design FreeSewing 3D drape comparison
check-garment sloper --list --group pants
check-garment sloper --name wide-leg-pants --value-mm 800 --pattern-out pants.json
check-garment sloper-3d --list
check-garment sloper-3d --sloper "船领抽褶长裙" --fabric 01_chiffon_sheer --erp-tier 4 --out dress.png --glb-out dress.glb --html-out dress.html

# 4. Search the 2,573-item pattern atlas, resize samples, check crafts, or bake fresh offline HTML
check-garment --atlas --json
check-garment --kind sample --search 贴袋 --json
check-garment --item P05-03 --settings '{"measurements":{"width":145,"height":180}}' --pattern-out pocket.dxf --json
check-garment --item K01-03 --measure '{"dx":3,"dy":4,"limit":5,"motif":true}' --json
check-garment --bake dist/check-garment-atlas.html --view atlas
```

---

## 3. Skills (User Skill vs Repo Maintainer Skills)

This repository keeps **end-user product skills** strictly separate from **repository maintainer skills**:

| Audience | Path | Purpose | Install / Package |
| --- | --- | --- | --- |
| **User / Agent Skill** | [skill/lite-3d-pattern-checker/](skill/lite-3d-pattern-checker/SKILL.md) | The product skill for designers, patternmakers, and AI coding agents. Exposes `impact`, `pieces`, `measure`, `sloper`, `sloper-3d`, and offline atlas workflows with bundled runtime fallback (`scripts/lite_pattern_checker.py`). | Full zip: `python3 tools/package_skill.py --out lite-3d-pattern-checker.zip`<br>Minimal agent-only zip: `python3 tools/package_skill.py --agent-only --out agent.zip` |
| **Developer / Maintainer Skills** | [.agents/skills/changelog-ship/](.agents/skills/changelog-ship/SKILL.md)<br>[.agents/skills/changelog-ship-preview/](.agents/skills/changelog-ship-preview/SKILL.md) | Internal repository maintenance skills used only by maintainers to draft, verify, and ship daily UX/DX/AX changelogs (`CHANGELOG.md`, `CHANGELOG.DX.md`, `CHANGELOG.AX.md`). Not part of the user product distribution. | Repo-internal only (do not install as end-user pattern checker). |

---

## 4. Verification & Rebuilding

```bash
# Python unit & CLI schema contract tests
PYTHONPATH=src python3 -m unittest discover -s tests -p "test_*.py" -v

# 80-piece garment-impact counterfactual mesh & zero-CDN check
node tools/real80/test_real80_counterfactual.cjs

# Atlas 80 component samples & 47 inspection forms check
node tests/atlas-components.cjs

# Standalone user skill 9-gate check
python3 skill/lite-3d-pattern-checker/tests/verify_skill.py

# Hardened deterministic grader (JSON fit_verified=false, ASTM Layer 14 net, SVG 1:1, GLB Moller-Trumbore)
python3 skill/lite-3d-pattern-checker/evals/strict_grader.py --selfcheck

# Real-machine boat.dev E2E grader (Eval-5: clean Ubuntu CLI + Boat Playwright HTML + optional Boat CLO 3D)
python3 skill/lite-3d-pattern-checker/evals/boat_e2e_grader.py \
  --wheel dist/check_garment-0.10.1-py3-none-any.whl \
  --skill-zip dist/lite-3d-pattern-checker-0.10.1.zip \
  --dxf path/to/factory_blouse.dxf \
  --html dist/check-garment-real80-impact.html \
  --with-clo3d --out-dir /tmp/boat-e2e-out
```

Rebuild native accelerators from source if needed:

- **Rust WASM (`<= 5mm` XPBD)**: `rustc --target wasm32-unknown-unknown --crate-type=cdylib -C opt-level=3 -C lto=yes -C panic=abort native/rust_wasm/src/lib.rs -o src/check_garment/assets/cloth_xpbd_5mm.wasm`
- **macOS Metal GPU**: `clang -O3 -fobjc-arc -framework Foundation -framework Metal native/metal_gpu/metal_xpbd_5mm.m -o src/check_garment/assets/check-garment-metal-gpu`

---

## 5. Boundary & Changelog

- **Scope boundary**: All CLI outputs and offline HTML workbenches provide local geometric and rough drape estimates (`fit_verified: false`). Full-garment sewn fit, wear pressure, and production fabric simulation remain separate CLO 3D / physical toile steps.
- **Version history**: See [CHANGELOG.md](CHANGELOG.md) (User), [CHANGELOG.DX.md](CHANGELOG.DX.md) (Developer), and [CHANGELOG.AX.md](CHANGELOG.AX.md) (Agent).
