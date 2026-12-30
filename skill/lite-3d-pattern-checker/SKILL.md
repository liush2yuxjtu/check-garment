---
name: lite-3d-pattern-checker
description: Measure an imported net sleeve opening, cuff band or front armhole for an agent. Return local estimates in mm and an optional PNG. Accept DXF, ET PRJ, CLO project, SVG, JSON and CSV inputs.
---

# Lite 3D Pattern Checker

Use the bundled script in this folder when the CLI is unavailable. Replace `check-garment` in the commands below with `python3 scripts/lite_pattern_checker.py`.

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

## Optional previews

For named garment examples, FreeSewing drawings, textbook indexes and offline HTML, see [optional previews](references/optional-previews.md) in the full distribution.
