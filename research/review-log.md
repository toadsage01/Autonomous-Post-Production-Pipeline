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

## R-003 — Pathway report claims vs external verification (2026-11-05)

- **Our claim (owner-directed session):** (1) no commercial product clones a specific human editor's editing style; (2) competitor pricing as cited in the pathway report; (3) per-copy cost INR 1,824/month at 100 editors vs the INR 10,000 ceiling; (4) the staged pathway has no dead end.
- **External view:** competitor pricing re-verified on official pages (opus.pro/pricing, gling.ai/pricing, autocut.com, timebolt.io, descript.com, invideo.io, capcut.com) — two domain corrections found (AutoCut at .com not .ai; TimeBolt at .io not .com). Moat check verified on arsaze.com (Tab Auto Edit = autocomplete-level: pause lengths, filler habits, accept/reject memory; keypress-gated) and Adobe's Premiere AI Assistant beta announcement (prep-only, "creative judgment stays with the editor", no style learning). Frontier scan: EditDuet (SIGGRAPH 2025), GLANCE (MM 2026), LAVE (IUI 2024) — none learns a specific editor's style; invideo's published MCP tool list confirms agent-NLE scope without touching editor-style capture.
- **Agreement:** all load-bearing claims held under verification; closest-style-competitor table in the report reflects what rivals' own pages say, not our characterization.
- **Divergence:** none material. One correction absorbed mid-research: LAVE is IUI 2024 (not CHI), affiliations U Toronto; Leake et al. 2017 is the Stanford/Adobe work.
- **Resolution:** claims published in `research/Pathway_Decision_Report.pdf` with per-claim sources (§9). Economics computed by script (`scripts/economics_model.py` on the agent machine, assumptions listed in report Table 3) — re-runnable if the owner corrects Q-G-4 inputs.
- **Not externally verified:** the 80% benchmark thresholds themselves (Gate A: 70% recall / ≤10% false-cuts / ≤0.5x runtime) — these are engineering targets to be measured, not facts.
