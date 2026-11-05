# behavior-capture — Praper Media

Phase-1 behavior capture for video editors: what apps they use, which sites they
search for assets, how they cut. Zero pixels, zero keystrokes — titles, focus,
and timeline counts only. Local-first; nothing leaves the editor's machine
except the numbers you choose to write into `Editor_Tracker.xlsx`.

The why: this data becomes (a) per-editor Style Cards that make Claude imitate
each editor, and (b) the measurement baseline for the autonomous-editor program
("as good as one of the 100"). Full reasoning, research and roadmap: see
`../Editor_Behavior_Capture_Research_Report.pdf`.

## Layout

```
behavior-capture/
├── config.json            company settings, editor registry (fallback), site classes
├── watchtower.py          foreground logger (Win/macOS/Linux, stdlib only)
├── aw_fetch.py            ActivityWatch adapter (real tab URLs; recommended upgrade)
├── premiere_probe.jsx     in-Premiere probe: markers/cuts/trims per snapshot
├── merge_sessions.py      fuse streams → sessions + metrics → write-back to XLSX
├── style_card.py          per-editor Style Card (markdown) for Claude's context
├── demo/make_synthetic.py 2 demo editors × 2 days (runs the whole pipeline, no OS/Premiere needed)
├── test/test_probe_jsx.js 14-check harness for the JSX probe (node)
└── data/<EDITOR>/{watchtower,activitywatch,premiere,sessions}/...
```

## Daily pipeline

```
capture (always on)                     end of day
┌──────────────────────────┐   ┌──────────────────────────────────────────────┐
│ watchtower.py            │   │ python merge_sessions.py --editor E001       │
│  or ActivityWatch+fetch  ├──►│   --sheet ../Editor_Tracker.xlsx --write-back │
│ premiere_probe.jsx (MCP) │   │ python style_card.py --editor E001          │
└──────────────────────────┘   └──────────────────────────────────────────────┘
```

## Deploy on a workstation (per editor)

1. **Consent first.** Row in `Editor_Tracker.xlsx` → Editor Registry, set
   Consented (Y/N) = Y with the date. The pipeline refuses anyone without it.
2. **Foreground logging** — either:
   - `python watchtower.py --editor E001 --data-root data` (keep it running;
     autostart via Task Scheduler / LaunchAgent / systemd user unit), or
   - better: install [ActivityWatch](https://activitywatch.net) + its browser
     extensions, then `python aw_fetch.py --editor E001 --date today`
     (gives real per-tab URLs, not just titles).
3. **Premiere probe** — set `EDITOR_ID` at the top of `premiere_probe.jsx`,
   then schedule it every ~15 min through one of:
   - [premiere-pro-mcp](https://github.com/leancoderkavy/premiere-pro-mcp)
     (`execute_extendscript` tool), or
   - any CEP panel calling `$.evalFile(...)`, or ESTK manually.
   Without the probe you still get flow/asset metrics — just no cut/marker counts.
4. **Merge + cards** (host or workstation):
   ```
   python merge_sessions.py --editor E001 --sheet ../Editor_Tracker.xlsx --write-back
   python style_card.py   --editor E001 --sheet ../Editor_Tracker.xlsx
   ```
   `data/E001/sessions/Style_Card_E001.md` → paste into Claude's context
   (Claude Project / system prompt).

## Try it right now (no Windows, no Premiere)

```
python demo/make_synthetic.py
python merge_sessions.py --editor E001 --sheet ../Editor_Tracker.xlsx --write-back
python style_card.py --editor E001 --sheet ../Editor_Tracker.xlsx
node test/test_probe_jsx.js      # 14 checks on the Premiere probe
```

The shipped `data/` + the 7 demo rows in `Editor_Tracker.xlsx` were produced
exactly this way; delete both before going live.

## Classification

`config.json → site_classes` decides what counts as asset search / tools /
comms; `browser_apps`, `nle_apps` and the app sets in `merge_sessions.py`
(COMMS_APPS, TOOLS_APPS) cover the desktop side. Add your actual stock sites,
and extend `site_classes` — misclassification only shifts minutes between
buckets, it never blocks a session.

## Privacy guarantees

- No keystrokes, no screen pixels, no file contents, no clipboard.
- Titles can carry page content (that's the point) — if a client forbids it,
  drop watchtower for ActivityWatch and disable the web watcher, keeping only
  app-level focus.
- Data stays local; the only export is aggregate minutes into the workbook.
- Opt-out anytime: set Consented (Y/N) = N — merge refuses the editor; delete
  their `data/<ID>` folder on request.

## Phase 2 hooks (already in the schema)

- `events_merged.jsonl` — unified stream; replay ground truth for
  screenshot/video training later.
- `Style Card` YAML block — machine-readable; feed it to any agent, not just Claude.
- If you later add screen capture (Screenpipe etc.), store under
  `data/<EDITOR>/screenpipe/` — `merge_sessions.load_events` already picks up
  any `*.jsonl` with `ts` + `app`; dwell capping keeps metrics stable.
