---
name: project-goals
description: Measurable success criteria, baselines, and subsystem scorecards for the check-garment project. Use whenever scoping a milestone, prioritizing work, judging whether a subsystem improved or regressed, setting acceptance gates, reviewing benchmarks, or defining non-goals in check-garment, even if the user does not name "/project-goals".
---

# Check-garment project goals

> Active locked set (PG-01, PG-02, PG-03, PG-04, PG-05, PG-06) cherry-picked by owner. PG-07 dropped. PG-01 and PG-02 revised for noise-floor grounding and behavioral verification.

Use these metrics to judge whether a change actually moved `check-garment` forward. Pair with [design-principles](../design-principles/SKILL.md) for trade-off rules and [empirical-research](../empirical-research/SKILL.md) to run verified checks.

## Overall mission

Give AI agents and patternmakers a fast, offline, honest millimetre ruler and local 3D preview tool for real net patterns. Cut pattern trial-and-error before full-garment CLO 3D verification without claiming to replace CLO 3D or physical sample calibration.

### PG-01 · Overall goal: held-out pattern lift above simulator noise

- **What we measure.** On blind held-out real garments (patterns, measurements, and grading scripts locked with SHA-256 before CLO 3D try-on), measure four numbers side by side:
  1. Local target MAE reduction vs the unguided baseline, reported separately for supported local zones (sleeved openings and cuff bands) and unsupported zones (such as sleeveless armholes without shoulder support).
  2. Tool-vs-CLO 3D local MAE on the locked patterns.
  3. Unmodified control-group repeat drift (same pattern simulated twice in CLO 3D) to establish the noise floor.
  4. Strict 6-map full-garment pass rate (penetration `<= 1.5 mm`) and every individual regression with its physical limiter.
- **Verified baseline (`0.8.0`, 20 held-out GarmentBench-50 tops).**
  - All 20 local MAE: `18.53 mm` to `7.48 mm` (`-59.6%`).
  - Supported sleeved subset (18 tops): `17.18 mm` to `5.05 mm`. Unsupported sleeveless subset (2 tops, unmodified): `30.63 mm` to `29.37 mm`.
  - Modified 12 garments: `23.04 mm` to `6.05 mm` (`11/12` improved; Case #15 regressed by `3.80 mm` because the tool underestimated ~25% cuff stretch).
  - Tool-vs-CLO 3D MAE: `8.62 mm`. Unmodified control noise floor (8 unchanged garments): `2.13 mm` mean drift (`11.76 mm` to `9.63 mm`), up to `5.32 mm` on a single repeat (Case #8).
  - Strict 6-map pass: `17/20` official (`18/20` post-checker fix; baseline `19/20`).
- **Acceptance bar.** A claimed improvement counts only when (1) gain on supported local zones exceeds the measured control-group noise floor across the locked batch, (2) modified garments add zero new strict penetration regressions beyond control jitter, and (3) every number ships with run count, spread, and the named physical limiter.
- **Explicit non-goal.** Replacing CLO 3D full-garment sewn fit approval or physical factory sample release.

### PG-02 · Subsystem: headless agent ruler core (`pieces`, `measure`, and `sloper`)

- **Architectural boundary.** Separate the minimal standalone agent core (`pieces` and `measure`, packaged by `tools/package_skill.py --agent-only`) from the full-distribution rough estimator (`sloper`, which loads `wardrobe.py`).
- **Observable success behavior.**
  - **Cold-start discoverability.** An agent reading only `check-garment -h` and `<command> -h` finds exact input flags, stdout JSON contracts (`check_garment.pieces.v1`, `check_garment.measure.v1`, `check_garment.sloper.v1`), and exit codes (`0` success, `2` invalid input) without inspecting source code.
  - **Factual ruler-only outputs.** Every core command emits one valid JSON object (`allow_nan=False`, `unit: "mm"`, `input_sha256` on file inputs, `limitations`, `fit_verified: false` where applicable) with zero target, edit, or ranking fields (`action`, `decision`, `target_mm`, `delta_mm`, `margin_mm`, `ranking`, `verdict`, `reason`), and writes PNGs only when `--out` is passed.
  - **Fail-closed error handling.** Missing pieces, duplicate ambiguous piece names, broken non-straight rims, `--guide-mm`, or inputs modified mid-read exit `2` with an error on stderr.
  - **Clean standalone extraction.** Unpacking `--agent-only` into a fresh directory outside the repo runs `pieces` and `measure` end-to-end under `python3 -S` with `dependencies = []` and zero gallery, atlas, wardrobe, or sloper files bundled. Track archive size as an observed baseline (`62.3 KB` at `0.9.0`) instead of an arbitrary byte cliff.
- **Check command.** `python3 -m unittest tests/test_measurement.py tests/test_cli_schema.py -v && python3 .agents/skills/empirical-research/scripts/verify_triad.py --verify`

### PG-03 · Subsystem: dual-precision physics engine (`quick` and `<= 5 mm` XPBD)

- **Success metrics.**
  - Full convergence (`converged: true`, finite vertices, `0` self-intersections on verified net meshes) and actual solved mesh pitch `<= 5.0 mm` (baseline `4.17 mm` elastic cuff; `<= 4.99 mm` across 80 net components).
  - Speed baselines on local hardware without cloud GPUs: Metal GPU `1.54 ms` solve, Rust WASM `3.6 ms` solve, CPU Quick `~12 ms` to `60 ms` single PNG. Any speed regression requires naming the limiter.
  - Mandatory escalation gate: `elastic-cuff` in `--mode quick` returns `ESCALATE_5MM_PHYSICS`.
- **Check command.** `python3 -m unittest tests/test_check_garment.py -v && python3 skill/lite-3d-pattern-checker/tests/verify_skill.py`

### PG-04 · Subsystem: universal pattern importer

- **Success metrics.**
  - Supports all 5 format families (`.dxf`, ET `.prj` GBK and v2020 UTF-8, CLO `.zprj` and `.zpac`, `.svg`, `.json`, `.csv`) with zero external dependencies.
  - Dimension readback error `<= 0.1 mm` across exports and re-imports. Preserves explicit-cm thin strips (`4.3 mm` width) and long pieces (`> 140 cm`) without unintended 10x rescaling, and excludes non-cut helper lines.
  - Exact piece name disambiguation: missing or duplicate `--piece` exits `2`.
- **Check command.** `python3 -m unittest tests/test_check_garment.py tests/test_atlas.py tests/test_wardrobe.py -v`

### PG-05 · Subsystem: pattern atlas, 80 component studies, and 47 craft inspections

- **Success metrics.**
  - Catalog completeness: `2,493` index entries, `68` graded garment blocks, `74` FreeSewing `4.11.0` designs (`618` definitions, `469+` closed contours), `80` adjustable component studies (`240` SVG, DXF, and JSON export readbacks), and `47` craft inspection forms (`PASS`, `FAIL`, `UNVERIFIED`, and invalid-input rejection).
  - Complete parity between CLI and offline HTML via shared JSON and JS engines, with `fit_verified: false` locked on every selection.
- **Check command.** `node tests/atlas-components.cjs && node tests/atlas-all.cjs && python3 tests/export-components.py /tmp/cg-proof`

### PG-06 · Subsystem: offline HTML baker and Atelier Gate integration

- **Success metrics.**
  - Single-file baked HTML works under `file://` with strict CSP, `0` CDN URLs, `0` console errors in desktop and mobile browser checks, and `0` leaked developer jargon in visible UI.
  - Idempotent Lite Viewer injection passes. Published `dist/check-garment-atlas.html` matches Atelier Gate byte-for-byte.
  - Slider scrubs preserve common scale and minimal pixel diff on unchanged geometry.
- **Check command.** `python3 skill/lite-3d-pattern-checker/tests/verify_skill.py` (plus `node tests/browser-*.cjs` when Playwright and Chromium are available).
