# ADR-0002: Owner-commissioned engineering builds under `builds/`

- Date: 2026-11-05 (UTC)
- Status: accepted

## Context

Work commissioned directly by the owner (outside the 4 parallel agent lanes)
has produced two complete, tested engineering artifacts — a dead-stretch
detection pilot (`reactcut-pilot`) and an editor behavior-capture pipeline
(`behavior-capture` with the `Editor_Tracker.xlsx` workbook) — plus two
research reports. The repo needs a home for lane-independent, owner-directed
builds that does not violate the one-lane-one-sub-tree write policy, does not
mix unpolished work into governance docs (scratchpad is for rough notes, not
code), and keeps `research/` focused on comparator logging while still
holding the formal research documents.

## Decision

1. Add a top-level **`builds/`** directory for owner-commissioned engineering
   artifacts. Each build is self-contained with its own README and tests;
   generated outputs (demo data, test media) are gitignored and regenerable
   via the build's `demo/` scripts.
2. Formal research reports (PDF) live in **`research/`** alongside the
   comparator log, dated by their content.
3. Program-level status for owner review lives in **`STATUS.md`** at the
   root; session bookkeeping continues in `HANDOFF.md` per the standing rule.
4. Lane agents consume builds read-only and file lane-relevant observations in
   `common/findings.md`; when a build graduates into a lane (e.g.
   reactcut-pilot → agents/02 as the Phase 2 engine), that migration is a
   future ADR.

## Consequences

- The four-plane write policy stays intact: nothing here edits an agent
  sub-tree.
- `builds/` content is held to the same bar as lane code: tested, documented,
  and committed under the owner identity with HANDOFF updated.
- Slight duplication risk between build READMEs and lane notes is accepted;
  `common/findings.md` is the reconciliation point.

## Alternatives considered

- **Dropping builds directly into agent sub-trees** — rejected: violates the
  write policy and mixes owner-directed work into provisional lane missions.
- **A separate builds repository** — rejected for now: owner review is easier
  in one place; extraction can follow the same path ADR-0001 reserved for
  mature lanes.

## Follow-ups

- When the owner's full specification lands in `inputs/`, confirm or rename
  the provisional lane missions and decide which builds migrate where.
