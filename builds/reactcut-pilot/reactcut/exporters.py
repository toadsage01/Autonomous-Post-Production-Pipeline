"""
Tier 3 — Non-destructive exporters.

Emits:
  * roughcut_fcp7.xml  — FCP7 (xmeml v4) sequence of KEEP intervals,
                          referencing the ORIGINAL media file. Imported into
                          Premiere Pro as a pre-cut sequence with full clip
                          handles (editors can drag edges back out).
  * markers_fcp7.xml   — full-length sequence with TRIM proposals as
                          sequence markers (color-coded by name prefix).
  * cutlist.json       — machine-readable decisions (for MCP bridges /
                          downstream agents).

The source media is NEVER re-encoded, moved, or modified.
"""

from __future__ import annotations

import json
import os
import subprocess
import urllib.parse
from pathlib import Path
from xml.sax.saxutils import escape

from .fusion import FusionResult


# --------------------------------------------------------------------------

def probe_media(path: str) -> dict:
    """ffprobe -> fps rational, dimensions, duration, audio layout."""
    cmd = [
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_streams", "-show_format", path,
    ]
    out = subprocess.run(cmd, capture_output=True, check=True).stdout
    data = json.loads(out)

    v = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    if v is None:
        raise RuntimeError(f"No video stream in {path}")

    num, den = (int(x) for x in v["r_frame_rate"].split("/"))
    fps = num / den
    if den == 1001:            # NTSC pull-down (29.97, 23.976)
        timebase, ntsc = num, True
    else:
        timebase, ntsc = int(round(fps)), False

    duration = float(v.get("duration") or data["format"].get("duration") or 0.0)
    return {
        "fps": fps,
        "fps_num": num, "fps_den": den,
        "timebase": timebase, "ntsc": ntsc,
        "width": int(v["width"]),
        "height": int(v["height"]),
        "duration": duration,
        "total_frames": int(round(duration * fps)),
        "audio": bool(a),
        "sample_rate": int(a["sample_rate"]) if a else 48_000,
        "channels": int(a.get("channels", 2)) if a else 2,
    }


def _pathurl(path: str) -> str:
    abs_p = os.path.abspath(path).replace("\\", "/")
    return "file://localhost/" + urllib.parse.quote(abs_p, safe="/:")


# --------------------------------------------------------------------------
# FCP7 XML writer
# --------------------------------------------------------------------------

class FCP7XML:
    """Minimal, Premiere-compatible FCP7 (xmeml v4) writer."""

    def __init__(self, media: dict, source_path: str):
        self.m = media
        self.src = source_path
        self.tb = media["timebase"]
        self.ntsc = media["ntsc"]
        self.fps = media["fps"]

    def _rate(self, indent: str) -> str:
        return (f"{indent}<rate><timebase>{self.tb}</timebase>"
                f"<ntsc>{'TRUE' if self.ntsc else 'FALSE'}</ntsc></rate>\n")

    def _file_decl(self, indent: str) -> str:
        m = self.m
        x = indent
        s = f'{x}<file id="reactcut-src-1">\n'
        s += f"{x}  <name>{escape(Path(self.src).name)}</name>\n"
        s += f"{x}  <pathurl>{escape(_pathurl(self.src))}</pathurl>\n"
        s += self._rate(x + "  ")
        s += f"{x}  <duration>{m['total_frames']}</duration>\n"
        s += f"{x}  <media>\n"
        s += f"{x}    <video>\n"
        s += f"{x}      <samplecharacteristics>\n"
        s += self._rate(x + "        ")
        s += f"{x}        <width>{m['width']}</width>\n"
        s += f"{x}        <height>{m['height']}</height>\n"
        s += f"{x}      </samplecharacteristics>\n"
        s += f"{x}    </video>\n"
        s += f"{x}    <audio>\n"
        s += f"{x}      <samplecharacteristics>\n"
        s += f"{x}        <depth>16</depth>\n"
        s += f"{x}        <samplerate>{m['sample_rate']}</samplerate>\n"
        s += f"{x}      </samplecharacteristics>\n"
        s += f"{x}      <channelcount>{m['channels']}</channelcount>\n"
        s += f"{x}    </audio>\n"
        s += f"{x}  </media>\n"
        s += f"{x}</file>\n"
        return s

    def _clipitem(self, cid: int, src_in: float, src_out: float,
                  rec_start: float, rec_end: float, indent: str,
                  audio_track: int = 0) -> str:
        m = self.m
        x = indent
        f_in = max(0, int(round(src_in * self.fps)))
        f_out = max(f_in + 1, int(round(src_out * self.fps)))
        r_start = int(round(rec_start * self.fps))
        r_end = max(r_start + 1, int(round(rec_end * self.fps)))

        s = f'{x}<clipitem id="reactcut-clip-{cid}">\n'
        s += f"{x}  <name>{escape(Path(self.src).name)}</name>\n"
        s += f"{x}  <enabled>TRUE</enabled>\n"
        s += f"{x}  <duration>{f_out - f_in}</duration>\n"
        s += self._rate(x + "  ")
        s += f"{x}  <start>{r_start}</start>\n"
        s += f"{x}  <end>{r_end}</end>\n"
        s += f"{x}  <in>{f_in}</in>\n"
        s += f"{x}  <out>{f_out}</out>\n"
        if audio_track:
            s += (f"{x}  <sourcetrack><mediatype>audio</mediatype>"
                  f"<trackindex>{audio_track}</trackindex></sourcetrack>\n")
        s += f'{x}  <file id="reactcut-src-1"/>\n'
        s += f"{x}</clipitem>\n"
        return s

    def _header(self, seq_name: str, seq_frames: int) -> str:
        s = '<?xml version="1.0" encoding="UTF-8"?>\n'
        s += '<!DOCTYPE xmeml>\n'
        s += '<xmeml version="4">\n'
        s += f'<sequence id="reactcut-sequence">\n'
        s += f"  <name>{escape(seq_name)}</name>\n"
        s += f"  <duration>{seq_frames}</duration>\n"
        s += self._rate("  ")
        return s

    def roughcut(self, keep_intervals, seq_name="Reactor_AutoRoughCut") -> str:
        """Sequences of KEEP intervals, contiguous on the record timeline."""
        m = self.m
        n_ch = min(m["channels"], 2) if m["audio"] else 0
        rec_t = 0.0
        clips_v = []
        clips_a = {ch: [] for ch in range(1, n_ch + 1)}
        for i, (s, e) in enumerate(keep_intervals, start=1):
            dur = e - s
            clips_v.append(self._clipitem(i, s, e, rec_t, rec_t + dur, "          "))
            for ch in range(1, n_ch + 1):
                clips_a[ch].append(self._clipitem(1000 + i * 10 + ch, s, e,
                                                  rec_t, rec_t + dur, "          ",
                                                  audio_track=ch))
            rec_t += dur
        seq_frames = int(round(rec_t * self.fps))

        xml = self._header(seq_name, seq_frames)
        xml += "  <media>\n    <video>\n"
        xml += "      <format>\n        <samplecharacteristics>\n"
        xml += self._rate("          ")
        xml += f"          <width>{m['width']}</width>\n"
        xml += f"          <height>{m['height']}</height>\n"
        xml += "        </samplecharacteristics>\n      </format>\n"
        xml += "      <track>\n"
        xml += self._file_decl("        ")
        xml += "".join(clips_v)
        xml += "      </track>\n    </video>\n"
        xml += "    <audio>\n"
        for ch in range(1, n_ch + 1):
            xml += "      <track>\n"
            if ch == 1:
                xml += self._file_decl("        ")
            xml += "".join(clips_a[ch])
            xml += "      </track>\n"
        if n_ch == 0:
            xml += "      <track>\n      </track>\n"
        xml += "    </audio>\n  </media>\n</sequence>\n</xmeml>\n"
        return xml

    def markers(self, trims, seq_name="Reactor_DeadStretch_Markers") -> str:
        """Full-length sequence + sequence markers on every trim proposal."""
        m = self.m
        seq_frames = m["total_frames"]

        xml = self._header(seq_name, seq_frames)
        xml += "  <media>\n    <video>\n"
        xml += "      <format>\n        <samplecharacteristics>\n"
        xml += self._rate("          ")
        xml += f"          <width>{m['width']}</width>\n"
        xml += f"          <height>{m['height']}</height>\n"
        xml += "        </samplecharacteristics>\n      </format>\n"
        xml += "      <track>\n"
        xml += self._file_decl("        ")
        xml += self._clipitem(1, 0.0, m["duration"], 0.0, m["duration"], "        ")
        xml += "      </track>\n    </video>\n"
        xml += "    <audio>\n"
        if m["audio"]:
            for ch in range(1, min(m["channels"], 2) + 1):
                xml += "      <track>\n"
                if ch == 1:
                    xml += self._file_decl("        ")
                xml += self._clipitem(2, 0.0, m["duration"], 0.0, m["duration"],
                                      "        ", audio_track=ch)
                xml += "      </track>\n"
        xml += "    </audio>\n  </media>\n"

        for k, seg in enumerate(trims):
            mid = int(round(((seg.start + seg.end) / 2.0) * self.fps))
            name = f"DEAD {seg.start:.1f}-{seg.end:.1f}s conf {seg.confidence:.2f}"
            comment = "; ".join(seg.reasons)
            xml += "  <marker>\n"
            xml += f"    <comment>{escape(comment)}</comment>\n"
            xml += f"    <name>{escape(name)}</name>\n"
            xml += f"    <start>{mid}</start>\n    <end>-1</end>\n"
            xml += "  </marker>\n"
        xml += "</sequence>\n</xmeml>\n"
        return xml


# --------------------------------------------------------------------------

def export_all(source_path: str, fusion: FusionResult, out_dir: str,
               media: dict | None = None) -> dict:
    media = media or probe_media(source_path)
    writer = FCP7XML(media, source_path)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(source_path).stem

    keeps = [(s.start, s.end) for s in fusion.segments if s.action == "keep"]
    trims = [s for s in fusion.segments if s.action == "trim"]

    paths = {}

    rough = out / f"{stem}_roughcut_fcp7.xml"
    rough.write_text(writer.roughcut(keeps), encoding="utf-8")
    paths["roughcut_xml"] = str(rough)

    marks = out / f"{stem}_markers_fcp7.xml"
    marks.write_text(writer.markers(trims), encoding="utf-8")
    paths["markers_xml"] = str(marks)

    cutlist = out / f"{stem}_cutlist.json"
    payload = {
        "source": os.path.abspath(source_path),
        "duration_s": round(fusion.duration, 3),
        "stats": fusion.stats,
        "segments": [
            {
                "start": round(s.start, 3), "end": round(s.end, 3),
                "duration": round(s.end - s.start, 3),
                "action": s.action, "confidence": s.confidence,
                "reasons": s.reasons, "signals": s.signals,
            } for s in fusion.segments
        ],
    }
    cutlist.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    paths["cutlist_json"] = str(cutlist)

    return paths
