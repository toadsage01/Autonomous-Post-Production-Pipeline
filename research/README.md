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
