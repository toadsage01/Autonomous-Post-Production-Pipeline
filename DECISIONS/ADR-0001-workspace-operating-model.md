# ADR-0001: Four-plane workspace operating model with 4 agent sub-trees

- Date: 2026-10-15 (UTC)
- Status: accepted

## Context

The owner runs 4 parallel GLM-5.3 agent sessions against this repository (plus prior experience captured in `scratchpad/scratchpad0.txt` from GLM/Copilot/Gemini sessions). Past failure modes observed by the owner: context drift across sessions, scope creep, agents editing tests to pass, dependency hallucination, giant mixed-scope PRs, and burnout from reviewing everything. The mission (automating reaction-video trimming for Praper Media) is multi-domain: hardware/compute, media analysis, editor-suite integration, and operations — no single agent lane can hold all of it.

## Decision

Adopt a **four-plane operating model** (Product / Execution / Integration / Assurance) with:

1. **4 agent sub-trees** (`agents/01-hardware-compute`, `02-media-intelligence`, `03-editor-integration`, `04-ops-assurance`), each with a unique goal; the owning agent writes mainly to its own sub-tree.
2. A **common cross-agent space** (`common/`) for findings that belong to another lane's domain — read by all, written append-style.
3. An **owner-intent lane** (`inputs/`) — the owner commits thoughts/updates as dated text files; newest input is authoritative intent.
4. **Rough-work quarantine** (`scratchpad/`) — unpolished notes never mix with governance docs.
5. A **comparator lane** (`research/`) — external AI/web research logged against our own conclusions to detect hallucination and drift.
6. **CI-enforced policy gates** (`scripts/ci/policy_gate.py`) implementing: required PR sections, HANDOFF.md update, dependency justification, `test-change-approved` for test/CI edits, ADR requirement for architecture paths, PR size cap with `size-exempt` override, and **commit-identity enforcement** (all commits authored+committed as `Manas Ranjan <iammanas17@gmail.com>`, zero bot presence).
7. **Run contract** per working session (`workspace/`) bounding task, budget, permissions, risk, rollback.

## Consequences

- Context survives session boundaries via `HANDOFF.md` + `inputs/` + per-agent `notes.md`; the cost is mandatory bookkeeping in every PR.
- Multi-agent write conflicts are structurally prevented (one lane, one sub-tree); the cost is a coordination hop through `common/findings.md` for cross-domain issues.
- The identity rule means the owner's history shows human-authored work only; the cost is that every agent session must set repo-local git identity before committing.
- Assurance checks add CI latency; the payoff is blocking the owner's observed failure modes mechanically rather than by vigilance.

## Alternatives considered

- **Single mono-folder with 4 agents sharing one tree** — rejected: write conflicts, unclear responsibility, blame-diffusion across agents.
- **4 separate repositories** — rejected for now (owner explicitly preferred 4 sub-trees inside this repo; separate repos can be carved out later if a lane matures, per scratchpad0's note).
- **Full myforge-style orchestration dependency** — rejected for bootstrap: this repo must stand alone initially; integration with the myforge stack is a future decision, not a bootstrap dependency.

## Follow-ups

- Owner creates labels + branch protection manually (App token lacks permission).
- Missions of `agents/02–04` to be confirmed against the owner's full specification when it lands in `inputs/`.
- First real PR will validate the policy-gates workflow end-to-end.
