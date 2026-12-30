---
name: design-principles
description: Durable decision-making principles for the check-garment project. Use whenever designing a new feature, reviewing a PR or diff, resolving an architecture or UX trade-off, scoping CLI, Skill, or HTML changes, debating solver or import behavior, or deciding whether to accept or reject a new ask in check-garment, even if the user does not name "/design-principles".
---

# Check-garment design principles

> Active locked set (DP-01, DP-02, DP-03, DP-04, DP-05, DP-06, DP-07, DP-08) cherry-picked by owner.

Cite the principle ID (`DP-XX`) whenever it decides a trade-off or rejects scope. When a proposed change conflicts with a locked principle, stop and surface the conflict instead of compromising silently. Pair with [project-goals](../project-goals/SKILL.md) for subsystem metrics and [empirical-research](../empirical-research/SKILL.md) to verify new asks against real artifacts.

### DP-01 · Ruler, never patternmaker

- **Decision rule.** Keep `check-garment` a factual measurement instrument in millimetres. Return geometry readings, local physics estimates, and explicit `limitations`. Never accept sizing targets, rank candidates, prescribe edit deltas, or emit fit verdicts inside `measure` or `sloper`.
- **Tie-breaker.** Reject any PR adding `--target-mm`, `--guide-mm`, `--auto-fix`, or decision fields (`action`, `decision`, `target_mm`, `delta_mm`, `margin_mm`, `ranking`, `verdict`, `reason`) to `measure` or `sloper`. The calling agent owns targets, pattern edits, and candidate selection.
- **Evidence.** Release `0.8.0` (`b133581`) removed `--guide-mm` and moved selection to the calling agent. Mean local error on 20 held-out tops dropped from `18.53 mm` to `7.48 mm` (`23.04 mm` to `6.05 mm` on the 12 modified garments), and the standalone agent bundle shrank to `62.3 KB`.

### DP-02 · Honest scope and never fake `fit_verified`

- **Decision rule.** Local single-piece drape, illustrative slopers, 80 component studies, and 47 craft record forms always return `fit_verified: false` and explicit `limitations[]`.
- **Tie-breaker.** Never extrapolate an unsupported local panel reading or a craft check record into full-garment sewn fit, product safety release, or production sign-off. Report the exact tested region (`physics.scope`, `physics.part`) and route full sewn fit checks to CLO 3D on a matched avatar.
- **Evidence.** Held-out Case #19 (sleeveless top) slipped off the shoulder with `~41 mm` penetration in CLO 3D despite a local front-armhole reading. `measurement.py`, `sloper.py`, and `atlas.py` all keep `fit_verified: false`.

### DP-03 · Fail-closed physics gate at `<= 5 mm`

- **Decision rule.** Use fast CPU geometry (`~15 mm`) only for smooth, monotonic local sweeps. Fail closed (`ESCALATE_5MM_PHYSICS`, `REJECT_DISTORTED`, or exit `2`) on elastic shirring, smocking, excessive radial buckling, non-finite coordinates, or non-converged solves.
- **Tie-breaker.** Never ship plausible-looking fake folds or trust a bare `converged: true` flag when real mesh edge pitch exceeds `5.0 mm` or self-intersects. Measure actual solved mesh edge lengths and split oversized edges before reporting success.
- **Evidence.** The first pass on 80 component samples reported `80/80` converged while `32/80` exceeded `5 mm` (up to `9.32 mm`). Splitting oversized edges brought all `80/80` to `<= 4.99 mm` (`4.80 mm` final) with `0` self-intersections.

### DP-04 · Real production patterns first

- **Decision rule.** Every core workflow must accept real factory net patterns (`.dxf`, ET CAD `.prj`, CLO `.zprj` and `.zpac`, `.svg`, `.json`, `.csv`) without requiring CLO 3D or ET CAD installed. Preserve original boundaries, fold lines, notches, explicit-cm narrow strips, and exact piece names.
- **Tie-breaker.** Never silently rescale long patterns (`> 140 cm`), drop narrow strips (`4.3 mm` zipper facings), collapse an open sleeve piece into a closed cylinder, or substitute synthetic placeholders when real net patterns exist.
- **Evidence.** Fixed the `> 140 cm` 10x shrink bug and the `4.3 mm` FreeSewing strip drop (`e337c9b`). The 80-piece matrix reads real factory ETCAD and DXF sources.

### DP-05 · Agent-native headless core and single source of truth

- **Decision rule.** Core CLI commands (`pieces`, `measure`, `sloper`) run on Python 3.9+ stdlib (`dependencies = []`). Each command writes one strict JSON object (`allow_nan=False`, `contract`, `unit: "mm"`, `input_sha256` on file inputs) to stdout (exit `0`) or an error to stderr (exit `2`), declares output schemas in `-h`, and writes PNGs only when `--out` is passed.
- **Tie-breaker.** Keep optional preview, atlas, and HTML layers decoupled from core measurement so `python3 -S` passes without gallery files. Share one catalog, rules, and engine source between CLI and offline HTML so outputs never drift.
- **Evidence.** `pyproject.toml`, `cli.py`, `test_measurement.py`, `test_cli_schema.py`, and `tools/package_skill.py --agent-only`.

### DP-06 · Offline single-file and strict-CSP portability

- **Decision rule.** Baked HTML deliverables (`playground`, `atlas`, `wardrobe`, and Atelier Lite Viewer injections) must work offline over `file://` under strict CSP (`default-src 'none'; script-src 'unsafe-inline' 'wasm-unsafe-eval'`). Embed WASM, JS, and data inline with zero CDN requests, support idempotent plugin injection, and keep visible UI free of developer jargon.
- **Tie-breaker.** Reject any feature that requires a network connection or external CDN to inspect patterns offline, or leaks internal slugs, field names, or debug text into user-facing HTML.
- **Evidence.** `baker.py`, `verify_skill.py` checks 2, 6, and 7, and byte-for-byte parity between `dist/check-garment-atlas.html` and Atelier Gate.

### DP-07 · Minimal-pixel-diff visual feedback

- **Decision rule.** When a user drags a parameter slider or compares variants (4-up sweep, 80-piece matrix, zoomcut demo), lock camera framing, common scale, and untouched geometry so only the controlled parameter moves.
- **Tie-breaker.** Reject auto-zooming or per-card scale rescaling that hides real length and width deltas or causes full-frame jitter when scrubbing a single control.
- **Evidence.** Common-scale 4-up garment comparison (`490ccc1`) and explicit user requirement for minimal pixel movement during single-slider control across the 80-piece matrix.

### DP-08 · Zero-overhead local acceleration with portable parity

- **Decision rule.** Keep `<= 5 mm` local physics interactive without NVIDIA GPUs or cloud VMs by using in-process persistent accelerators (`metal`, `native C11`, `Rust SIMD128 WASM`, and `pure Python CPU`), each rebuildable from `native/` source.
- **Tie-breaker.** Every backend must preserve the same contract semantics and physical escalation rules. Do not ship a Metal-only solver feature that breaks WASM or CPU fallback parity.
- **Evidence.** Release `0.4.0` (`37b45d7`) reached `1.54 ms` Metal GPU and `3.6 ms` Rust WASM solves with zero subprocess spawn overhead and pure-Python fallback.
