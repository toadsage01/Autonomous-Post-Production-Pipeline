"""
NAS watch-folder daemon (the "headless ingest" layer).

Polls an ingest directory, waits for files to stabilize (copy finished),
runs the reactcut pipeline, and drops results into the output directory
next to a ready flag. Designed to run under systemd on the automation
node:

    [Unit]
    Description=reactcut watch folder
    After=network-online.target

    [Service]
    User=ai
    WorkingDirectory=/opt/reactcut
    ExecStart=/home/ai/ai_pipeline_env/bin/python -m watch_folder \
        --ingest /mnt/nas/00_Raw_Ingest --out /mnt/nas/01_AutoCuts_Output
    Restart=always

    [Install]
    WantedBy=multi-user.target

Safety: source files are only ever READ. Outputs land in a separate
directory; originals are never moved, renamed, or modified.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

from reactcut.audio_analysis import AudioConfig
from reactcut.cli import run
from reactcut.fusion import FusionConfig
from reactcut.video_analysis import Layout, VideoConfig

MEDIA_EXT = {".mp4", ".mov", ".mxf", ".mkv", ".m4v", ".avi", ".mts", ".m2ts"}


def stable_size(path: Path, wait_s: float = 20.0, poll_s: float = 5.0) -> bool:
    """True once file size stops changing for `wait_s` seconds."""
    last, t_last = -1, 0.0
    while True:
        try:
            size = path.stat().st_size
        except OSError:
            return False
        now = time.time()
        if size != last:
            last, t_last = size, now
        elif now - t_last >= wait_s:
            return True
        time.sleep(poll_s)


def already_done(source: Path, out_dir: Path) -> bool:
    return (out_dir / f"{source.stem}_cutlist.json").exists()


def watch(ingest: str, out: str, layout: Layout, poll_s: float,
          quiet: bool = False):
    ingest_p, out_p = Path(ingest), Path(out)
    ingest_p.mkdir(parents=True, exist_ok=True)
    out_p.mkdir(parents=True, exist_ok=True)
    print(f"[watch] ingest={ingest_p}  out={out_p}  poll={poll_s}s")
    seen: set[Path] = set()
    while True:
        for f in sorted(ingest_p.iterdir()):
            if f.suffix.lower() not in MEDIA_EXT or f in seen:
                continue
            if already_done(f, out_p):
                seen.add(f)
                continue
            print(f"[watch] new file: {f.name} — waiting for stable size ...")
            if stable_size(f):
                try:
                    run(str(f), str(out_p), layout,
                        AudioConfig(), VideoConfig(), FusionConfig(),
                        quiet=quiet)
                    seen.add(f)
                except Exception as exc:
                    print(f"[watch] FAILED {f.name}: {exc}")
                    seen.add(f)  # don't loop on a broken file
        time.sleep(poll_s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ingest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--face", type=str, default=None, help="x,y,w,h fractions")
    ap.add_argument("--movie", type=str, default=None, help="x,y,w,h fractions")
    ap.add_argument("--poll", type=float, default=15.0)
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    layout = Layout(
        movie=tuple(float(x) for x in args.movie.split(",")) if args.movie else Layout.movie,
        face=tuple(float(x) for x in args.face.split(",")) if args.face else Layout.face,
    )
    watch(args.ingest, args.out, layout, args.poll, args.quiet)


if __name__ == "__main__":
    main()
