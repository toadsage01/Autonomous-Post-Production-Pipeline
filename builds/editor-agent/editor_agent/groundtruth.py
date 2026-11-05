"""Editor ground truth: what the human actually removed.

Accepted inputs:
  * FCP7 XML exported from Premiere (File > Export > Final Cut Pro XML) of the
    editor's trimmed sequence. Kept source ranges are read from video clipitems;
    everything else in the source counts as removed.
  * JSON: {"duration_s": 3600, "trims": [[s, e], ...]}  or  {"keeps": [...]}.
"""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path


def _fps(el) -> float | None:
    rate = el.find("rate")
    if rate is None or rate.findtext("timebase") is None:
        return None
    tb = float(rate.findtext("timebase"))
    return tb * 1000 / 1001 if (rate.findtext("ntsc") or "").upper() == "TRUE" else tb


def fcp7_keeps(path: str) -> tuple[list[tuple[float, float]], float | None]:
    """Kept source ranges (seconds) and source duration from an FCP7 XML."""
    root = ET.parse(path).getroot()
    seq = root.find(".//sequence")
    seq_fps = _fps(seq) if seq is not None else None
    keeps = []
    for clip in root.iterfind(".//sequence/media/video/track/clipitem"):
        if (clip.findtext("enabled") or "TRUE").upper() == "FALSE":
            continue
        fps = _fps(clip) or seq_fps
        a, b = clip.findtext("in"), clip.findtext("out")
        if fps and a is not None and b is not None and int(b) > int(a):
            keeps.append((int(a) / fps, int(b) / fps))
    duration = None
    for f in root.iter("file"):
        fps = _fps(f)
        if fps and f.findtext("duration"):
            duration = int(f.findtext("duration")) / fps
            break
    return sorted(keeps), duration


def complement(keeps, duration: float) -> list[tuple[float, float]]:
    out, t = [], 0.0
    for a, b in sorted(keeps):
        if a > t + 1e-3:
            out.append((t, a))
        t = max(t, b)
    if duration > t + 1e-3:
        out.append((t, duration))
    return out


def load_trims(path: str, duration: float | None = None) -> tuple[list[tuple[float, float]], float]:
    p = Path(path)
    if p.suffix.lower() == ".json":
        data = json.loads(p.read_text())
        duration = data.get("duration_s", duration)
        if duration is None:
            raise ValueError("ground-truth JSON needs duration_s")
        if "trims" in data:
            return [tuple(x) for x in data["trims"]], duration
        return complement([tuple(x) for x in data["keeps"]], duration), duration
    keeps, file_dur = fcp7_keeps(str(p))
    duration = duration or file_dur
    if duration is None:
        raise ValueError("could not read source duration from XML; pass it explicitly")
    return complement(keeps, duration), duration
