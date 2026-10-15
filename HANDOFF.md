# HANDOFF — session-to-session context persistence

**Rule:** every merged PR appends one entry at the TOP of the log. No exceptions (see SPEC §4). This file is how the workspace never loses context.

Entry template:

```markdown
## YYYY-MM-DD (UTC) — <short title>
- Issue: #N (or "direct")
- PR: #N (or "direct commit")
- What changed: <bullet list>
- ADRs touched: <list or "none">
- Risks / follow-ups: <list or "none">
- Next action: <single most important next step>
```

---

## 2026-10-15 (UTC) — Repo bootstrap: four-agent workspace architecture

- Issue: direct
- PR: direct commit to main (Phase 0 bootstrap; branch protection not yet enabled — owner manual step)
- What changed:
  - Governance docs: README (operating model + Topic Atlas), SPEC, NON_GOALS, ROADMAP, this HANDOFF.
  - DECISIONS/ with ADR-0001 (workspace operating model).
  - 4 agent sub-trees: 01-hardware-compute, 02-media-intelligence, 03-editor-integration, 04-ops-assurance (missions for 02–04 are provisional until owner spec lands).
  - Owner-intent lane: `inputs/` with protocol + distilled initial brief; `scratchpad/` for rough work (scratchpad0.txt moved here); `common/` cross-agent space (findings + questions-for-manas); `research/` comparator log (first entry filed).
  - workspace/ run contract (RUN_CONTRACT.md + run_contract.schema.json).
  - .github/: PR template, session-task issue template, dependabot (github-actions only until pip deps exist), scripts/ci/policy_gate.py with commit-identity enforcement. **The 3 CI workflow YAMLs are written and self-tested but NOT pushed** — GitHub rejected the push because App `creative-suite-ai-deal` lacks the Workflows permission; they are held ready for the next push after the owner grants it (ROADMAP manual step A).
  - .gitignore hardening: *.pem and token files can never be committed.
- ADRs touched: ADR-0001 (created).
- Risks / follow-ups:
  - CI is not live until the owner grants **Workflows: read & write** to the App and the pending workflow files are pushed (scripts/pending-workflows/ on the agent machine).
  - Labels + branch protection must be created manually by the owner (App token lacks issues/admin permissions).
  - Agent folder missions 02–04 are inferred, not owner-confirmed.
- Next action: owner commits the full specification + task goals into `inputs/`, then answers the phase-0 question set in `common/questions-for-manas.md`.
