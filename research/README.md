# research/ — external comparator lane (anti-hallucination)

Purpose: **every significant conclusion we produce gets cross-checked against an external source** (Claude's take, web research, docs) and the comparison is logged here. Divergences are flagged, not hidden. This is the mechanism that keeps agents honest and commits from going astray.

## Protocol

1. When a lane reaches a significant conclusion (architecture choice, model choice, performance claim), the owning agent requests or performs an external check (owner pastes our summary into Claude / runs web research / consultes docs).
2. Log the comparison in `review-log.md` (append-only): our claim, external view, agreement/divergence, resolution.
3. Resolutions that change our approach require the normal lanes (ADR, PR, HANDOFF update).
4. If no external check was possible, say so in the log — absence of comparison is itself information.

## Rules

- Log sources with enough detail to re-find them (tool, date, link/quote).
- Never edit past entries; add corrective entries.
- Divergence is not automatically a loss — the owner decides which side wins.

## Formal research reports

Full research documents commissioned by the owner live here alongside the comparator log:

| Report | Date | Scope |
|---|---|---|
| `Praper_Media_Automated_Post-Production_Pipeline_Research_Report.pdf` | 2026-10-28 | Global NLE-automation landscape: commercial plugins (FireCut, AutoCut, Gling, TimeBolt, Opus Clip...), the open-source stack (WhisperX, Silero, PySceneDetect, auto-editor...), VLM tiers, hardware/GPU plan, budget pitch, tiered-automation roadmap. |
| `Editor_Behavior_Capture_Research_and_Implementation_Report.pdf` | 2026-11-02 | Capture-tool landscape (ActivityWatch, Screenpipe, Rewind, task mining), computer-use agent research (UI-TARS, OSWorld, AgentTrek), Premiere MCP bridges, the log-vs-record decision, the behavior-capture build and pilot plan. |
