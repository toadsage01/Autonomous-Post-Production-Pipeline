# review-log.md — comparator entries (append-only)

## R-001 — Repo bootstrap architecture vs owner's past-AI blueprint (2026-10-15)

- **Our claim (Agent 1):** bootstrap of four-plane governance + 4 agent sub-trees + inputs/common/scratchpad/research lanes + CI policy gates, adapted to this mission.
- **External view:** the owner's scratchpad0 preserves four prior AI-session responses (GLM workspace plan, 4-plane proposal, myforge implementation notes, and a full starter repo spec). Cross-check done against those transcripts.
- **Agreement:** governance file set (SPEC/NON_GOALS/ROADMAP/HANDOFF/DECISIONS), run contract, PR/issue templates, policy gates + dependency audit + smoke workflows, size caps, override labels, ADR requirement — all match the blueprint's intent and are implemented.
- **Divergence:** (1) blueprint proposed `requirements.txt` + pip dependabot from day one; we ship a placeholder and enable dependabot for `github-actions` only until real dependencies exist (avoids false dependabot errors on an empty manifest). (2) blueprint's policy gate did not enforce commit identity; we added author/committer checks because the owner's no-bot-history rule outranks the template. (3) blueprint's `workspace/` sits in a generic path; we kept it but anchored lane missions to the Praper Media mission rather than generic agent workspace work.
- **Resolution:** divergences accepted as owner-intent-driven adaptations (scratchpad0 explicitly allows improvement: "you're free to improve the whole thing and provide suggestions").
- **Not externally verified:** whether GitHub Actions workflows trigger on pushes made via the GitHub App installation token — to be confirmed once workflows are live (see R-002).

## R-002 — Push rejection: App lacked `workflows` permission (2026-10-15)

- **Our claim (Agent 1):** the bootstrap (including 3 workflow YAMLs) would push cleanly with the installation token.
- **External view (GitHub API, empirical):** push rejected — "refusing to allow a GitHub App to create or update workflow `.github/workflows/ci-smoke.yml` without `workflows` permission".
- **Agreement:** n/a — this is a hard empirical correction.
- **Divergence:** our assumption that `contents: write` sufficed was wrong; workflow files additionally require the App-level **Workflows: read & write** permission (granted only by the owner in the GitHub UI).
- **Resolution:** bootstrap pushed WITHOUT the 3 workflow files (all other content landed); the YAMLs are finished, self-tested, and held at `scripts/pending-workflows/` on the agent machine for immediate push once the owner grants the permission (ROADMAP Phase 0, manual step A). Lesson recorded: token-scope reality must be tested empirically, not assumed — exactly what this comparator lane is for.

<!-- Append new comparator entries below using the same structure. -->
