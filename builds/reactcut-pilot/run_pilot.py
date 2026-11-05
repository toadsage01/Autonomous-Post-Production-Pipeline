"""
One-command pilot demonstration.

Generates the synthetic reaction raw, runs the full reactcut pipeline on
it, and validates every output (XML well-formedness, JSON, HTML report).
This is the "10-minute pilot" — the same command works unchanged on the
dual-RTX Ubuntu rig pointed at real client footage:

    python run_pilot.py /mnt/nas/00_Raw_Ingest/some_real_raw.mp4
"""

from __future__ import annotations

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

from reactcut.audio_analysis import AudioConfig  # noqa: E402
from reactcut.cli import run  # noqa: E402
from reactcut.fusion import FusionConfig  # noqa: E402
from reactcut.video_analysis import Layout, VideoConfig  # noqa: E402


def validate_outputs(paths: dict) -> list:
    issues = []
    for key in ("roughcut_xml", "markers_xml"):
        try:
            tree = ET.parse(paths[key])
            root = tree.getroot()
            if root.tag != "xmeml":
                issues.append(f"{key}: root tag is {root.tag}")
            seq = root.find("sequence")
            if seq is None:
                issues.append(f"{key}: no <sequence>")
            n_clips = len(seq.findall(".//video/track/clipitem")) if seq is not None else 0
            print(f"  [ok] {key}: well-formed XML, "
                  f"{n_clips} video clipitems")
        except Exception as exc:
            issues.append(f"{key}: {exc}")
    for key in ("cutlist_json",):
        try:
            import json
            data = json.loads(Path(paths[key]).read_text())
            n = len(data["segments"])
            print(f"  [ok] {key}: {n} segments")
        except Exception as exc:
            issues.append(f"{key}: {exc}")
    html = Path(paths["review_html"])
    if html.exists() and html.stat().st_size > 2000:
        print(f"  [ok] review_html: {html.stat().st_size // 1024} KB")
    else:
        issues.append("review_html missing/too small")
    return issues


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else None
    out_dir = HERE / "test_output"
    out_dir.mkdir(exist_ok=True)

    if target:
        source = target
        print(f"[pilot] analyzing provided file: {source}")
    else:
        from demo.make_test_media import main as make_media
        source = make_media(str(out_dir))

    layout = Layout(
        movie=(0.0, 0.0, 0.70, 1.0),
        face=(0.72, 0.18, 0.26, 0.64),
    )
    res = run(
        source, str(out_dir), layout,
        AudioConfig(min_silence_ms=700),
        VideoConfig(sample_fps=4.0, width=320),
        FusionConfig(),
    )

    print("\n[pilot] validating outputs ...")
    issues = validate_outputs(res["paths"])
    if issues:
        print("[pilot] ISSUES:")
        for i in issues:
            print(f"   - {i}")
        return 1
    print("[pilot] all outputs valid. Editor review flow:\n"
          "   1. open *_review.html  — inspect timeline + segments\n"
          "   2. import *_roughcut_fcp7.xml into Premiere  — pre-cut sequence\n"
          "   3. or import *_markers_fcp7.xml  — full timeline with flags\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
