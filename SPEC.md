# SPEC — Creative Suites AI Pipeline

**Status:** Living document. Owner intent arrives in `inputs/`; this file translates it into engineering scope. Change it only via PR with a `DECISIONS/` note when the change is architecture-impacting.

## 1. Objective

Build a deterministic agentic workspace and AI pipeline that removes the manual non-essential trimming pass from Praper Media's reaction-video post-production, reducing ~8 editor-hours per 2-hour video to a review-and-accept step, on a single dual-RTX-5060 Ubuntu machine, without replacing the editors' creative judgment.

## 2. Context

- **Company:** Praper Media — post-production / editing company. ~100 editors on Windows and Mac mini workstations with Adobe Creative Suite / Premiere Pro (some installs are cracked; pipeline output must not depend on the suite being genuine).
- **Clients:** YouTubers and content creators producing reaction videos (movies, trailers, gameplay, teasers, trends).
- **Typical input:** raw recording of a reactor watching long-form content; sometimes separate audio and video files per reactor, sometimes one combined recording.
- **Current pain:** first-pass trimming of silent / boring / empty / featureless portions costs ~8 hours per 2-hour video per editor.
- **AI system hardware:** Ubuntu Desktop, 64 GB DDR4 (expandable to 128 GB), dual Gigabyte RTX 5060 (16 GB VRAM each) on a supporting motherboard. GPU0/GPU1 split (display vs. pipeline) was validated only as a smoke test — the utilization strategy is an open engineering question (owned by `agents/01-hardware-compute/`).

## 3. The four planes

| Plane | Question it answers | Where it lives |
|---|---|---|
| Product | What are we building, and what are we deliberately not building? | `SPEC.md`, `NON_GOALS.md`, `ROADMAP.md`, `inputs/` |
| Execution | How do agents run work deterministically? | `agents/`, `workspace/`, `HANDOFF.md` |
| Integration | How does automation touch GitHub safely? | `.github/`, App token usage, branch protection |
| Assurance | How do we prevent drift, hallucination, and regression? | `scripts/ci/`, `research/`, `common/`, ADRs |

The four `agents/` sub-trees map mission work onto these planes (see README §3). Agent 1 owns `agents/01-hardware-compute/` and performed the repo bootstrap. Agents 2–4 folders hold provisional missions until the owner's full specification lands.

## 4. Workspace rules

1. **One issue = one session = one PR.** No mixed-scope changes.
2. **`HANDOFF.md` must be updated in every merged PR.** This is the context-loss prevention mechanism.
3. **Architecture-impacting changes** (paths under `agents/`, `workspace/`, `docs/`, `scripts/ci/`, `.github/`) **require a `DECISIONS/` ADR update** unless the PR is labeled `decision-exempt`.
4. **Every new dependency requires explicit PR justification** (why this package, why trusted) plus the dependency-audit check.
5. **Bounded context only.** Agents work from repo map + task-local files + top-K retrieval; never full-repo dumps.
6. **Commit identity:** all commits authored and committed as `Manas Ranjan <iammanas17@gmail.com>`. No Co-Authored-By, no bot trailers, no bot authors. CI enforces this.
7. **Cross-folder findings** go to `common/findings.md`; the owning agent absorbs them. Direct edits to another agent's sub-tree are not allowed without coordination.
8. **PR size cap:** 40 files or 1200 changed lines, unless labeled `size-exempt`.
9. **Test/CI file changes** require the `test-change-approved` label (prevents agents editing tests to make their code pass).

## 5. Owner inputs — intent log (IMPORTANT)

The owner (Manas Ranjan) communicates intention by committing text files into **`inputs/`** (or by editing the section below). Every agent session MUST check `inputs/` for new files before doing any work — the newest input is the authoritative statement of intent and overrides older conclusions where they conflict.

### Current intent (auto-maintained index)

| Date | File | One-line intent |
|---|---|---|
| 2026-10-13 | `inputs/2026-10-13-initial-brief.md` | Mission, constraints, repo operating model, 4-agent structure (distilled from `scratchpad/scratchpad0.txt`) |

## 6. Definitions

- **Non-essential segment:** a contiguous stretch of footage an editor would certainly remove from a reaction video (silence, dead air, featureless content). The precise detection taxonomy is owned by `agents/02-media-intelligence/` and will be formalized as an ADR once the owner's full spec lands.
- **Run contract:** the JSON contract every working session fills and respects (`workspace/run_contract.schema.json`).
- **Comparator:** external AI/web research used to cross-check our own conclusions (`research/review-log.md`) — the anti-hallucination, anti-drift mechanism.
- **Agent:** one GLM-5.3 agent-mode session working this repo. There are 4 parallel agent lanes; each writes mainly to its own sub-tree.
