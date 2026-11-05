# reactcut — Reaction Video Dead-Stretch Cutter (Pilot v0.1)

Headless, audio-first analysis pipeline that finds **dead stretches** in
reaction-video raws (no speech + no reaction + static screen) and emits
**non-destructive** Premiere Pro deliverables: a pre-cut rough-cut
sequence, marker-flagged full timeline, machine-readable cut list, and a
human review report.

Built to run as Layer 1 (deterministic tier) of the Praper Media
automation node — the same architecture described in the research
report: Brain (GPU tiers) → Assembler (this) → MCP bridge (editors'
Premiere).

---

## What it does

```
raw reaction file (4-hour capable, read-only)
        │
        ├─ Tier 1a  audio    ffmpeg→PCM → RMS windows → adaptive noise floor
        │                    → speech mask with hysteresis (NO hard dB gate)
        ├─ Tier 1b  vision   OpenCV @4fps/320px, layout-aware:
        │                    movie pane motion · facecam motion · black ratio
        ├─ Tier 2   fusion   editorial decision matrix:
        │                      speech            → KEEP
        │                      cinema action     → KEEP (audience watching)
        │                      facecam motion    → KEEP (silent visual react)
        │                      static + silent   → TRIM (dead stretch)
        │                      black + silent    → TRIM (dead filler)
        │                    confidence + reasons per segment
        └─ Tier 3   export   FCP7 XML rough cut (handles intact)
                             FCP7 XML markers   (full timeline + flags)
                             cutlist.json       (for MCP agents)
                             review.html        (editor-facing timeline)
```

**Non-destructive by construction**: the source file is never re-encoded
or modified. The rough-cut XML contains `<clipitem>`s pointing *into* the
original media with `in/out` frames — editors can always drag clip edges
back out to recover trimmed material.

---

## Quick start (works on any machine with ffmpeg + OpenCV)

```bash
pip install opencv-python numpy          # only hard deps
python demo/make_test_media.py           # 60s synthetic reaction raw
python -m reactcut.cli test_output/reaction_test_raw.mp4 \
    --out test_output                    # analyze
open test_output/reaction_test_raw_review.html
```

Expected on the synthetic demo (ground truth encoded in the generator):

| window   | generated content            | pipeline decision        |
|----------|------------------------------|--------------------------|
| 0–9s     | talking + movie action       | KEEP (speech)            |
| 9–14s    | silent, all static           | **TRIM** (dead stretch)  |
| 14–20s   | silent, movie action         | KEEP (cinema protection) |
| 20–27s   | talking, frozen movie        | KEEP (speech)            |
| 27–37s   | static then black, silent    | **TRIM** (dead filler)   |
| 37–60s   | talking + silent facecam     | KEEP (speech + visual)   |

Run the whole validation in one command: `python run_pilot.py`

## Layout configuration

Reaction raws differ per client (split-screen, corner PiP, full-bleed).
Regions are fractions of frame size, set via CLI:

```bash
# movie occupies top 60%, facecam bottom-right box
python -m reactcut.cli raw.mp4 --movie 0,0,1,0.60 --face 0.55,0.62,0.42,0.36
```

Deterministic fallback note: layouts are usually static per client
channel — once calibrated, bake them into the watch-folder service.

## NAS watch-folder mode (headless daemon)

```bash
python -m watch_folder --ingest /mnt/nas/00_Raw_Ingest \
                        --out    /mnt/nas/01_AutoCuts_Output
```

Waits for files to finish copying (size-stability check), processes,
never touches sources. systemd unit example is in the docstring of
`watch_folder.py`.

## Optional GPU tiers (activate on the dual-RTX node)

The deterministic tier is CPU-only and intentionally the floor. On the
rig, three optional hooks upgrade accuracy without changing outputs:

| hook                     | GPU | enables                                      |
|--------------------------|-----|----------------------------------------------|
| `reactcut.llm_hooks.whisperx_words`   | 0 | word-level timestamp snapping of cut edges |
| `reactcut.llm_hooks.face_kinetics`    | 1 | Py-Feat action units → emotion-drift logic |
| `reactcut.llm_hooks.vlm_ambiguous`    | 1 | Qwen3-VL (via vLLM) re-checks low-conf trims |

```bash
# vLLM side (GPU 1), OpenAI-compatible endpoint:
vllm serve Qwen/Qwen3-VL-8B-Instruct --limit-mm-per-prompt '{"video": 1}'

# pipeline side:
export REACTCUT_VLM_URL=http://localhost:8000/v1
export REACTCUT_VLM_MODEL=Qwen/Qwen3-VL-8B-Instruct
```

Blackwell note (RTX 5070 Ti, sm_120): install PyTorch with
`--index-url https://download.pytorch.org/whl/cu128`. If
faster-whisper/WhisperX hit CTranslate2/Blackwell issues, prefer
`nvidia/parakeet-tdt-0.6b-v2` via plain `transformers` (has native word
timestamps) — see the research report, model stack section.

## Calibration knobs (pilot → production)

| knob              | default | meaning                                        |
|-------------------|---------|------------------------------------------------|
| `--min-silence-ms`| 700     | silences shorter than this are not "dead"      |
| `--min-snr-db`    | 10      | speech must exceed noise floor by this         |
| `--motion-hi`     | 0.06    | per-second motion ≥ → region "active"          |
| `--motion-lo`     | 0.02    | per-second motion ≤ → region "static"          |
| FusionConfig.lead_pad_s / tail_pad_s | .25/.35 | handles around speech |

After the two-editor pilot, tune these against observed false-cut rate
(measured in review.html vs what editors actually cut).

## Repository layout

```
reactcut/
  __init__.py         architecture notes
  audio_analysis.py   Tier 1a + WhisperX hook
  video_analysis.py   Tier 1b (layout-aware motion/black)
  fusion.py           Tier 2 decision matrix + confidence
  exporters.py        Tier 3 FCP7 XML / markers / JSON
  report.py           Tier 4 editor review HTML
  llm_hooks.py        optional GPU tiers (graceful degradation)
  cli.py              one-command interface
demo/make_test_media.py  synthetic raw generator (ground truth)
run_pilot.py            end-to-end validation
watch_folder.py         NAS headless daemon (systemd-ready)
```

## Editor review flow (the human-approval loop)

1. Editor drops raw into `00_Raw_Ingest` (or you do).
2. Daemon writes `*_review.html` + XMLs to `01_AutoCuts_Output`.
3. Editor opens the review HTML — sees timeline, confidence, reasons.
4. Imports `*_roughcut_fcp7.xml` (pre-cut) **or** `*_markers_fcp7.xml`
   (full timeline with DEAD markers) into their Premiere project.
5. Approves/adjusts — every clip keeps draggable handles to the source.

## Roadmap to the full architecture

- [ ] Tier-2 GPU workers (Demucs stem separation before RMS when movie
      audio bleeds into the mic — the synthetic demo mixes cleanly, real
      client raws often don't)
- [ ] WhisperX/Parakeet word snapping (`llm_hooks.whisperx_words`)
- [ ] Py-Feat emotion drift (`llm_hooks.face_kinetics`)
- [ ] vLLM + Qwen3-VL ambiguous-segment arbitration
- [ ] Premiere MCP bridge integration: cutlist.json → marker placement
- [ ] Adobe Productions target project writing (vs plain XML import)
- [ ] Git smudge/clean checkpointing of generated XMLs
