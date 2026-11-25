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

## 2026-11-25 (UTC) — Goal escalation to full autonomy: Claude context pack + market/technique delta (ADR renumber)

- Issue: direct (owner: plan changed from trim assistants to a fully autonomous editor trained on owned data; asked for a paste-ready Claude Pro context pack before the plan expires ~Nov 30)
- PR: direct commits to main
- What changed:
  - `research/claude-context-pack-2026-11-25.md` — the master context pack for Claude Pro sessions: mission change, asset inventory (raw + .prproj corpus = moat), current program state (spike v1, S3E7 findings, F-002), verified 3-week market delta, technique scan (WeVisCut arXiv 2610.38352, Gemini per-pass costs, QLoRA-on-16GB feasibility, retrieval-over-past-projects = open field), prioritized research agenda, 5-day sprint (Nov 25-30), feature-inventory protocol with 16 seeded features, kickoff prompt.
  - ADR collision resolved: my pathway ADR renumbered ADR-0003 -> ADR-0004 (the claude-arbitration-spike ADR-0003 is load-bearing in the spike README sign-offs and keeps its number). DECISIONS index and live references updated; append-only logs untouched.
  - Market delta (verified 2026-11-25): nobody trains on video edit history yet; perimeter building fast — Ponder (style cards, "you don't train a model"), AutoEdit "Project DNA" (prproj pattern mining, affiliate-documented only), Cardboard .prproj import (Nov 2), Arsaze Tab learn-from-my-edits, Mosaic Motion GVA, Lemonpeel Mumbai USD 1M pre-seed; Adobe Premiere 27.0 (MAX, Nov 10) previewed local MCP for native project files — private beta early 2027. Window for a trained-on-your-projects editor: quarters, not years.
- ADRs touched: ADR-0004 (renumbered from ADR-0003, status note updated).
- Risks / follow-ups:
  - The 5-day sprint depends on owner inputs: S3E7 raw .mov access, 2-3 more .prproj files for the four-job validation, client-privacy sign-off for frames-to-API.
  - Adobe's local-MCP private beta (early 2027) is the moat clock — any agent vendor could bolt "learn from your project files" once it ships.
  - Dates in ADR-0004/Pathway report need re-baselining against the escalated goal (the pack's Day-5 deliverable includes this).
- Next action: owner pastes `research/claude-context-pack-2026-11-25.md` into Claude Pro and runs Day 1 of the sprint; raw S3E7 file to the box converts every synthetic number into a real one.

---

## 2026-11-05 (UTC) — First real editor project (S3E7) extracted and compared with the blind tests

- Issue: direct (owner: "check this .prproj, convert to XML, compare against the first blind test"; push without PR)
- PR: none, direct push to branch `editor-agent` at owner's instruction
- What changed:
  - `builds/editor-agent/editor_agent/prproj.py` — reads a .prproj (gzip XML), resolves Sequence → Track → Clip → Media, writes the editor's removed ranges as ground truth plus an edit profile; optional `--xml` dump. Tested on a hand-built mini project.
  - `score.geometry_ceiling` — best possible recall for a given detector bin size, padding and minimum trim.
  - `builds/editor-agent/data/S3E7/` — S3_EP7.prproj (force-added; root .gitignore excludes *.prproj), ground truth (300 trims), profile.
  - `builds/editor-agent/results/S3E7-comparison.md` — comparison matrix vs blind tests, task coverage, gap profile, ceilings.
  - Status page and README updated; `common/findings.md` F-002 for lane 02.
- ADRs touched: none.
- Risks / follow-ups:
  - Spike v1 has not run on S3E7: the raw `FROM S3 EP7 REACTION.mov` is not in the repo.
  - reactcut geometry caps recall at 62.2% on this editor (F-002); parity needs finer bins.
  - Layout switches (187) and episode in/out (515 clips) are uncovered tasks; multicam angles not decoded yet.
- Next action: run spike v1 on the S3E7 raw with `--groundtruth data/S3E7/S3_EP7_groundtruth.json`, after lane 02 makes bin size and padding configurable.

---

## 2026-11-05 (UTC) — Pathway decision: competitor teardown, moat verification, staged plan (ADR-0003 proposed)

- Issue: direct (owner: pathway indecision; INR 10k/copy budget; standalone-app end goal; "reverse engineer competitors" request)
- PR: direct commits to main
- What changed:
  - `research/Pathway_Decision_Report.pdf`: 8-product teardown from official pricing pages (2 domain corrections: autocut.com, timebolt.io), frontier scan (EditDuet SIGGRAPH 2025, GLANCE MM 2026, LAVE IUI 2024, Adobe Premiere 26.5 + AI Assistant public beta — prep-only), moat check (no product clones a specific editor's style; Arsaze Tab = autocomplete-level; Imagen = color-only; Mosaic = bespoke enterprise), unit economics (INR 1,824/copy/month at 100 editors, marginal INR 324, break-even 16 editors, value ~1.7x ceiling), four gated stages to the standalone app (Apr 3, 2027) with a degradation ladder.
  - `DECISIONS/ADR-0003`: the staged pathway, proposed.
  - `common/questions-for-manas.md` §F: Gate-0 blocking questions (reference editors + consent, 10-video ground-truth dataset, 80% definition weights, two economics assumptions, committed date).
  - `research/review-log.md` R-003: comparator entry for every load-bearing claim in the report.
- ADRs touched: ADR-0003 (created, proposed).
- Risks / follow-ups:
  - Gate A (Nov 28) is blocked only on the owner's dataset: 10 finished videos + raw footage from 2-3 consented reference editors.
  - Reverse-engineering verdict: study competitors from published surfaces (pricing, docs, MCP tool lists — invideo published its full agent surface); no decompiling. Recorded in report §4.3 and ADR-0003.
  - Style-cloning (Stage B learning) is genuinely unsolved research; mitigated by the hand-tuned template fallback — the accepted program risk.
  - New owner intent landed mid-session (scratchpad2.txt / scratchpad/scratchpad1.txt): early goal confirmed at ≥75% of a human editor rising toward 100%; a Vercel status page for the reporting manager is wanted; repo is the owner's personal account and must not be publicized to the internal org — write-policy confirmation for this session logged as Q-G-6.
- Next action: owner answers Q-G-1..Q-G-6 (questions §F); dataset assembled by Nov 21; Gate A benchmark lands Nov 28.

---

## 2026-11-05 (UTC) — Spike v1: Claude arbitration over reactcut + editor-parity scoring

- Issue: direct (owner intent in `scratchpad/scratchpad1.txt`: 75%-of-an-editor agent on Claude's harness)
- PR: branch `editor-agent` (not merged)
- What changed:
  - `builds/editor-agent/` — spike v1: reactcut-pilot as detector (read-only), Claude Agent SDK tier that decides only low-confidence segments (signals + optional 6-frame contact sheets), speech guard, ground-truth parser for the editor's Premiere FCP7 XML, parity scorer (recall >= 0.75, false cuts <= 1%), runner reporting detector vs detector+agent, stdio MCP server, plugin marketplace (`reaction-trim`), Vercel status page, prep checklist README. 5 tests, lint clean.
  - `results/synthetic-v1.json` — both arms recall 0.767 / 0 false cuts on the synthetic raw; agent reviewed 1 segment, confirmed the trim, 4 turns, ~$0.04.
  - `.claude/hooks/session-start.sh` + `.claude/settings.json` — cloud sessions rebuild the root `.venv` from the repo.
  - `DECISIONS/ADR-0003` (proposed); ADR index now lists 0002 and 0003.
- ADRs touched: ADR-0003 (created, proposed).
- Risks / follow-ups:
  - Synthetic data only; the agent tier's value is unmeasured until a real raw + editor XML runs.
  - Frames go to the Anthropic API when enabled; needs client-privacy sign-off (Q-O-3) or `--no-frames`.
  - huggingface.co blocked in the cloud environment; ASR word snapping waits on network or the local box.
- Next action: owner provides one trimmed raw + the editor's FCP7 XML export (see `builds/editor-agent/README.md` Preps §1).

---

## 2026-11-05 (UTC) — November engineering builds + research, ready for owner review

- Issue: direct (owner instruction: "update everything over there")
- PR: direct commits to main (branch protection still not enabled — owner manual step B pending)
- What changed:
  - `builds/reactcut-pilot/` — dead-stretch detection prototype: audio/video fusion scoring with confidence, keep-margins, FCP7 XML sequence + marker export, HTML review report, watch-folder mode. Verified end-to-end on synthetic media.
  - `builds/behavior-capture/` — consent-gated editor telemetry: foreground logger (Win/macOS/Linux), ActivityWatch adapter, in-Premiere ExtendScript probe (14/14 harness checks), session merge engine with workbook write-back, Style Card generator for Claude context. Verified on a 2-editor × 2-day synthetic dataset.
  - `builds/Editor_Tracker.xlsx` — measurement workbook: registry with consent gate, auto-filled session log, live style profiles, pilot KPIs + ROI, self-check Review (4/4 PASS). Ships with 7 labeled demo rows.
  - `research/` — two formal reports: automated post-production pipeline research (2026-10-28) and editor behavior capture research & implementation (2026-11-02).
  - `STATUS.md` — owner-review status with ROADMAP mapping, pilot proposal, and boss talk track.
  - `DECISIONS/ADR-0002` — the `builds/` directory decision.
- ADRs touched: ADR-0002 (created).
- Risks / follow-ups:
  - Both builds are verified on synthetic data only; first real 2h raw file + editor ground truth is the top validation gap.
  - behavior-capture deployment needs premiere-pro-mcp on editor machines (MIT, `execute_extendscript`) or any CEP panel.
  - Consent gate is enforced in code; the written consent artifact itself is an owner-side process.
- Next action: owner picks 2 volunteer editors for the 2-week measured pilot (see STATUS §4).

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
