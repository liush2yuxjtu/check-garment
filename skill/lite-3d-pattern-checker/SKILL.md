---
name: lite-3d-pattern-checker
description: Rapid garment pattern blocking (快速起版 / 打版起步), factory craft parameter lookup, 1:1 net pattern export, 5 mm local 3D physics checks, and cross-fabric ERP drape previews via the check-garment CLI — without heavy CLO 3D. Use whenever a user wants to: (1) quickly draft a closed 2D starter block from a design photo, sketch, or size spec; (2) lock craft parameters (lantern sleeve puff 灯笼袖放量, velvet ruffle wave ratio 荷叶边波浪倍比, off-shoulder rib tension 罗纹拉牵缩率, collar/placket widths) with lo/ok/hi consequences from 80 factory ETCAD pieces; (3) inspect DXF/ET .prj/CLO/SVG/JSON net sizes (separating ASTM Layer 14 sew line vs Layer 1 cut line) and run 5 mm cuff/sleeve/armhole physics; (4) export 1:1 mm component samples, FreeSewing pieces (collarStand), or craft check records; or (5) compare ERP stretch-tier 3D fabric drape (PNG/GLB/HTML/JSON). Do NOT use for CLO3D V-Ray lookbooks, .rul grading, CMT costing, PSD layers, Style3D signup, or full-garment CLO Fit Map repair.
---

# Lite 3D Pattern Checker — Rapid Pattern Blocking & Local 3D QA

Use the bundled script in this folder when `check-garment` is unavailable (replace `check-garment` with `python3 scripts/lite_pattern_checker.py`). Run `check-garment -h` or `check-garment <cmd> -h` when you need exact CLI schemas.

## Fast Scenario Router (Target 3–6 CLI Calls)

Choose the matching workflow instead of running exploratory commands across unrelated subcommands. Put final patternmaker-ready deliverables at the top of the output directory and place raw CLI stdout receipts in a `receipts/` subfolder to keep the handoff clean.

### Workflow A — Zero-to-Starter Rapid Block (看图 / 规格快速起版)
1. **Lock factory craft parameters**: `check-garment impact --piece <SPU_OR_#ID>` with `--arg 0.0`, default (reference), and `--arg 1.0` to get calibrated `lo` / `ok` / `hi` wearing consequences.
2. **Draft starter block**: `check-garment sloper --list` then `check-garment sloper --name <slug> --value-mm <mm> --pattern-out base.json`. If the brief specifies exact garment dimensions (chest, hem, shoulder, sleeve length, bicep, cuff), derive the closed 1:1 mm net starter block (`.dxf`, `.svg`, `.json`) to match those targets — including paired neck facings, front/back sleeve cap alignment notches, shoulder-point notch, and cuff elastic vs cloth edge separation.
3. **Verify round-trip & local 5 mm physics**: Run `check-garment pieces --input <starter.dxf>` to confirm every piece reloads cleanly, and optionally `check-garment measure --input <starter.dxf> --piece sleeve ... --out cuff.png`.

### Workflow B — Local Craft Parameter Lock & 1:1 Net Component Export (局部工艺反向定参)
1. **Lookup empirical ratio**: `check-garment impact --list --mode <operator>` and `check-garment impact --piece <SPU_OR_#ID>` (`--arg 0.0`, default, `--arg 1.0`) to ground `trim_ruffle`, `rib_tension`, `sleeve_puff`, `collar_roll`, `placket_width`, `facing_understitch`, etc.
2. **Export 1:1 net pattern & verify exact ratio**: Use `check-garment --kind sample --search <term> --json`, `--item <ID> --settings '{"measurements":{"width":W,"height":H}}' --pattern-out <file>`, or `--fs <design> --piece <part> --pattern-out <file>`.
   - **Arc-ratio check (critical)**: Generic curved samples (e.g. semicircular `sample:P06-17`) have a fixed outer/inner arc ratio that can differ from a straight gathered strip's recommended ratio (such as `1.92×`). Always measure exported inner/outer arcs back from the DXF/SVG; if the generic template drifts from the recommended ratio, either draft the exact-ratio 1:1 net piece (marking nap/grain direction for velvet) or explicitly state the geometric difference — never claim exact alignment when off by >5%.
   - **Fold & girth disambiguation**: For double-layer rib bands exported as half-pieces (`onFold`), mark the fold edge, center fold line, and cross-grain stretch axis clearly. When a spec gives a single opening number (e.g. `86 cm`), explicitly state whether it is treated as seam-line perimeter or relaxed finished girth, and note the alternate calculation.
3. **Check craft rules**: Optional `check-garment --item <CRAFT_ID> --measure '<JSON>' --json` (report any missing physical test readings as unverified).

### Workflow C — Existing Factory DXF / ET `.prj` Net Inspection & `<= 5 mm` Physics (既有文件核验)
1. **Inspect pieces & ASTM layers**: `check-garment pieces --input <file>` returns `width_mm`, `height_mm`, `input_sha256`, `source_layer`, and (when an ASTM/AAMA DXF contains both Layer 14 sew line and Layer 1 cut line) `cut_width_mm` / `cut_height_mm`. Always prioritize **Layer 14 net sew line** for net sizing and local physics, and report Layer 1 cut dimensions separately for seam-allowance traceability.
2. **Run `<= 5 mm` local measurement**:
   ```bash
   check-garment measure --input <file> --piece <exact_name> --arm-mm 239 --stretch non_stretch --out cuff.png
   ```
   Local XPBD runs at fixed `<= 5 mm` particle spacing automatically (there is no `--particle-distance` flag). Pass `--band-piece <band>` for a separate straight cuff strip, or `--armhole-points-mm HX HY AX AY` for a front armhole. When comparing two stretch tiers (e.g. `non_stretch` vs `low_stretch`), save both JSON receipts.
3. **Interpret physics metrics accurately**: Read `input_sha256`, `contract`, `fit_verified` (`false`), `source_layer`, `measurement.flat_mm`, `free_mm`, `contact_mm`, `observed_mm`, and `measurement.physics` (`converged`, `particle_distance_mm`, `real_mean_pitch_mm`, `max_strain_pct`). Keep **static net ease** (`flat_mm - arm_mm`), **4 mm contact clearance offset** (`contact_mm`), and **in-plane cloth strain** (`max_strain_pct`) strictly distinct in your explanation — do not attribute contact-offset circumference growth to cloth stretching.

### Workflow D — Cross-Fabric ERP Stretch-Tier 3D Drape Comparison (`sloper-3d`)
1. **Run controlled pair**: Call `check-garment sloper-3d --list` once, then run two paired commands locking the **exact same `--sloper`, same mannequin, and same `--grain-deg`** while varying only `--fabric` and `--erp-tier` (`4=none`, `3=slight`, `2=medium`, `1=high`):
   ```bash
   check-garment sloper-3d --sloper '船领抽褶长裙' --fabric 01_chiffon_sheer \
     --erp-tier 4 --grain-deg 0 --out a.png --glb-out a.glb --mesh-out a-mesh.json --html-out a.html > receipts/a-metrics.json
   ```
2. **Disclose structural & optical caveats**: Check `erp_tier_in_stock` and `limitations`. Explicitly note if the representative sloper (e.g. `sophie` bias slip dress) lacks specific target style features (boat neck, gathers) or overrides bias metadata to `0°`, and distinguish preview render `alpha` from real single-layer fabric opacity.

## Mandatory CAD, Hygiene & Verification Gates (Before Finishing)

- **1:1 SVG Scale Integrity**: Any 1:1 mm SVG you write or export MUST have `width="<W>mm" height="<H>mm"` matching `viewBox="0 0 <W> <H>"` (`<= 0.5%` error), plus a `100 mm` calibration scale bar, grainline arrow, and zero self-intersections (`closure <= 0.5 mm`).
- **DXF Piece Metadata & Receipt Hygiene**: Keep ASTM AAMA `BLOCK` piece names and `TEXT` labels intact on DXF exports, and NEVER save plain-text stdout with a `.json` file extension (use `.txt` for non-JSON logs so JSON parsers never fail).
- **Round-Trip Readback**: Re-read exported DXF/SVG/JSON dimensions (via `check-garment pieces` or coordinate check) and confirm numbers match `summary.md` before finishing.
- **Honest Boundary (`fit_verified: false`)**: Every machine-readable JSON deliverable MUST contain boolean `"fit_verified": false` (never rely on prose alone) and mark full-garment sewn fit, body movement, and real fabric shrinkage as **unverified**.
- **Built-in Graders & Real `boat.dev` E2E Verification**:
  - Skill self-check (`9/9`): `python3 tests/verify_skill.py`
  - Hardened deterministic grader (JSON `fit_verified=false`, ASTM Layer 14 net priority, SVG 1:1 scale, 3D GLB Moller-Trumbore zero-penetration): `python3 evals/strict_grader.py --iteration-dir <dir> --dxf <factory.dxf>`
  - Real-machine `boat.dev` E2E grader (Eval-5 — clean Ubuntu `.whl`/`.zip` install, Boat Playwright HTML/WebGL check, optional `--with-clo3d` Boat CLO 3D `2026.1.382` DXF import, guaranteed `boat stop --no-update` cleanup): `python3 evals/boat_e2e_grader.py --wheel <whl> --skill-zip <zip> --dxf <factory.dxf> --out-dir <out>`

For extended atlas searches, FreeSewing catalog options, and textbook index queries, see [references/optional-previews.md](references/optional-previews.md).
