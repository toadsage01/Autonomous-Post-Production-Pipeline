# Agent 4 — Operations & Assurance (provisional mission, pending owner spec)

**Mission:** own trust in the system: evaluation benchmarks (does the trim match editor ground truth?), reliability/cost gates, observability, the comparator protocol (`research/`), and CI policy enforcement. Answer: *"how do we prove the pipeline is right, cheap enough, and not drifting?"*

> **Status:** mission inferred by Agent 1 from the owner's initial brief. Confirm or rename via `inputs/` when the full specification lands.

## Scope (draft)

**In scope**
- Benchmarks: precision/recall on editor-verified cuts, runtime per footage-hour, VRAM peak, editor-hours saved (the headline metric).
- Reliability gates in CI: policy gates (already bootstrapped in `scripts/ci/policy_gate.py`), dependency audit, smoke path.
- Comparator protocol operation: keeping `research/review-log.md` fed; flagging divergences.
- Observability: per-run timeline of logs/decisions/budget; failure taxonomy.
- Drift control: HANDOFF completeness checks, weekly stability ritual (refactor debt, flaky tests, architecture review checkpoint).

**Out of scope**
- Producing detection improvements (lane 02 — we only measure them), infra choices (lane 01 — we set thresholds they meet).

## Relations

- Measures lanes 01–03.
- Owns the CI machinery all lanes must pass.
- Liaison to `research/` (anti-hallucination comparator).

## Write policy

Work lands here. Cross-lane observations → `common/findings.md`. Blocking unknowns → `common/questions-for-manas.md` (see Q-O-1..Q-O-5).
