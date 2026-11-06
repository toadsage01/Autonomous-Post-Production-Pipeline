# editor-agent — spike v1

First measurable step toward an editor agent that performs at **75% of a human editor**,
starting with the pass that costs the most hours: trimming dead stretches out of raw
reaction footage (about 8 editor-hours per 2-hour raw, see `SPEC.md`).

```
raw reaction file
  └─ reactcut-pilot (deterministic, local)     speech · movie-pane motion · facecam motion · black
       └─ segments with confidence
            ├─ confidence ≥ review threshold → kept as the detector decided
            └─ confidence <  review threshold → Claude agent (this build)
                   reads signals, views a 6-frame contact sheet, decides keep / trim
                   guard: a segment with reactor speech can never be trimmed
  └─ FCP7 XML rough cut + markers + cutlist.json (reactcut exporters) → Premiere
  └─ score vs the editor's own cut (Premiere FCP7 XML export)          → parity number
```

The model never sees the full video: only per-segment signals and, when allowed,
low-res frames of the uncertain segments. Everything else runs locally (ADR-0003).

## What "75%" means here

For the trimming pass, measured against what a real editor removed from the same raw:

| metric | meaning | parity gate |
|---|---|---|
| `dead_time_recall` | share of the editor's removed time we also removed | ≥ 0.75 |
| `false_cut_rate` | removed time the editor kept ÷ time the editor kept | ≤ 0.01 |
| `trim_precision`, `false_cut_s` | supporting detail | — |

The runner reports two arms side by side: **detector** (reactcut alone) and
**detector+agent**. The agent tier earns its place only if it moves these numbers on
real footage.

---

## Preps: what has to be in place

Tick these in order. The first block is the only thing blocking a real number.

### 1. Real data (blocks the first real measurement)

- [ ] **One raw reaction file** that an editor has already trimmed. Keep it on the
      Ubuntu box or shared storage, never in git (`*.mp4` is ignored repo-wide).
- [ ] **The editor's trimmed sequence as FCP7 XML.** In Premiere: select the sequence →
      File → Export → Final Cut Pro XML. The sequence must reference the same raw file.
      Or just the editor's `.prproj`: `python -m editor_agent.prproj PROJECT.prproj --out data/NAME`
      writes the ground truth directly. Done for S3E7 (`data/S3E7/`); its raw is still needed.
- [ ] **Layout of that client's frame** (where the movie pane and facecam sit), as
      fractions `x,y,w,h`. reactcut's defaults assume movie left 70%, facecam right.
- [ ] Then: 3–5 more raw + XML pairs from different clients to stop tuning to one file.

### 2. Sign-offs (owner)

- [ ] **Client privacy for frames.** With frames on, low-res stills of uncertain
      segments go to the Anthropic API. Either confirm that is acceptable for the pilot
      clients or run with `--no-frames` (text signals only). Open question Q-O-3.
- [ ] **ADR-0003 accepted.** It records the cloud boundary against NON_GOALS §5.
- [ ] **Two pilot editors with consent** (STATUS §4), for finish-time measurement and
      Style Cards from `builds/behavior-capture`.

### 3. Environment

- [x] GitHub connected; work lives on branch `editor-agent`.
- [x] Cloud sessions rebuild the environment from the repo:
      `.claude/hooks/session-start.sh` creates the root `.venv` and reinstalls only when
      `requirements.txt` changes.
- [ ] **Allow `huggingface.co`** in the cloud environment's network settings, or run on the
      Ubuntu box, for word-level transcripts (reactcut's WhisperX/Parakeet hooks).
- [ ] **Ubuntu box:** Python ≥ 3.11, ffmpeg, then the commands under Run. For the Claude
      tier set `ANTHROPIC_API_KEY` in the box's environment (never in git).
- [ ] **Vercel:** import the repo, branch `editor-agent`, Root Directory
      `builds/editor-agent/site`, no build step. Every push redeploys the status page.
      Vercel pages are public unless Deployment Protection is on.

### 4. Tooling for the team (optional now)

- [x] Claude Code plugin marketplace in `marketplace/` with the `reaction-trim` plugin
      (MCP server + `trim-review` skill). Validated with `claude plugin validate`.
- [ ] Set `EDITOR_AGENT_HOME` to this folder on each machine that installs the plugin.

---

## Run

```bash
# from the repo root (cloud sessions do this automatically)
python3 -m venv .venv && .venv/bin/pip install -r builds/editor-agent/requirements.txt -e builds/editor-agent
cd builds/editor-agent

# synthetic check (60 s raw with known ground truth)
python ../reactcut-pilot/demo/make_test_media.py
python -m editor_agent.run ../reactcut-pilot/test_output/reaction_test_raw.mp4 \
    --groundtruth fixtures/synthetic_groundtruth.json --out runs/synthetic

# real footage
python -m editor_agent.run /data/raw/CLIENT_EP12.mp4 \
    --groundtruth /data/editor/CLIENT_EP12_trimmed.xml --out runs/client-ep12 \
    [--style-card card.md] [--review-threshold 0.95] [--no-frames] [--no-agent]
```

`runs/NAME/` gets `spike_report.json` (both arms, every agent decision with its reason,
cost) plus the rough-cut XML, markers XML and cutlist to import into Premiere. Copy the
summary into `results/` when a run is worth keeping; `runs/` itself is git-ignored.

Tests (no model calls): `pytest -q` · lint: `ruff check .`

## Result so far

`results/synthetic-v1.json`. On the synthetic raw both arms remove 13.8 s of the
editor's 18 s (recall 0.767) with zero false cuts. The agent reviewed the one segment
under 0.95 confidence, viewed its frames, and confirmed the trim in 4 turns for about
$0.04. Synthetic data has no truly ambiguous segments, so this proves the loop and the
measurement, not the agent's value. That needs the real data in Preps §1.

## First real project: S3E7

`results/S3E7-comparison.md` compares the editor's delivered S3E7 edit with the blind tests.
The editor removed 15.3 min of a 48.2 min session in 300 gaps (median 1.5 s), and also
switched layouts 187 times and cut the episode in and out 515 times. With reactcut's current
1 s bins and padding, even perfect detection could recover only 62% of the editor's removed
time; 0.1 s bins with tighter padding raise that ceiling to 88% (finding F-002).

## Files

| path | role |
|---|---|
| `editor_agent/perception.py` | adapter over reactcut-pilot (read-only): analyze, apply decisions, export |
| `editor_agent/agent.py` | Claude Agent SDK arbitration: tools `list_segments`, `view_segment`, `submit_decisions`; speech guard |
| `editor_agent/groundtruth.py` | editor's Premiere FCP7 XML or JSON → removed ranges |
| `editor_agent/score.py` | parity metrics and the 75% gate |
| `editor_agent/run.py` | the spike runner (both arms) |
| `editor_agent/mcp_server.py` | same tools as a stdio MCP server |
| `editor_agent/prproj.py` | editor's .prproj → ground truth + edit profile (+ `--xml` dump) |
| `data/S3E7/` | first real editor project: .prproj, ground truth, profile |
| `marketplace/` | Claude Code plugin marketplace (`reaction-trim`) |
| `site/index.html` | status page for Vercel |

## Dependency justification

- `claude-agent-sdk` (Anthropic, MIT): the agent loop and in-process MCP tools; brings
  `mcp` (MCP Python SDK, MIT) used by the stdio server. Replaces hand-written API loops.
- `opencv-python-headless`, `numpy`: reactcut-pilot's own two dependencies, pinned here
  so the environment hook installs one consistent set. Headless build: no GUI libs on servers.
- `pytest`, `ruff`: tests and lint, dev only.

## Known limits

- One source file per run; multi-reactor raws with separate audio need syncing first (Q-M-6).
- Ground-truth XML parsing reads video clipitems of the first sequence only.
- Boundaries come from reactcut's 1 s bins plus padding; word-level snapping waits on ASR.
