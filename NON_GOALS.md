# NON_GOALS — what this workspace deliberately does NOT do

Guarding against scope creep is a first-class requirement here. When in doubt, add to this file rather than quietly expanding scope.

## Process non-goals

1. **No autonomous merge-to-main.** Every merge requires a PR, passing checks, and owner review.
2. **No unbounded context ingestion.** No agent ever dumps the full repo into its context; work from bounded packs (repo map + task files + top-K).
3. **No giant mixed-scope PRs.** Hard cap 40 files / 1200 changed lines; split or justify with `size-exempt`.
4. **No test/CI edits without explicit approval** (`test-change-approved` label). An agent never weakens a gate to make its own change pass.
5. **No silent architecture changes.** Anything touching `agents/`, `workspace/`, `scripts/ci/`, `.github/` requires a `DECISIONS/` ADR update.
6. **No bot identities in history.** Every commit is authored and committed as Manas Ranjan; no Co-Authored-By or Generated-by trailers, ever.
7. **No untracked decisions.** Merger without a `HANDOFF.md` update is invalid.

## Product non-goals (current phase)

1. **Not replacing editors' creative judgment.** The pipeline proposes trims; editors accept/adjust. We remove the mechanical pass, not the editorial brain.
2. **Not building a video editor.** Output lands in Premiere Pro via handoff artifacts; we do not compete with the suite.
3. **Not solving final-edit automation yet.** Only the first-pass trimming problem is in scope now (color, sound design, pacing, titles are out).
4. **Not depending on genuine Adobe installs.** Some editor machines run cracked suites; the handoff format must work regardless of licensing.
5. **No cloud-first architecture.** The design centers on the local dual-RTX-5060 Ubuntu box. Cloud calls are a fallback tier, not the default path.
6. **No multi-tenant SaaS ambitions in this phase.** Internal tooling for Praper Media first; productization is a later decision, not a silent drift.
