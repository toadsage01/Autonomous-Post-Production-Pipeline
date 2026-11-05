"""
reactcut CLI — one command per raw file.

Examples:
  # default layout (movie left 70%, facecam right PiP)
  python -m reactcut.cli /mnt/nas/00_Raw_Ingest/reaction_raw.mp4 --out /mnt/nas/01_AutoCuts_Output

  # custom PiP layout (fractions x,y,w,h)
  python -m reactcut.cli raw.mp4 --face 0.04,0.62,0.30,0.34 --movie 0,0,1,0.60

  # stricter silence (noisy room) + cinema protection off is NOT exposed
  # in the pilot; tune thresholds here:
  python -m reactcut.cli raw.mp4 --min-silence-ms 900 --motion-hi 0.08
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

from .audio_analysis import AudioConfig, analyze_audio
from .exporters import export_all, probe_media
from .fusion import FusionConfig, fuse
from .report import generate_report
from .video_analysis import Layout, VideoConfig, analyze_video


def parse_rect(s: str) -> tuple:
    parts = [float(x) for x in s.split(",")]
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("rect must be x,y,w,h fractions")
    return tuple(parts)


def run(source: str, out_dir: str, layout: Layout,
        audio_cfg: AudioConfig, video_cfg: VideoConfig,
        fusion_cfg: FusionConfig, quiet: bool = False) -> dict:
    t0 = time.time()
    if not quiet:
        print(f"[reactcut] probing  {source}")
    media = probe_media(source)

    if not quiet:
        print(f"[reactcut] audio    tier-1a (RMS + adaptive noise floor)")
    audio = analyze_audio(source, audio_cfg)

    if not quiet:
        print(f"[reactcut] vision   tier-1b ({video_cfg.sample_fps} fps @ "
              f"{video_cfg.width}px, regions: movie+facecam)")
    video = analyze_video(source, layout, video_cfg)

    if not quiet:
        print("[reactcut] fusion   tier-2 (speech x cinema x facecam matrix)")
    fusion = fuse(audio, video, fusion_cfg)

    if not quiet:
        print(f"[reactcut] export   tier-3 (FCP7 XML + markers + cutlist + report)")
    paths = export_all(source, fusion, out_dir, media=media)

    thresholds = {
        "motion_hi": fusion_cfg.motion_hi,
        "motion_lo": fusion_cfg.motion_lo,
        "black_thresh": fusion_cfg.black_thresh,
        "min_trim_s": fusion_cfg.min_trim_s,
        "min_keep_s": fusion_cfg.min_keep_s,
        "lead_pad_s": fusion_cfg.lead_pad_s,
        "tail_pad_s": fusion_cfg.tail_pad_s,
        "audio_min_snr_db": audio_cfg.min_snr_db,
        "audio_min_silence_ms": audio_cfg.min_silence_ms,
        "noise_floor_db": round(audio.noise_floor_db, 1),
        "speech_threshold_db": round(audio.threshold_db, 1),
    }
    report_path = Path(out_dir) / f"{Path(source).stem}_review.html"
    generate_report(source, fusion, str(report_path), thresholds)
    paths["review_html"] = str(report_path)

    elapsed = time.time() - t0
    if not quiet:
        s = fusion.stats
        print(f"[reactcut] done in {elapsed:.1f}s — "
              f"{s['n_trims']} trims ({s['trim_s']:.0f}s dead air, "
              f"{s['est_time_saved_min']:.1f} min scrub saved)")
        for k, v in paths.items():
            print(f"    {k:14s} {v}")
    return {"paths": paths, "stats": fusion.stats, "elapsed": elapsed}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="reactcut")
    ap.add_argument("source", help="raw reaction video file")
    ap.add_argument("--out", default="./reactcut_output", help="output dir")
    ap.add_argument("--face", type=parse_rect, default=None,
                    help="facecam rect x,y,w,h (fractions)")
    ap.add_argument("--movie", type=parse_rect, default=None,
                    help="movie pane rect x,y,w,h (fractions)")
    ap.add_argument("--sample-fps", type=float, default=4.0)
    ap.add_argument("--min-silence-ms", type=int, default=700)
    ap.add_argument("--min-snr-db", type=float, default=10.0)
    ap.add_argument("--motion-hi", type=float, default=0.06)
    ap.add_argument("--motion-lo", type=float, default=0.02)
    ap.add_argument("--json", action="store_true", help="print result JSON")
    args = ap.parse_args(argv)

    layout = Layout(movie=args.movie or Layout.movie,
                    face=args.face or Layout.face)
    res = run(
        args.source, args.out, layout,
        AudioConfig(min_silence_ms=args.min_silence_ms,
                    min_snr_db=args.min_snr_db),
        VideoConfig(sample_fps=args.sample_fps),
        FusionConfig(motion_hi=args.motion_hi, motion_lo=args.motion_lo),
    )
    if args.json:
        print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
