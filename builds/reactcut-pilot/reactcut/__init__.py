"""
reactcut — Reaction Video Dead-Stretch Cutter (Pilot)

Layered, audio-first pipeline for flagging/cutting dead stretches in
reaction-video raws:

  Tier 1a  audio_analysis  deterministic speech activity (RMS + noise floor)
  Tier 1b  video_analysis  motion / freeze / black detection per layout region
  Tier 2   fusion          decision matrix -> keep/trim intervals + confidence
  Tier 3   exporters       FCP7 XML (Premiere), markers, JSON cut list
  Tier 4   report          self-contained HTML review report for editors

Design rules (from editorial requirements):
  * NEVER modify or re-encode source media. All outputs are references.
  * Every cut keeps handles: Premiere XML clips point into the original file,
    so editors can drag clip edges back out (non-destructive by construction).
  * Audio-first: the "is this dead?" signal is primarily speech; vision only
    disambiguates (cinema action, silent visual reactions).
  * Human approval: outputs are proposals (markers / rough cut), never
    destructive edits.
"""

__version__ = "0.1.0"
