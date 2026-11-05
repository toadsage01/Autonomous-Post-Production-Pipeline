# S3E7: a real editor's project vs our blind tests

Source: `data/S3E7/S3_EP7.prproj` (Premiere project of the delivered S3E7 reaction edit).
Extracted with `python -m editor_agent.prproj data/S3E7/S3_EP7.prproj --out data/S3E7`;
add `--xml` to also write the decompressed project XML (59 MB, not committed).

The raw reaction file (`FROM S3 EP7 REACTION.mov`, 48 min, 1440p60) is not in the repo,
so spike v1 has not run on this episode yet. This compares what the editor did with
what the tests exercised.

## Comparison matrix

| | Blind test 1 (v0, synthetic) | Spike v1 test (synthetic reaction) | **Editor, S3E7 (real)** |
|---|---|---|---|
| Input | 20 s, one file | 60 s, one file | 48.2 min reaction (2560×1440, 60 fps) + 48.8 min episode (1920×960, 23.976 fps) |
| Output | 11.5 s, 3 clips | 46.2 s, 3 clips | 32.9 min, 3,198 clips on 5 video + 2 audio tracks |
| Removed from the session | 8.5 s (43%) | 18 s (30%) | 15.3 min (31.8%) |
| Removed gaps | 2 (3.5 s, 5 s) | 2 (6 s, 12 s) | 300, median 1.5 s, p90 8.3 s, max 30.5 s |
| Kept segments | 3 | 3 | 300, median 5.2 s |
| Cut rate | — | — | 14.8 cuts per output minute |
| Order | chronological | chronological | chronological, no reordering |
| Audio vs video cuts | locked | locked | locked on all 487 reactor cuts (no J/L cuts) |
| Who decided | Claude agent alone | reactcut + Claude on 1 uncertain segment | editor |
| Score vs reference | kept-time IoU 0.993 | recall 0.767, 0 false cuts | reference itself |

## Task coverage

| Editing task in S3E7 | Size in the edit | Covered by tests? |
|---|---|---|
| Trim dead stretches from the reactor session | 300 gaps, 15.3 min removed | ✓ (2 large gaps only) |
| Switch layouts (MAIN / SPLIT / BLUR via MULTICAM) | 187 cuts that remove no time | ✗ |
| Show or hide the episode picture and sound | on screen 16.1 of 32.9 min, 515 clips, median 1.6 s | ✗ |
| Styling: blurred episode background, rounded crops | ~1,500 crops, 988 blur clips | ✗ (template-like: built once in nested sequences) |
| Frame graphics | 197 shape clips | ✗ |
| Censoring | 1 mosaic | ✗ |
| Head trim | first 12 s removed | ✓ (same mechanism as trims) |

## Removed-gap profile

| Gap length | Gaps | Share of removed time |
|---|---|---|
| < 0.5 s | 61 | 2% |
| 0.5–1 s | 52 | 4% |
| 1–3 s | 86 | 16% |
| 3–10 s | 81 | 48% |
| 10–30 s | 19 | 27% |
| 30–120 s | 1 | 3% |

## Can the detector reach 75% on this editor?

Upper bound on dead-time recall if the detector agreed with the editor about where every
removable stretch is, but kept its cut geometry (`score.geometry_ceiling`):

| Detector geometry | Recall ceiling | Gaps reachable |
|---|---|---|
| reactcut today: 1 s bins, 0.25/0.35 s padding, 0.8 s minimum | **62.2%** | 113 / 300 |
| 0.1 s bins, same padding | 77.7% | 150 / 300 |
| 0.1 s bins, 0.10/0.15 s padding, 0.3 s minimum | 88.3% | 215 / 300 |
| word-level edges (0.04 s), 0.05 s padding, 0.25 s minimum | 95.0% | 258 / 300 |

## Findings

1. **The 75% gate is out of reach with today's detector geometry** on this editor's cut,
   before any detection error. Finer bins and tighter padding are the first change for
   spike v2 (filed as F-002 for lane 02, which owns reactcut).
2. **The synthetic tests understate the job.** They had two large gaps; real trimming is
   300 mostly short gaps at about 15 cuts per output minute.
3. **Trimming is one of four jobs.** Layout switching and episode in/out are as frequent
   as trims. The editor's style (chronological, straight cuts, reusable layout templates)
   means the whole edit can be described as kept ranges + layout per range + episode
   visibility per range. That is a compact target for the agent in v2.

## Caveats

- Ceilings assume every removed gap is silence-like. Gaps where the reactor talked
  off-topic cannot be found by silence detection, so real recall will be lower.
- The 187 no-removal cuts are counted; the multicam angle chosen at each is not decoded yet.
