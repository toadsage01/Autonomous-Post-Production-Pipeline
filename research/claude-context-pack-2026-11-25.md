# PRAPER MEDIA — AUTONOMOUS EDITOR PROGRAM
## Master Context Pack for Claude — v3, 2026-11-25

**How to use (for Manas):** paste this entire file as your first message in a fresh Claude session and add one line: "Read this fully, then execute Day 1 of the sprint plan in Section 7." Pin/save this message; every new session starts from it. Your Pro plan runs out around Nov 30 — Section 7 is built for that window.

**How to use (for Claude):** read this completely before doing anything. Everything in Sections 1-5 is verified fact with sources (as of 2026-11-25); do not re-verify what is already sourced, do not fabricate citations, and treat "NOT FOUND" results as real results. Your job is Sections 6-8: the research loop, the sprint, and the feature inventory.

---

## 1. The mission (changed 2026-11-25)

The plan escalated. Until last week the target was assistant tools that help editors trim dead air out of raw reaction footage. **The new goal: a fully autonomous AI video editor, trained categorically on our own data** — the raw footage, the finished edits, and the Adobe Premiere project files (.prproj) of the videos we deliver for our clients. We hold client permission for this use. Performance target: **at least 75% of a human editor at Praper Media** as the first measured milestone (dead-time recall ≥ 0.75, false-cut rate ≤ 0.01 — see Section 3), developing toward 100% and beyond. Cost ceiling: **INR 10,000 (about USD 115) per month per "AI copy" of one editor**, at ~100-editor scale.

One honesty rule, non-negotiable: nobody can guarantee "100% ROI" up front, and any agent that promises it is lying to you. What this program guarantees instead: every stage ends in a measurable gate scored against a real editor's actual cuts, and every failure mode falls back to a sellable product (the degradation ladder in `research/Pathway_Decision_Report.pdf`). The economics already clear the bar on paper — INR 1,824/copy/month modelled cost vs the INR 10,000 ceiling, break-even at 16 editors — so the risk is concentrated in one place: hitting the parity gates. That is what your research loop attacks.

## 2. The company and the assets

- **Praper Media** (India): ~100 video editors on Adobe Premiere Pro (Windows + Mac minis). Core work: reaction/commentary videos — a 2-hour raw session costs about 8 editor-hours of mechanical trimming before creative work starts.
- **The unique asset:** pairs of (raw reaction footage, finished edit as .prproj), with client permission, accumulating for years. A .prproj is gzip-compressed XML containing the full edit decision list — sequences, clips, in/out points, track structure, multicam layout switches, markers. **No public dataset anywhere pairs long raw footage with the professional NLE project files of its editors** (verified 2026-11-25: Timeline-Bench, WeVisCut, DramaAD, VEBench — none do this). Our corpus is the moat.
- **Hardware:** one on-prem Ubuntu box, dual RTX 5060 16GB, 64GB RAM. Detection runs locally today; QLoRA fine-tuning of 7-8B models fits a single 16GB card (~12GB peak at r=64, per current Unsloth guidance — verify pinned libs bnb 0.44 / transformers 4.45 / peft 0.13 / trl 0.11 on this build).
- **The repo:** github.com/toadsage01/Autonomous-Post-Production-Pipeline — the owner's **personal account**. You may read it; do not write to it, do not publicize it anywhere, do not reference it in any internal-org context. Work products go to the owner, who lands them via branches/PRs (that is how PR #1 landed).

## 3. Where the program actually stands (2026-11-25)

A working spike is already merged (PR #1, branch `editor-agent`). Do not restart from zero — continue this.

**Spike v1 pipeline** (`builds/editor-agent/`):

```
raw reaction file
  -> reactcut-pilot (deterministic, local): speech / movie-pane motion / facecam motion / black
       -> segments with confidence
            confidence >= review threshold  -> kept as detector decided
            confidence <  review threshold  -> Claude agent arbitration:
                   reads signals, views a 6-frame contact sheet, decides keep/trim
                   guard: a segment containing reactor speech can never be trimmed
  -> FCP7 XML rough cut + markers + cutlist.json -> Premiere
  -> score vs the editor's own cut (from .prproj or FCP7 XML) -> parity number
```

**Proven so far:**
- Synthetic run: recall 0.767, zero false cuts, agent arbitration of one segment in 4 turns for ~USD 0.04. Proves the loop and measurement, not the agent's value (synthetic data has no ambiguous segments).
- `editor_agent/prproj.py` parses a real 2MB .prproj into ground truth + an edit profile — works today.
- The parity harness (`score.py`) computes dead_time_recall, false_cut_rate, and `geometry_ceiling` (the recall ceiling if detection were perfect).
- A Claude Code plugin marketplace (`marketplace/plugins/reaction-trim/`: MCP server + `trim-review` skill, validated), a `.claude/` session-start hook that rebuilds the venv on cloud machines, and a Vercel-ready status page (`site/index.html`).

**The S3E7 study — the most important data point in the program** (`results/S3E7-comparison.md`): the first real editor project, parsed. A 48.2-min raw session, editor removed 15.3 min (31.8%) in **300 gaps (median 1.5 s)**, delivered 32.9 min, 3,198 clips on 5 video + 2 audio tracks, cut rate 14.8 per output minute. Also: 187 layout switches (MULTICAM), 515 episode in/out clips, ~1,500 crops, 988 blur clips, 197 shape clips. Findings:
1. **F-002 (blocking):** reactcut's 1-second bins + padding cap dead-time recall at **62.2%** even with perfect detection — the 75% gate is unreachable without a geometry change. 0.1 s bins + tighter padding: 88.3% ceiling. Word-level (WhisperX/Parakeet) edges: 95.0%.
2. **Trimming is one of four jobs.** Layout switching and episode visibility are as frequent as trims.
3. **The compact v2 target:** this editor's whole edit = *kept ranges + layout per range + episode visibility per range*. That data model is the v2 spec.

**Open blockers (owner-side):** the S3E7 raw .mov is not yet accessible to the pipeline (only the .prproj is); client-privacy sign-off for sending low-res frames to the Anthropic API (or run `--no-frames`); two pilot editors with consent; ADR-0003 (cloud boundary) acceptance.

**Also in the repo, still valid:** `builds/reactcut-pilot/` (the detector), `builds/behavior-capture/` (consent-gated editor telemetry + Style Cards), `builds/Editor_Tracker.xlsx` (measurement workbook), `research/Pathway_Decision_Report.pdf` (the staged pathway: benchmark gate Nov 28 2026, template engine Jan 9 2027, agentic refine Mar 6 2027, standalone app Apr 3 2027 — the dates need re-baselining against the new full-autonomy goal), ADR-0001/0002/0003(spike)/0004(pathway).

## 4. Market intelligence — verified 2026-11-25 (three-week delta)

**The moat question: has anyone started training on users' own project files or edit history? No.** Nobody fine-tunes a model on raw footage + finished Premiere projects. But the perimeter is being built fast, from four directions:

| Direction | Player | What they actually do | Source |
|---|---|---|---|
| Style cards, explicitly not training | **Ponder AI** | "Add past videos... picks up your pacing, cuts and captions" — but their own blog: "You don't train a model: the style is written up so you can read and edit it." Per-client styles, agentic, exports to Premiere/Resolve/FCP/CapCut | ponder.ai, blog posts Nov 4-20 2026 |
| Project-file mining (closest) | **AutoEdit "Project DNA"** | Analyzes past .prproj files for repeated assets and placement patterns — pattern extraction, not training; only documented in an affiliate video (Nov 16 2026), not in official docs | autoeditai.net, UNVERIFIED at doc level |
| Behavioral adaptation | **Arsaze Tab** | "Learn from my edits" (opt-out) — picks up pause lengths, filler-word habits, accept/reject; keypress-gated autocomplete, Chennai/India | arsaze.com, verified Nov 2026 |
| The photo precedent | **Imagen** | Genuinely trains "Personal AI Profiles" on your edit history — for photography. No video equivalent exists | imagen-ai.com |

New/adjacent entrants in the window: **Cardboard** (YC W26, Bengaluru — opened .prproj import Nov 2 2026, MCP plugins, "Recipes"; explicit no-training privacy stance), **Mosaic Motion GVA** (general video agent, per-job reference study only), **Lemonpeel** (Mumbai, USD 1M pre-seed Nov 17 2026, multi-agent video production, enterprise India+UAE), **Vidova** (agentic "edits for you"). Opus Clip 4.0 (Nov 1): whole-video auto-edit + "AI Producer" style-matching from references. Descript (Nov 6): Underlord "skills", native .prproj export beta.

**Adobe is the clock.** Premiere 27.0 shipped Nov 10 2026 (MAX): the AI Assistant is still beta (prep-orientation), Creative Agent orchestrates multi-step in-app workflows, and — the critical one — **Adobe previewed local MCP integrations that let third-party agents (Claude, ChatGPT) read and edit native Premiere/Photoshop/Illustrator project files locally, private beta early 2027**. Once that rail exists, any agent vendor can bolt "learn from your project files" onto a data partnership. **The window for a genuinely trained-on-your-projects video editor is measured in quarters, not years.** Move accordingly.

## 5. Technique intelligence — verified 2026-11-25

- **WeVisCut** (arXiv 2610.38352, Oct 28 2026): a 9B editing policy trained on **130K+ examples recovered from 3,750 finished videos via "editing inversion with verified replay"** — they had to reverse-engineer edit histories from finished videos. **Our (raw + .prproj) pairs skip the hardest step entirely.** This is the existence proof that training an editing policy on recovered edit decisions works at 9B scale.
- **.prproj parsing paths** (the corpus extraction tool): .prproj is gzip XML (undocumented, reverse-engineered). Working options: our own `editor_agent/prproj.py` (already extracts cuts/in-out/markers from real projects); PRPROJ-READER (Python, CC0, github.com/sergeiventurinov/PRPROJ-READER); otio-premiereproject (OpenTimelineIO adapter, github.com/splidje/otio-premiereproject); commercial pr2xml (75 EUR, "basic effects"). Cleanest batch path: Premiere's built-in FCP7 XML export → parse with OpenTimelineIO (ASWF). Full effect-parameter stacks are the known gap everywhere — cuts/in/out/markers are solid.
- **Benchmarks/eval templates:** Timeline-Bench (arXiv 2609.35143, 56 real editing assignments, HuggingFace tensortest/timelinebench), WeVisCut's benchmark (100 script-to-video tasks), DramaAD (arXiv 2507.02790, raw→clip), VEBench (arXiv 2605.03276, 3.9K professionally edited videos).
- **LLM planning over long video (Gemini API, official numbers Nov 2026):** ~100 tokens/sec at low media resolution, 1M-context models take up to 3h of video (low res). **A 2h reaction video ≈ 720K input tokens ≈ USD 0.25 (3.5 Flash-Lite) to USD 3.10 (3.1 Pro) per full pass** — hundreds of analysis passes fit the INR 10,000 monthly budget. High-res exceeds 1M context: use transcript-first + segment zoom, or agentic mode (Gemini 3.8/3.6 Flash etc.).
- **Local training:** QLoRA on 7-8B fits a 5060's 16GB (~12GB peak, r=64); 14B does not. One GPU trains while the other serves. Unsloth current best practice: structured Q/A-style training pairs beat raw dumps; LR 2e-4, 1-3 epochs, hold out 20% for eval.
- **Retrieval over past projects (RAG-for-editing): NOT FOUND anywhere** — no published work retrieves similar past edits to guide new ones. Open field; our clearest differentiation beyond training itself. Build from standard parts: embed parsed EDL metadata + transcript, retrieve k similar past edits as in-context demonstrations for the planner.
- **Agent-harness prior art to steal from:** EditDuet (arXiv 2509.10761, SIGGRAPH 2025 — editor + critic agents), Cassette-Editor (arXiv 2610.37690, Nov 3 2026 — 92/93 trials vs 48/93 baseline; shared action language, edit history, validation rulebook), CutClaw (arXiv 2603.29664, hour-long raw → cuts, code on GitHub), LAVE (arXiv 2402.10294), GLANCE (arXiv 2604.05076), Crayotter (arXiv 2606.07636).

## 6. The research agenda (run this loop, in priority order)

Protocol: one question per pass → search hard (web + arXiv + GitHub) → extract findings with URLs → log every usable capability as a Feature Inventory item (Section 8) → note the gap → re-query with what you learned. Never fabricate; "NOT FOUND" is a publishable result. Depth over breadth: a P0 question answered with three verified sources beats ten questions answered from memory.

**P0 — the corpus-to-training pipeline (the core of the new goal):**
1. Design the decision-pair extraction: .prproj → (timeline state, edit action, resulting state) sequences at what granularity? Compare against WeVisCut's "editing inversion with verified replay" (arXiv 2610.38352) — what did they choose and why?
2. What is the minimum corpus size for meaningful fine-tuning vs in-context retrieval? (WeVisCut: 130K examples / 3,750 videos — but our target is narrower: one company's categories. Find any work on small-corpus style adaptation.)
3. QLoRA on decision pairs: exact data format for a 7-8B model (Q/A pairs of "transcript+signals → cut decision"? structured timelines?). Find the closest published analogue.
4. The four-job data model (kept ranges + layout + episode visibility): validate against 2-3 more real .prproj files — does the model hold across clients?

**P1 — evaluation and the gate:**
5. Build the parity evaluation on S3E7-style ground truth: our score.py metrics vs Timeline-Bench's methodology — what are we missing (e.g., ordering, layout fidelity, pacing)?
6. Blind-review protocol design: how does EditDuet's LLM-as-judge hold up vs human judges for editing quality?

**P2 — the planner:**
7. Gemini-pass cost/quality ladder for edit planning on 2h raws (Flash-Lite triage → Pro final plan): find anyone's published experience with agentic-mode video analysis at scale.
8. Retrieval-over-past-projects design: embedding schema for EDL+transcript metadata; any case-based-reasoning work applicable (arXiv 2504.06943 CBR survey is the nearest).

**P3 — market watch (quick pass, then move on):**
9. Any movement on Adobe's local MCP private beta (the early-2027 clock) or a new "trains on your projects" claim. One search pass, log, done.

## 7. The 5-day sprint (Nov 25-30, before the Pro plan expires)

Work on branches, deliver everything as files the owner can land via PR. Each day ends with a written artifact — no artifact, no day done.

- **Day 1 — State + data model.** Read this pack fully; clone/read the repo (read-only). Run the P0-4 validation: apply the four-job data model to 2-3 more .prproj files (owner provides, or design the extraction so it can run when they arrive). Deliverable: `v2-data-model.md` (the schema for kept-ranges + layout + visibility, with S3E7 as the worked example) + updated feature inventory.
- **Day 2 — Geometry fix + harness.** Spec and implement the F-002 fix (0.1 s bins, 0.10/0.15 s padding, 0.3 s minimum → 88.3% ceiling; word-level edges → 95%) in reactcut's fusion, keeping bins configurable. Re-run the synthetic spike. Deliverable: patched detector + a re-run report showing the moved ceiling.
- **Day 3 — Corpus pipeline.** Build the batch prproj→decision-pairs extractor (our prproj.py + OTIO path). Deliverable: `corpus-extractor.md` + code that walks a folder of .prproj files and emits the training-shaped dataset (even if only S3E7 exists, the pipeline must be ready for hundreds).
- **Day 4 — Planner spike + research consolidation.** Run the P0/P2 research passes; design the v2 planner (deterministic core + retrieval over past projects + LLM planning pass with the speech guard). Deliverable: `planner-v2-spec.md` with cost model (Gemini per-pass numbers from Section 5) and the exact retrieval schema.
- **Day 5 — MVP spec + continuity.** Write the autonomous-editor MVP spec: what it does end-to-end on one client category, the gate it must pass, the INR 10,000/month budget math, and the fallback ladder. Draft ADRs for the two decisions made this week. Deliverable: `mvp-spec.md` + **a refreshed version of this context pack** so the next session (or the next subscription window) starts hot.

If the raw S3E7 .mov becomes available mid-sprint, drop everything and run the spike on it — that single run converts every synthetic number into a real one, and it is the program's most valuable measurement.

## 8. Feature inventory protocol (the "each feature as a single item" library)

Every capability discovered or built gets one row, so any feature can be lifted and used standalone at any point. Schema — keep it in `feature-inventory.md`:

```markdown
| ID | Feature | What it does | Status | Standalone value | Source/build | Notes |
```

Starter inventory (seeded from verified state — carry it forward, extend it):

| ID | Feature | What it does | Status | Standalone value | Source |
|---|---|---|---|---|---|
| FEAT-001 | .prproj → ground truth + edit profile | Extracts an editor's real cut decisions from Premiere projects | working (S3E7) | any ML-on-edits project needs this | builds/editor-agent/editor_agent/prproj.py |
| FEAT-002 | Parity scoring harness | dead_time_recall, false_cut_rate, geometry_ceiling vs editor ground truth | working | measure ANY trim tool honestly | editor_agent/score.py |
| FEAT-003 | Claude arbitration tier | LLM decides low-confidence segments with 6-frame contact sheets + speech guard | working (synthetic) | quality tier for any detector | editor_agent/agent.py |
| FEAT-004 | A/V fusion dead-stretch detection | speech + motion + black, local, configurable bins | working; geometry cap F-002 | the trimming engine | builds/reactcut-pilot |
| FEAT-005 | FCP7 XML + markers + cutlist export | rough cut lands in Premiere as an editable timeline | working | handoff for any pipeline | reactcut exporters |
| FEAT-006 | Fine-grained cut geometry (0.1 s bins) | lifts recall ceiling 62.2% → 88.3% | specced (F-002) | required for the 75% gate | S3E7-comparison.md |
| FEAT-007 | Word-level cut edges (WhisperX/Parakeet) | ceiling → 95% | planned | also improves captioning | F-002 word-level row |
| FEAT-008 | Four-job edit data model | kept ranges + layout + episode visibility per range | designed | the v2 agent target spec | S3E7 finding 3 |
| FEAT-009 | Claude plugin marketplace | reaction-trim MCP server + trim-review skill | validated | distribution to any Claude user | builds/editor-agent/marketplace |
| FEAT-010 | Session-start env hook | cloud sessions rebuild venv from requirements.txt | working | reproducible cloud work | .claude/hooks |
| FEAT-011 | Vercel status page | web dashboard for the reporting manager | built, deploy pending | the boss-update channel | site/index.html |
| FEAT-012 | Behavior capture + Style Cards | consent-gated editor telemetry → style profiles | working | style data for any downstream model | builds/behavior-capture |
| FEAT-013 | Retrieval over past projects | k similar past edits as in-context demos for the planner | research (open field) | nobody has published this | Section 5 |
| FEAT-014 | Decision-pair training corpus | (raw + prproj) → trainable edit-decision pairs | research | the moat made algorithmic | WeVisCut + FEAT-001 |
| FEAT-015 | QLoRA 7-8B edit policy | per-client adapters on the 5060s | research | local, private, cheap | Section 5 |
| FEAT-016 | Gemini long-video planner | 2h video → edit plan, USD 0.25-3.10/pass | research | planning brain for the agent | Section 5 |

## 9. Working rules

1. **The repo is the owner's personal account.** Read-only for you. Never write, never push, never publicize, never mention it in any other context. Deliver files/code as output the owner lands himself.
2. **No fabricated facts.** Every external claim carries a URL; if you cannot verify, say UNVERIFIED; if a search finds nothing, publish "NOT FOUND" as the result. (This program's whole governance is built on an anti-hallucination comparator protocol — `research/review-log.md`.)
3. **Gates over vibes.** Any "it works" claim is scored against an editor's real cut: dead_time_recall ≥ 0.75, false_cut_rate ≤ 0.01, geometry_ceiling reported with every run.
4. **Cloud boundary:** on-prem by default; frames-to-API only with the owner's client-privacy sign-off (ADR-0003 in the repo, status proposed). Never put client footage in training data of external services.
5. **Money is an output of every design.** INR 10,000/month per AI copy ceiling; the Gemini/QLoRA numbers in Section 5 are the building blocks — recompute, don't guess.
6. **Continuity:** every session ends by updating the feature inventory and (Day 5) this context pack. Nothing lives only in chat history.

## 10. Kickoff prompt (paste after this file)

> You are the research-and-development agent for Praper Media's autonomous editor program. You have just read the Master Context Pack above (v3, 2026-11-25). Confirm in three sentences: the current goal, what spike v1 already does, and the blocking finding F-002. Then execute Day 1 of the sprint plan (Section 7): validate the four-job data model against the .prproj structure described in S3E7, extend the feature inventory (Section 8), and produce `v2-data-model.md`. If you have web search available, run research question P0-1 and P0-2 from Section 6 in the same session; otherwise state that and work from the pack's sourced facts. End your session with: artifacts produced, open questions for the owner, and the exact next command for the following session.

---

*Pack compiled 2026-11-25 from: the repo state at merge a625c97 (PR #1), a verified market sweep of 2026-11-05→25 (Ponder, AutoEdit, Cardboard, Arsaze, Mosaic, Lemonpeel, Adobe MAX), and a verified technique scan (WeVisCut, Timeline-Bench, Gemini API docs, Unsloth QLoRA guidance). All URLs inline. Facts dated; re-verify anything older than 30 days before relying on it.*
