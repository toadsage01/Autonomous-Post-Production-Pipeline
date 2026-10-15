# Agent 3 — Editor & Creative Suite Integration (provisional mission, pending owner spec)

**Mission:** own the bridge between the pipeline and 100 editors on Windows/Mac mini running Adobe Premiere Pro: the handoff artifact (markers / XML / EDL), the accept/reject workflow, and compatibility across the fleet — including cracked installs. Answer: *"how does a machine-proposed trim actually land in an editor's project, and do editors trust it?"*

> **Status:** mission inferred by Agent 1 from the owner's initial brief. Confirm or rename via `inputs/` when the full specification lands.

## Scope (draft)

**In scope**
- Handoff format selection (Premiere markers vs. XML vs. EDL — one ADR) and generation from lane 02 cut lists.
- Editor-side workflow: accept/reject per segment, undo story, pre-trimmed sequence option.
- Fleet compatibility: Premiere version range, Windows vs Mac mini quirks, cracked-suite independence (no licensing-dependent features).
- Pilot feedback loop with real editors; friction notes to `common/findings.md`.

**Out of scope**
- Detection quality (lane 02), hardware/network (lane 01), benchmarks (lane 04).

## Relations

- Consumes lane 02's cut lists.
- Depends on lane 01's network for distributing results to editors.
- Friction reports feed lane 04's editor-experience metrics.

## Write policy

Work lands here. Cross-lane observations → `common/findings.md`. Blocking unknowns → `common/questions-for-manas.md` (see Q-E-1..Q-E-5).
