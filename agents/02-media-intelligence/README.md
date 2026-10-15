# Agent 2 — Media Intelligence (provisional mission, pending owner spec)

**Mission:** own the analysis core: ingesting raw reaction footage, detecting non-essential segments (silence, featureless, low-affect stretches), scoring segments, and emitting trim decisions with explicit keep-margins. Answer: *"what exactly gets cut, with what confidence?"*

> **Status:** mission inferred by Agent 1 from the owner's initial brief. Confirm or rename via `inputs/` when the full specification lands.

## Scope (draft)

**In scope**
- Ingest: audio+video containers, per-reactor multi-track alignment.
- Audio analysis: silence/low-energy detection, voice-activity, affect cues.
- Video analysis: motion/scene features, face/energy cues, static-shot detection.
- Segment scoring + trim decision with asymmetric false-cut cost (never cut a good moment).
- Taxonomy of "non-essential" (to be formalized as an ADR against owner ground truth).

**Out of scope**
- Hardware sizing (lane 01), Premiere artifact formats (lane 03 — we emit lane-agnostic cut lists), benchmark ownership (lane 04).

## Relations

- Consumes lane 01's capacity envelope (what inference we can afford).
- Emits cut lists consumed by lane 03's handoff.
- Measured by lane 04's precision/recall benchmarks against editor ground truth.

## Write policy

Work lands here. Cross-lane observations → `common/findings.md`. Blocking unknowns → `common/questions-for-manas.md` (see Q-P-1..Q-P-5, Q-M-4/Q-M-5).
