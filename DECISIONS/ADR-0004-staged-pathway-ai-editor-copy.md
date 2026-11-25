# ADR-0004: Staged pathway to the AI editor-copy application (gates + degradation ladder)

- Date: 2026-11-05 (UTC); renumbered 2026-11-25 from ADR-0003 to resolve a numbering collision with `ADR-0003-claude-arbitration-spike.md` (the spike ADR is load-bearing in active sign-offs and keeps the number).
- Status: proposed (Gate-0 owner confirmation pending — see `common/questions-for-manas.md` §F; goal escalated 2026-11-25 to a fully autonomous editor trained on owned project data — see `research/claude-context-pack-2026-11-25.md`; dates need re-baselining)

## Context

The owner cannot commit to a single pathway toward the end goal: a standalone application where an editor answers a few prompts and a dynamically etched per-client template drives the rest of the edit, at ~80% of an editor's performance and ~INR 10,000/month per AI copy. His constraints: no path that can end in a dead end with no success date; thoroughness over speed; direct competitors and the concept space must be torn down first. Two builds already exist in `builds/` (reactcut-pilot detection; behavior-capture + tracker), and a fresh teardown of 8 competitors + the research frontier + the moat was completed 2026-11-05 (`research/Pathway_Decision_Report.pdf`).

## Decision

1. **Adopt the four-stage gated pathway** (report §6): A real-footage benchmark (Nov 5–28, 2026) → B template assembly (→ Jan 9, 2027) → C agentic refinement via premiere-pro-mcp (→ Mar 6, 2027) → D standalone app (→ Apr 3, 2027). Each stage ends in a pass/fail gate measured against editor ground truth, never self-assessment.
2. **Define "80% of an editor" as 80% of the mechanical/structural pass** (the ~8h trim + assembly work), not the creative finish. Benchmark protocol: cut-point agreement (±0.5s), kept/killed recall, structural elements present, blind second-editor review.
3. **Adopt the degradation ladder as the anti-dead-end mechanism**: if any gate fails, the program drops one rung to a state that is itself a product with a market (detection → Gling/TimeBolt shelf; template assembly → bespoke enterprise value; audio-only silence removal → AutoCut shelf; capture+analytics is always on).
4. **Unit economics ceiling confirmed feasible**: INR 1,824/copy/month at 100 editors (16% of the ceiling; marginal cost INR 324; break-even 16 editors). Dev team is the dominant cost, not compute.
5. **Moat position**: per-editor style cloning is unoccupied commercially (verified 2026-11-05 across product pages and changelogs); closest rivals are autocomplete-level (Arsaze Tab), color-only (Imagen), or bespoke enterprise (Mosaic). Study competitors from their published surfaces (pricing, docs, MCP tool lists) — no reverse-engineering of internals (ToS/legal exposure, and unnecessary: invideo published its full agent tool list).

## Alternatives considered

- **Jump straight to the agent app (prompt → finished edit)** — rejected: skips ground-truth measurement; style cloning is an unsolved research problem, and betting the program on it with no fallback is exactly the dead-end risk the owner ruled out.
- **Buy/white-label an existing tool (AutoCut, Gling, Opus)** — rejected as the core: their per-account pricing (USD 15–100/month) at 100-editor scale exceeds the ceiling for tools that do less than our detector already does, and none carry our captured-style moat. Rejected as components too — export formats and plugin surfaces remain useful references, not dependencies.
- **Pivot to a clip finder (Opus/Vizard shelf)** — rejected: crowded INR/USD-29 commodity with no moat; contradicts the mission and the floor's Premiere-first workflow.

## Consequences

- Every stage consumes the previous stage's real output; no stage starts without a passed gate or a conscious rung-drop.
- The owner gets dated go/no-go numbers (first: Nov 28, 2026) instead of optimism; the boss update rests on verified competitor pricing and computed economics.
- Risk carried: the style-cloning core (Stage B learning) may prove too hard — accepted because templates degrade to hand-tuned JSON and the capture data compounds either way.

## Follow-ups

- Gate-0 owner confirmations (report §8 + questions §F): reference editors + consent, 10-video dataset, 80% definition weights, dev-team and editor-cost assumptions.
- ADR upgrades to "accepted" when the owner confirms; gates A–D tracked in HANDOFF entries.
