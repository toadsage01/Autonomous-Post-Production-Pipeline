"""
Tier 2 — Decision fusion.

Cross-references reactor speech with per-region visual dynamics and emits
keep/trim intervals with confidence + human-readable reasons.

Decision matrix (editorial rules):

  Reactor Signal        | Cinema/Movie Signal   | Action | Rationale
  ----------------------+-----------------------+--------+------------------
  speech active         | anything              | KEEP   | reactor talking
  silent                | high motion           | KEEP   | watching action
  silent                | facecam motion        | KEEP   | silent visual react
  silent                | static + not black    | TRIM   | dead stretch
  silent (or any)       | black / frozen screen | TRIM   | dead filler

Confidence is derived from how far each signal sits from its threshold
(logistic squash), so editors see *how sure* the machine is, and can
calibrate thresholds after the pilot.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .audio_analysis import AudioResult
from .video_analysis import VideoResult, resample_to_seconds


@dataclass
class FusionConfig:
    motion_hi: float = 0.06       # per-second motion above this = "active"
    motion_lo: float = 0.02       # below this = "static"
    black_thresh: float = 0.90    # black_ratio above this = black frame
    min_trim_s: float = 0.8       # trims shorter than this get absorbed
    min_keep_s: float = 0.6       # keeps shorter than this get absorbed
    lead_pad_s: float = 0.25      # handle left of speech (protect onsets)
    tail_pad_s: float = 0.35      # handle right of speech (protect tails)


@dataclass
class Segment:
    start: float
    end: float
    action: str                    # "keep" | "trim"
    confidence: float
    reasons: list = field(default_factory=list)
    signals: dict = field(default_factory=dict)


@dataclass
class FusionResult:
    duration: float
    segments: list
    stats: dict
    per_second: dict               # for the review report timeline


def _conf(margin: float, k: float = 18.0) -> float:
    """Logistic squash of a threshold margin into (0.5, 1.0)."""
    return float(1.0 / (1.0 + np.exp(-k * margin)))


def fuse(audio: AudioResult, video: VideoResult,
         cfg: FusionConfig | None = None) -> FusionResult:
    cfg = cfg or FusionConfig()
    bin_s = 1.0

    # --- align all signals onto per-second bins --------------------------
    t, movie_m, face_m, full_m, black = resample_to_seconds(video, bin_s)
    n = t.size

    speech = np.zeros(n, dtype=bool)
    w = bin_s
    for (s, e) in audio.speech_segments:
        i0 = max(0, int(np.floor(s / w)))
        i1 = min(n - 1, int(np.ceil(e / w) - 1))
        if i1 >= i0:
            speech[i0:i1 + 1] = True

    movie_active = movie_m >= cfg.motion_hi
    face_active = face_m >= cfg.motion_hi
    movie_static = movie_m <= cfg.motion_lo
    face_static = face_m <= cfg.motion_lo
    is_black = black >= cfg.black_thresh

    # --- per-second decision ---------------------------------------------
    actions, confs, reasons = [], [], []
    for i in range(n):
        sig = {
            "speech": bool(speech[i]),
            "movie_motion": round(float(movie_m[i]), 4),
            "face_motion": round(float(face_m[i]), 4),
            "black": round(float(black[i]), 4),
        }
        if speech[i]:
            act = "keep"
            why = ["reactor speech"]
            m = (audio.speech_ratio and 0.5) + 0.5
            c = 0.99
        elif is_black[i]:
            act = "trim"
            why = ["black/frozen screen", "no speech"]
            c = _conf(black[i] - cfg.black_thresh + 0.08)
        elif movie_active[i]:
            act = "keep"
            why = ["cinema pane active — audience watching action"]
            c = _conf((movie_m[i] - cfg.motion_hi) / cfg.motion_hi)
        elif face_active[i]:
            act = "keep"
            why = ["silent visual reaction (facecam motion)"]
            c = _conf((face_m[i] - cfg.motion_hi) / cfg.motion_hi)
        else:
            act = "trim"
            m_dead = min(
                (cfg.motion_lo - movie_m[i]) / max(cfg.motion_lo, 1e-6),
                (cfg.motion_lo - face_m[i]) / max(cfg.motion_lo, 1e-6),
            )
            why = ["no speech", "both regions static (emotion drift)"]
            c = _conf(m_dead * 0.5 + 0.05)
        actions.append(act)
        confs.append(max(0.5, min(1.0, c)))
        reasons.append(why)

    # --- merge consecutive seconds into intervals -------------------------
    segments: list[Segment] = []
    i = 0
    while i < n:
        j = i
        while j + 1 < n and actions[j + 1] == actions[i]:
            j += 1
        seg = Segment(
            start=i * w, end=(j + 1) * w, action=actions[i],
            confidence=round(float(np.mean(confs[i:j + 1])), 3),
            reasons=sorted({r for rr in reasons[i:j + 1] for r in rr}),
            signals={
                "speech": bool(speech[i:j + 1].any()),
                "movie_motion": round(float(movie_m[i:j + 1].mean()), 4),
                "face_motion": round(float(face_m[i:j + 1].mean()), 4),
                "black": round(float(black[i:j + 1].mean()), 4),
            },
        )
        segments.append(seg)
        i = j + 1

    # --- absorb slivers (min durations) -----------------------------------
    segments = _absorb_slivers(segments, cfg)

    # --- handles: shrink trims away from neighbouring speech --------------
    for k, seg in enumerate(segments):
        if seg.action != "trim":
            continue
        if k > 0 and segments[k - 1].action == "keep":
            seg.start = min(seg.end - 0.2, seg.start + cfg.lead_pad_s)
        if k + 1 < len(segments) and segments[k + 1].action == "keep":
            seg.end = max(seg.start + 0.2, seg.end - cfg.tail_pad_s)

    stats = {
        "total_s": round(audio.duration, 2),
        "speech_ratio": round(audio.speech_ratio, 3),
        "trim_s": round(sum(s.end - s.start for s in segments if s.action == "trim"), 2),
        "keep_s": round(sum(s.end - s.start for s in segments if s.action == "keep"), 2),
        "n_trims": sum(1 for s in segments if s.action == "trim"),
        "n_keeps": sum(1 for s in segments if s.action == "keep"),
        "est_time_saved_min": round(
            sum(s.end - s.start for s in segments if s.action == "trim") / 60.0, 2),
    }

    per_second = {
        "t": t.tolist(),
        "speech": speech.astype(int).tolist(),
        "movie_motion": movie_m.tolist(),
        "face_motion": face_m.tolist(),
        "black": black.tolist(),
        "action": actions,
        "conf": [round(c, 3) for c in confs],
    }
    return FusionResult(duration=audio.duration, segments=segments,
                        stats=stats, per_second=per_second)


def _absorb_slivers(segs: list[Segment], cfg: FusionConfig) -> list[Segment]:
    changed = True
    while changed and len(segs) > 1:
        changed = False
        out: list[Segment] = []
        for s in segs:
            dur = s.end - s.start
            min_d = cfg.min_trim_s if s.action == "trim" else cfg.min_keep_s
            if dur < min_d and out:
                prev = out[-1]
                # merge into previous (previous action wins; it's the context)
                prev.end = s.end
                prev.confidence = round(min(prev.confidence, s.confidence), 3)
                changed = True
                continue
            if out and out[-1].action == s.action:
                out[-1].end = s.end
                changed = changed or True
                continue
            out.append(s)
        segs = out
    return segs
