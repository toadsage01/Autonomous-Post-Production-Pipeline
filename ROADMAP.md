# ROADMAP

Phased, risk-ordered. Each phase ends with a `HANDOFF.md` entry and, where architecture moves, an ADR. Dates are set by the owner's input files, not by agents.

## Phase 0 — Bootstrap (DONE, 2026-10-15)

- [x] Repo cloned via GitHub App installation token (App 5304473 / Installation 171080308).
- [x] Four-plane governance docs: SPEC, NON_GOALS, ROADMAP, HANDOFF, DECISIONS.
- [x] 4 agent sub-trees with provisional missions + common space + inputs/ + scratchpad/ + research/.
- [x] Workspace run contract (docs + JSON schema).
- [x] GitHub templates (PR, session-task issue), dependabot, CI policy gate script.
- [x] Commit identity enforcement wired into policy gate.
- [x] Bootstrap pushed to main (without workflow files — blocked by App permissions, see below).
- [ ] **Owner manual step A (blocks CI):** GitHub → Settings → Developer settings → GitHub Apps → **creative-suite-ai-deal** → Permissions & events → Repository permissions → **Workflows: Read & write** → Save. The 3 ready-made workflow files wait in the agent workspace (`scripts/pending-workflows/`); they get committed and pushed as the very next commit after you grant this.
- [ ] **Owner manual step B:** create labels (`session-task`, `size-exempt`, `decision-exempt`, `test-change-approved`) and enable branch protection on `main` (require Policy Gates / Dependency Audit / CI Smoke, PR review, dismiss stale approvals, block force-push). The App token cannot do these.

## Phase 1 — Specification & hardware foundation (current)

- [ ] Owner commits full specification + task goals into `inputs/`.
- [ ] Agent 1 refines `common/questions-for-manas.md` with the owner; answers land back in `inputs/`.
- [ ] `agents/01-hardware-compute/`: hardware audit + health-check scripts (GPU state, VRAM, thermals, disk, RAM headroom) on the Ubuntu box; GPU allocation strategy proposal (one ADR).
- [ ] Define the "non-essential segment" detection taxonomy draft (agents/02, ADR when mature).
- [ ] Bounded-context reading list per agent lane.

## Phase 2 — Media intelligence prototype

- [ ] Ingest one real sample (2h reaction raw file) with ground-truth editor trims.
- [ ] Baseline detectors: audio silence / low-energy / flat-affect; video scene-change / motion / face-energy features.
- [ ] Segment scoring + trim-decision v0 with explicit keep-margins (asymmetric false-cut cost).
- [ ] Benchmarks owned by `agents/04-ops-assurance/`: precision/recall on editor-verified cuts, runtime per hour of footage, VRAM peak.

## Phase 3 — Premiere handoff

- [ ] Cut-list → Premiere import path (markers / XML / EDL choice, one ADR).
- [ ] Editor-side friction notes collected (agents/03) with 2–3 pilot editors.
- [ ] Windows + Mac mini compatibility checks (including cracked-suite installs).

## Phase 4 — Rollout & ops

- [ ] Queueing for the 100-editor fleet; throughput/cost dashboard.
- [ ] Weekly stability ritual: refactor debt, flaky tests, architecture review checkpoint.
- [ ] Comparator protocol running continuously (`research/review-log.md`).
