# Creative Suites AI Pipeline

**Praper Media — AI System Engineering. Building the pipeline that removes the 8-hours-of-trimming problem from reaction-video editing.**

This repository is the shared workspace of 4 AI engineering agents (GLM-5.3 sessions) working in parallel under one operating model, plus the owner (Manas Ranjan) who commits intent as input files. It is a **deterministic agentic workspace**: every change is traceable, every session resumes without context loss, and nothing drifts from the mission below.

---

## 1. Mission (why this repo exists)

Praper Media's clients are YouTubers and content creators who produce **reaction videos** — a recorded session of a person watching a movie, trailer, gameplay, or trend. Roughly 100 editors on Windows machines and Mac minis (Adobe Premiere Pro) currently spend **~8 hours per 2-hour video** manually cutting out silent, boring, empty, or featureless segments before real editing begins.

The first and current goal of this pipeline:

> **Automate the detection of non-essential segments (silence, dead air, featureless content) in raw reaction footage so editors receive a pre-trimmed timeline or a precise cut list instead of raw hours.**

Target infrastructure: one Ubuntu Desktop system, 64 GB DDR4 RAM (expandable to 128 GB), dual Gigabyte RTX 5060 (16 GB VRAM each). See `agents/01-hardware-compute/`.

## 2. Repository map (the four-plane architecture)

```text
creative-suites-ai-pipeline/
├─ README.md               ← you are here: operating model + Topic Atlas
├─ SPEC.md                 ← objective, planes, rules, owner-input section
├─ NON_GOALS.md            ← explicit anti-scope
├─ ROADMAP.md              ← phased plan
├─ HANDOFF.md              ← session-to-session context (updated EVERY merged PR)
├─ DECISIONS/              ← architecture decision records (ADRs)
├─ inputs/                 ← OWNER-ONLY intent commits (read before any work)
├─ scratchpad/             ← rough work zone (scratchpad0.txt lives here)
├─ common/                 ← cross-agent space: findings, questions-for-manas
├─ research/               ← external comparator (Claude/web) vs our own output
│                            + formal research reports (PDF)
├─ builds/                 ← owner-commissioned engineering artifacts (ADR-0002):
│                            reactcut-pilot, behavior-capture, Editor_Tracker.xlsx
├─ STATUS.md               ← owner-review status: what's built, verified, decided next
├─ agents/
│  ├─ 01-hardware-compute/   ← Agent 1: compute, GPUs, RAM, network, health checks
│  ├─ 02-media-intelligence/ ← Agent 2: media analysis, silence/boredom detection
│  ├─ 03-editor-integration/ ← Agent 3: Premiere Pro handoff, editor workflow
│  └─ 04-ops-assurance/      ← Agent 4: evaluation, observability, policy gates
├─ workspace/              ← the run contract every session must follow
├─ scripts/ci/             ← policy gate enforcement (CI)
└─ .github/                ← PR/issue templates, workflows, dependabot
```

**Planes:** Product (what to build) · Execution (how agents run) · Integration (GitHub automation) · Assurance (quality and drift control). The four `agents/` sub-trees map the mission onto those planes.

## 3. Agent folder index and relations

| Folder | Agent | Unique goal | Reads / relates to |
|---|---|---|---|
| `agents/01-hardware-compute/` | Agent 1 (this session bootstrapped the repo) | Hardware, compute, GPU allocation, RAM strategy, network and storage architecture, health-check automation for the dual-RTX-5060 box | Feeds 02 (inference capacity), constrained by 04 (cost/reliability metrics) |
| `agents/02-media-intelligence/` | Agent 2 | The analysis core: audio/video ingestion, silence & featureless detection, segment scoring, trim decisions | Consumes 01 (compute budget), outputs to 03 (cut lists), measured by 04 |
| `agents/03-editor-integration/` | Agent 3 | Handoff into Adobe Premiere Pro for 100 editors on Windows/Mac: markers, XML/EDL, UX of accepting a machine-proposed trim | Consumes 02 outputs, reports editor friction to common/findings |
| `agents/04-ops-assurance/` | Agent 4 | Evaluation benchmarks, observability, hallucination-comparator protocol (with `research/`), CI policy gates, reliability/cost gates | Watches everything; writes to common/findings |

Folders 02–04 are **provisional missions** — they will be confirmed or renamed when the owner's full specification lands in `inputs/`. Folder missions were derived from `scratchpad/scratchpad0.txt`.

**Write policy:** an agent writes mainly inside its own sub-tree. If it finds a bug, idea, or important note belonging to another folder's domain, it records it in `common/findings.md` (never edits another agent's sub-tree directly without coordination).

## 4. How intent flows (owner → agents → code)

1. **Owner** commits thoughts/updates as dated text files in `inputs/` (see `inputs/README.md` for the naming protocol). `inputs/` is the single source of intention.
2. **Every agent session begins** by reading: `inputs/` (new files), `HANDOFF.md`, `common/findings.md`, then its own folder.
3. Work happens under the run contract (`workspace/RUN_CONTRACT.md`): bounded context, explicit budget, rollback plan.
4. Findings that cross folder boundaries go to `common/`. Questions for the owner go to `common/questions-for-manas.md`.
5. External AI/web research used to check our own conclusions is logged in `research/review-log.md` (the anti-hallucination comparator).

## 5. Commit identity rule (enforced)

Every commit in this repository — by any agent, any session, ever — must be:

```bash
git config user.name  "Manas Ranjan"
git config user.email "iammanas17@gmail.com"
```

- Author **and** Committer must show `Manas Ranjan <iammanas17@gmail.com>`.
- **Forbidden:** `Co-Authored-By:` trailers, `Generated-by:` trailers, or any bot identity in the commit history. The owner wants zero bot presence in his work history.
- `scripts/ci/policy_gate.py` fails any PR containing commits authored by anyone else.

## 6. Workspace rules (short form — full text in `SPEC.md`)

- One issue = one session = one PR.
- Every merged PR updates `HANDOFF.md`.
- Architecture-impacting changes require a `DECISIONS/` ADR update.
- Every new dependency requires explicit PR justification + audit.
- Bounded context packs only; no full-repo dumps into agent context.
- No autonomous merge-to-main; no giant mixed-scope PRs (size cap: 40 files / 1200 lines unless labeled `size-exempt`).
- Test/CI file changes require the `test-change-approved` label.

## 7. Topic Atlas (intermediate → advanced + relations)

Every topic we discuss or plan gets an entry here, then deepens over sessions. Each entry: **intermediate layer** (working understanding), **advanced layer** (added as we delve), **relations** (how it connects to other topics).

### T-01 · Reaction-video trimming (the mission domain)

- **Intermediate:** Raw footage = reactor audio/video over long durations. The editor's first pass removes silence, dead air, featureless stretches. This pass is mechanical, fatiguing, and ~4× video duration.
- **Advanced (pending delving):** taxonomy of "non-essential" (true silence vs. quiet reaction vs. boring-but-in-character; audio-only vs. video-only cues; multi-reactor alignment); boundary/keep-margin semantics; false-cut cost asymmetry (cutting a good moment is worse than keeping a dull one).
- **Relations:** consumes compute from T-02; its output format is defined by T-03; measured by T-04.

### T-02 · Hardware & compute plane

- **Intermediate:** One Ubuntu box, 64 GB DDR4 (→128 GB possible), dual RTX 5060 16 GB. GPU0-display/GPU1-inference was only a smoke test; real allocation strategy is open. Health-check scripts are wanted to catch degradation early.
- **Advanced (pending delving):** VRAM partitioning for batched A/V models; NVENC availability on 5060 for cheap decode; RAM vs. VRAM tiering for 2h+ files; queueing for 100-editor throughput; network distribution to editor machines.
- **Relations:** defines capacity envelope for T-01; its cost/reliability metrics are owned by T-04.

### T-03 · Workspace operating model (this repo's meta-architecture)

- **Intermediate:** Four-plane model; 4 agent sub-trees with unique goals; common cross-agent space; owner intent via `inputs/`; ADRs; handoffs; policy gates in CI.
- **Advanced (pending delving):** run-contract enforcement; agent context budgeting; comparator protocol maturity; recovery from drift.
- **Relations:** governs everything above; evolves via `DECISIONS/`.

## 8. Quickstart for every agent session

```text
1. Read MEMORY.md (local) / this README → 2. inputs/ (new owner files?) →
3. HANDOFF.md (last session state) → 4. common/findings.md + questions-for-manas.md →
5. own agent folder notes.md → 6. work under workspace/RUN_CONTRACT.md →
7. cross-folder notes → common/findings.md → 8. commit as Manas Ranjan, update HANDOFF.md
```
