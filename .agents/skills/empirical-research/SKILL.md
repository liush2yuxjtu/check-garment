---
name: empirical-research
description: Research and empirically verify new asks, feature pitches, refactors, solver changes, and hypotheses for check-garment against /design-principles and /project-goals before building or shipping. Use whenever evaluating a new idea, investigating a regression, auditing a benchmark, comparing approaches, or deciding whether a proposal earns its place in check-garment, even if the user does not name "/empirical-research".
---

# Check-garment empirical research

> Active locked set (ER-01, ER-02, ER-03, ER-04, ER-05, ER-06) cherry-picked by owner.

Run this protocol whenever a new ask, feature proposal, bug fix, or optimization arrives in `check-garment`. Always read [design-principles](../design-principles/SKILL.md) and [project-goals](../project-goals/SKILL.md) first. End every research pass with an explicit verdict (`ADOPT`, `ADAPT`, `REJECT`, or `DEFER`) backed by runnable evidence.

## Protocol and rules

### ER-01 · Principle and goal alignment gate first

- Before writing feature code, check the ask against every locked `DP-*` principle and `PG-*` subsystem goal.
- State explicitly which principles support it, which principles constrain or block it, and which subsystem metric it should move.
- Output one clear call: `ADOPT` (fits cleanly), `ADAPT` (needs a scope or boundary change first), `REJECT` (violates a core principle or non-goal), or `DEFER` (unproven need). Agreement is not the default.

### ER-02 · Local codebase and prior-evidence grounding

- Inspect `src/check_garment/`, `tests/`, `assets/`, `CHANGELOG*.md`, and prior benchmark reports before proposing new subsystems, catalogs, or external dependencies.
- Check whether an existing command (`pieces`, `measure`, `sloper`, `atlas`, `baker`) already covers the need or failed on a documented edge case. Cite exact file paths, test outputs, or measured numbers.

### ER-03 · Lock-before-verify blind eval protocol

- Whenever testing whether a `check-garment` change improves garment pattern decisions:
  1. Freeze candidate patterns, `check-garment` outputs, and grading scripts with SHA-256 hashes before launching CLO 3D.
  2. Never feed CLO 3D outputs back into pattern selection for that batch.
  3. Re-simulate unmodified control patterns to measure CLO 3D run-to-run jitter separately from real deltas.
  4. Report aggregate metrics, control spread, and every individual regression with its physical limiter.

### ER-04 · Suspect the evaluator first and test adversarial negatives

- When a benchmark drops to unexpected `0/N` or jumps to suspicious `100%`, audit the measurement and grading scripts before blaming or tuning the solver.
- Run negative regression cases on every gate: blank, stale, or duplicate images, wrong camera view, out-of-range red zone, NaN or missing inputs, invalid craft readings, narrow `4.3 mm` strips, and `> 140 cm` long patterns.
- If a grader bug is found after lock, keep the official locked score on record and report the post-fix replay score separately on unchanged artifacts.

### ER-05 · Real-artifact proof and 7-question benchmark discipline

- Verify against real artifacts (actual DXF, ETCAD, and CLO files, actual stdout JSON, actual mesh edge lengths, actual baked HTML), never proxies or `"it compiles"`.
- For any speedup, latency, or accuracy number used to pick an option, check all 7 questions: (1) limiter named from profiling, (2) both sides tuned equally, (3) math respects physical and hardware bounds, (4) errors counted and outputs validated, (5) `>= 5` alternating runs with median and range, (6) end-to-end share measured, and (7) confirmed work ran inside the timed region. Mark the verdict `INCONCLUSIVE` when any required check is missing.

### ER-06 · Encode repeated lessons into scripts and skill evals

- When an empirical check uncovers a durable rule or recurring bug, add a deterministic test (`tests/`), a triad check (`scripts/verify_triad.py`), or a decision eval case (`evals/evals.json`) instead of adding more prose rules.
- After editing any of the 3 elemental skills, run the triad verifier:

```bash
python3 .agents/skills/empirical-research/scripts/verify_triad.py --verify
```

## Decision memo output format

Use this five-part structure when delivering an empirical research conclusion:

1. **Verdict.** `ADOPT`, `ADAPT`, `REJECT`, or `DEFER` followed by one sentence stating the call.
2. **Principle check.** Cited `DP-*` IDs (pass, tension, or blocker).
3. **Goal and metric target.** Cited `PG-*` ID, verified baseline, noise floor, and expected move.
4. **Empirical evidence.** Exact commands run, real artifacts checked, negative cases, and what remains unverified.
5. **Smallest next experiment or change.** One concrete, reversible next step, or why to drop the ask.
