# questions-for-manas.md — consolidated question sets for the owner

Answers go into `inputs/` as new dated files (any format — fragments are fine). Questions are grouped by lane; the owner may answer any subset in any order, but **Q-M-1 through Q-M-6 are blocking** for all lanes.

---

## A. Mission & output (blocking — all lanes)

**Q-M-1.** What does "done" look like for Phase 1 in practice: an editor opens a project and finds (a) a pre-trimmed sequence, (b) a marker list on the raw timeline to ripple-delete through, or (c) both depending on preference?

**Q-M-2.** For one 2-hour raw video, what target time for the mechanical pass end-to-end (ingest → trim proposal ready in Premiere) would count as success: minutes, or under-an-hour, or overnight-batch is acceptable?

**Q-M-3.** Volume and cadence: how many videos (and typical durations) per day across all 100 editors? This sets the throughput the single box must sustain.

**Q-M-4.** Can you provide 1–3 representative raw files **with the editor's actual final cut** (or timecodes of what they removed)? Ground truth is the single highest-leverage asset for building detectors.

**Q-M-5.** Definition of "non-essential" in your editors' heads — is it pure silence, or also low-energy stretches (reactor watching silently with occasional breathing/shifting)? How much reaction-moment lead-in/tail do editors keep around a good moment (the "keep-margin")?

**Q-M-6.** Multi-reactor inputs: how often do you receive separately-recorded audio and video per reactor, and are they always already time-aligned, or is synchronization part of the pain?

## B. Hardware, compute & network (Agent 1 lane)

**Q-H-1.** Besides this Ubuntu box, is there any NAS / shared storage / network backbone editors pull raw footage from today? What's the ingest path from client delivery to editor workstation (Drive/WeTransfer/shared disk)?

**Q-H-2.** The 64→128 GB RAM question: are you willing to expand once the memory tiering design (large media buffers, RAM-disk scratch, model residency) justifies it — or is RAM a hard constraint to design around?

**Q-H-3.** GPU utilization preference: dedicated inference GPU + display GPU that can join batch jobs when idle (MIG is not available on 5060; time-slicing/batch scheduling would be software-level) — or strictly one GPU per role?

**Q-H-4.** Is overnight idle time on this box acceptable for heavy batch passes, with interactive/priority jobs taking precedence during work hours?

**Q-H-5.** Power/restart policy: may the pipeline reboot the machine or reset GPUs automatically when health checks detect a bad state (e.g., nvidia-smi persistence lost, ECC-style errors, thermal throttle), or must a human approve?

**Q-H-6.** Any virtualization/container preference on the box (bare metal, Docker, Podman) for running the pipeline services?

## C. Media intelligence (Agent 2 lane)

**Q-P-1.** Priority order of detection targets: (1) pure silence/empty audio, (2) featureless video (static reactor, no motion), (3) "boring" low-affect stretches — same priority as editors apply, or different?

**Q-P-2.** Audio-first or video-first instinct: do editors scrub with audio waveforms primarily? (This decides where the pipeline invests first.)

**Q-P-3.** False-cut asymmetry — confirm: keeping 10 minutes of dull footage (editor deletes manually) is far preferable to cutting 10 seconds of a good reaction moment (damages trust in the tool)?

**Q-P-4.** Are there watermarks/overlays (client branding, timestamps, platform UI) burned into footage that detectors must ignore?

**Q-P-5.** Frame-rate/resolution variety of inputs: 1080p mostly? 60fps gameplay reactions vs 24–30fps movie reactions?

## D. Editor integration (Agent 3 lane)

**Q-E-1.** Premiere version range across the fleet — which is the oldest that must be supported? (Marker/XML/EDL support differs by version.)

**Q-E-2.** Editor workflow after the machine proposal: should they be able to (a) accept/reject per proposed segment inside Premiere, or (b) just get a pre-trimmed sequence they can undo? Which fits your editors' temperament?

**Q-E-3.** Project conventions: do editors work in fixed project templates (bin structure, sequence presets) the handoff must respect?

**Q-E-4.** OS split reality: rough % Windows vs Mac mini, and any version constraints (e.g., T2/Apple-silicon minis)?

**Q-E-5.** Are editors remote/from home machines, or on a LAN where a local handoff server could push projects to them?

## E. Ops & assurance (Agent 4 lane)

**Q-O-1.** Success metric to display to management: editor-hours saved per video, videos processed per day, or trim accuracy vs editor ground truth — which number matters most to report?

**Q-O-2.** Comparator sources you trust for the anti-hallucination check (Claude, web research, specific communities) — any you want treated as default?

**Q-O-3.** Tolerance for cloud fallback (free tiers, API-based transcription/vision) for edge cases vs strictly local processing — any client-privacy constraints on uploading footage?

**Q-O-4.** Who besides you will read these repo docs (editors' leads, management)? Tone/depth calibration for README and SPEC.

**Q-O-5.** Any existing ticketing/tracking the editors use (ClickUp, Notion, spreadsheets) that the pipeline's job queue should mirror or integrate with?

## F. Pathway Gate-0 (blocking for the staged pathway, ADR-0004 — 2026-11-05; goal escalated 2026-11-25 to full autonomy, see research/claude-context-pack-2026-11-25.md)

**Q-G-1.** Your note (scratchpad2.txt, 2026-11-05) sets the first early goal at **75% of a human editor**, developing toward 100%+. The pathway report operationalizes this as 80% of the mechanical/structural pass (the ~8h trim + assembly work), with creative finish staying human — the measurable proxy for "75% of an editor" that gates can score. Confirm this operationalization, or reweight the four benchmark axes: cut-point agreement (±0.5s), kept/killed recall, structural elements, blind second-editor review.

**Q-G-2.** Pick the 2–3 reference editors for the Gate A benchmark and record their written consent in the workbook registry. This is the single blocking input for the whole pathway.

**Q-G-3.** Those editors contribute 10 finished videos **with raw footage** (the editor's actual final cut = ground truth). Can you get this dataset assembled by Nov 21 so the benchmark lands Nov 28?

**Q-G-4.** Two economics assumptions to confirm or correct: dev team INR 1.5L/month (2 engineers fully loaded) and editor fully-loaded cost INR 35,000/month. Every other number in the model derives from these two plus listed assumptions.

**Q-G-5.** The pathway's end date for the standalone app is Apr 3, 2027, with intermediate gates producing sellable artifacts (detection engine, template engine, agentic refine loop). Is that date acceptable as the committed success date for the boss?

**Q-G-6.** Your scratchpad2.txt note calls this repo your personal GitHub account ("you shouldn't write to it or publicize in the internal organization") — that reads as instructions for the external Claude session you're onboarding with read-only access. This pipeline session was set up with a GitHub App (write access) and your explicit "update everything over there", which is how the builds and reports landed here. Confirm this session's write access remains authorized, and that nothing from this repo gets re-posted to any internal org space. Related directive in the same note — a Vercel web page for status updates to your reporting manager — is noted for follow-up once the write policy is confirmed.
