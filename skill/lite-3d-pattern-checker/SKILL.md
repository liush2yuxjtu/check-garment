---
name: lite-3d-pattern-checker
description: Measure an imported net sleeve opening, cuff band or front armhole for an agent. Return local estimates in mm and an optional PNG. Accept DXF, ET PRJ, CLO project, SVG, JSON and CSV inputs. The full version also searches garments and FreeSewing patterns, resizes component samples and checks craft inspection records.
---

# Lite 3D Pattern Checker

Use the bundled script in this folder when the CLI is unavailable. Replace `check-garment` in the commands below with `python3 scripts/lite_pattern_checker.py`.

Run `check-garment -h` (or `check-garment <command> -h`) to inspect the exact stdout JSON output schemas and exit codes before composing commands.

## Three atomic workflows (compose in the agent)

1. **Garment-impact parameter lookup (`impact`, v0.10.0)**: Query any of the 80 real factory ETCAD pieces across 12 physical parameter operators to read `lo` / `ok` / `hi` garment consequences (paired with the live workbench at `https://liush2yuxjtu.github.io/check-garment/` and offline `dist/check-garment-real80-impact.html`).
2. **Designer rough estimation (`sloper`)**: Pick a similar garment sloper to estimate overall finished dimensions and export net pieces before real production patterns exist.
3. **Patternmaker single-piece estimation (`pieces` + `measure`)**: Inspect one imported net piece (`.dxf`, ET `.prj`, CLO `.zprj`/`.zpac`, `.svg`, `.json`, `.csv`) and estimate local 5 mm behavior in mm.

```bash
# 1. Garment-impact parameter consequences across 80 real ETCAD pieces
check-garment impact --list --mode trim_ruffle
check-garment impact --piece "#36" --arg 0.0
check-garment impact --piece "#36" --arg 1.0

# 2. Designer rough estimation from a similar sloper
check-garment sloper --list --group pants
check-garment sloper --name wide-leg-pants --value-mm 800 --pattern-out pants.json

# 3. Patternmaker single-piece inspection & local 5 mm measurement
check-garment pieces --input top.dxf
check-garment measure --input top.dxf --piece sleeve_M
check-garment measure --input top.dxf --piece sleeve_M --arm-mm 239 --stretch mid_stretch --backend wasm
check-garment measure --input blouse.dxf --piece sleeve_M --band-piece cuff_band_M --out cuff.png
```

The caller supplies one net pattern. Use the exact piece name from `pieces`. The free edge must be a continuous horizontal segment at the bottom. Pass a separate cuff strip with `--band-piece`. Provide `--arm-mm` only where the opening rests on the arm. For a front armhole use `--armhole-points-mm HX HY AX AY` with the shoulder-neck point and underarm vertex in mm from the lower left of the front half, Y up.

Read one JSON object on stdout. Check the exit code, `input_sha256`, `contract` and `measurement.physics.converged` before using a result. The contract `check_garment.measure.v1` returns lengths in mm. `flat_mm` measures the net pattern. `observed_mm` estimates local drape. Read `limitations` along with the estimate. Contact uses a 4 mm offset on a convex arm section. Band transfer depends on the chosen stretch profile. An unsupported front panel cannot predict shoulder placement.

The calling agent sets the target, drafts alternatives and decides which pattern to use. Keep those decisions outside the tool. Full-garment fitting and validation are separate steps. No gallery, network, CLO project or benchmark is required. Python 3.9+ supports CPU operation. WASM uses Node.js. Only `--out` writes a PNG.

Version 0.8 replaces `--guide-mm` with `measure`. Remove the target argument and read `measurement`. The command supplies no edit amount or ranking. The optional HTML viewer shows the net opening and estimated circumference under **袖口**.

## Optional previews

Use `check-garment --kind sample --json` to find 80 adjustable component studies. Set width and height in mm with `--item P05-03 --settings '{"measurements":{"width":145,"height":180}}' --pattern-out pocket.json`. The studies include local details and trims. Preserve their notes and zero seam allowance. Use `--kind inspection` to see the 47 record forms. For all 184 crafts read `--item ID --json` first. Supply the listed units with `--measure`. Report missing readings as unverified. A record check cannot certify fit or product safety.

For named garment examples, FreeSewing drawings, textbook indexes and offline HTML, see [optional previews](references/optional-previews.md) in the full distribution.

## Whole-garment drape comparison

Use `sloper-3d` in the full distribution to compare ten bundled FreeSewing 4.11.0 designs on the standing 165 cm mannequin. Drafting uses Node.js with the bundled FreeSewing engine. `--list` and the exported viewer work without Node.js.

```bash
check-garment sloper-3d --list
check-garment sloper-3d --list --erp-tier 2
check-garment sloper-3d --sloper '船领抽褶长裙' --fabric 01_chiffon_sheer \
  --erp-tier 4 --grain-deg 0 --out dress.png --glb-out dress.glb \
  --mesh-out dress-mesh.json --html-out dress.html > dress-metrics.json
```

The command matches a Chinese or English garment title to a representative design. Stock filtering uses `4` (none), `3` (slight), `2` (medium), and `1` (high). Each of the 15 presets defaults to its most common stock tier. Explicit tier overrides simulate that setting. Read `erp_tier_in_stock` to check the pairing against the stock catalog.

Open the PNG to inspect the front, 45° side, back, and drafted net pieces. The GLB contains the mannequin and garment with material opacity. The mesh JSON contains triangles, normals, strain estimates, and piece assignments in a Y-up coordinate system. The stdout contract `check_garment.sloper3d.v1` reports hem width and vertical drop in cm. Drape ratio measures how much narrower the projected hem is than the flat-laid hem. Compare the same sloper, view, and tier when isolating fabric or grain.

Open the HTML file directly. Drag to orbit or use the arrow keys. Choose a sloper, an ERP tier, one of 15 fabrics, and 0° or 45° grain. Use **Catalog only** to narrow the fabric choices to documented stock for the selected tier. Use **Wind** and **Poke** to perturb the settled drape. The viewer requires no network.

Read `limitations` with the metrics. The representative welded shell uses a static comparative drape model. Its `fit_verified` value is always `false`.
