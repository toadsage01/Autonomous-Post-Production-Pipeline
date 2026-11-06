"""Perception tier: reactcut-pilot (read-only) finds candidate dead stretches.

This module only adapts reactcut's output; detection logic stays in
builds/reactcut-pilot. Decisions the agent changes are applied here and
re-exported through reactcut's own FCP7 exporters.
"""
from __future__ import annotations

import sys
from pathlib import Path

REACTCUT = Path(__file__).resolve().parents[2] / "reactcut-pilot"
if str(REACTCUT) not in sys.path:
    sys.path.insert(0, str(REACTCUT))

from reactcut.audio_analysis import AudioConfig, analyze_audio
from reactcut.exporters import export_all
from reactcut.fusion import FusionConfig, FusionResult, Segment, fuse
from reactcut.video_analysis import Layout, VideoConfig, analyze_video

__all__ = ["Layout", "analyze", "apply_decisions", "export", "segment_table", "trims_of"]


def analyze(source: str, layout: Layout | None = None) -> FusionResult:
    audio = analyze_audio(source, AudioConfig())
    video = analyze_video(source, layout or Layout(), VideoConfig())
    return fuse(audio, video, FusionConfig())


def segment_table(fusion: FusionResult, review_threshold: float) -> list[dict]:
    """Segments as plain dicts; `review` marks the ones the agent must decide."""
    rows = []
    for i, s in enumerate(fusion.segments):
        rows.append({
            "index": i, "start": round(s.start, 2), "end": round(s.end, 2),
            "action": s.action, "confidence": s.confidence,
            "reasons": s.reasons, "signals": s.signals,
            "review": s.confidence < review_threshold,
        })
    return rows


def trims_of(fusion: FusionResult) -> list[tuple[float, float]]:
    return [(s.start, s.end) for s in fusion.segments if s.action == "trim"]


def apply_decisions(fusion: FusionResult, decisions: dict[int, dict]) -> FusionResult:
    """Return a new FusionResult with the agent's keep/trim overrides applied."""
    segs = []
    for i, s in enumerate(fusion.segments):
        d = decisions.get(i)
        if d and d["action"] != s.action:
            s = Segment(start=s.start, end=s.end, action=d["action"], confidence=s.confidence,
                        reasons=[f"agent: {d['reason']}"], signals=s.signals)
        segs.append(s)
    trim_s = sum(s.end - s.start for s in segs if s.action == "trim")
    stats = {**fusion.stats,
             "trim_s": round(trim_s, 2),
             "keep_s": round(fusion.duration - trim_s, 2),
             "n_trims": sum(s.action == "trim" for s in segs),
             "n_keeps": sum(s.action == "keep" for s in segs)}
    return FusionResult(duration=fusion.duration, segments=segs, stats=stats, per_second=fusion.per_second)


def export(source: str, fusion: FusionResult, out_dir: str) -> dict:
    return export_all(source, fusion, out_dir)
