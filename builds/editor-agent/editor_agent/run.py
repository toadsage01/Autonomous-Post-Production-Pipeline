"""Spike v1 runner: detector alone vs detector + Claude arbitration, scored
against the editor's ground truth.

  python -m editor_agent.run RAW.mp4 --groundtruth editor.xml --out runs/NAME \
      [--style-card card.md] [--review-threshold 0.95] [--no-frames] [--no-agent]
"""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from . import perception
from .groundtruth import load_trims
from .score import score


def main(argv=None) -> dict:
    ap = argparse.ArgumentParser(prog="editor_agent.run")
    ap.add_argument("source")
    ap.add_argument("--groundtruth", help="editor's Premiere FCP7 XML or JSON trims")
    ap.add_argument("--out", default="runs/latest")
    ap.add_argument("--style-card", help="Style Card markdown from builds/behavior-capture")
    ap.add_argument("--review-threshold", type=float, default=0.95)
    ap.add_argument("--no-frames", action="store_true", help="send no video frames to the model")
    ap.add_argument("--no-agent", action="store_true", help="detector only")
    args = ap.parse_args(argv)

    out = Path(args.out)
    fusion = perception.analyze(args.source)
    rows = perception.segment_table(fusion, args.review_threshold)
    report = {"source": Path(args.source).name, "duration_s": fusion.duration,
              "review_threshold": args.review_threshold, "frames_sent": not args.no_frames,
              "segments": rows, "arms": {}}

    gt = load_trims(args.groundtruth, fusion.duration) if args.groundtruth else None
    if gt:
        report["arms"]["detector"] = score(perception.trims_of(fusion), gt[0], gt[1])

    final = fusion
    if not args.no_agent:
        from .agent import arbitrate

        card = Path(args.style_card).read_text() if args.style_card else None
        res = asyncio.run(arbitrate(args.source, rows, style_card=card, frames=not args.no_frames))
        final = perception.apply_decisions(fusion, res["decisions"])
        report["agent"] = {k: res[k] for k in ("decisions", "rejections", "result") if k in res}
        report["agent"]["summary"] = next((e["text"] for e in reversed(res["log"]) if "text" in e), None)
        if gt:
            report["arms"]["detector+agent"] = score(perception.trims_of(final), gt[0], gt[1])

    report["exports"] = perception.export(args.source, final, str(out))
    out.mkdir(parents=True, exist_ok=True)
    (out / "spike_report.json").write_text(json.dumps(report, indent=2, default=str))
    print(json.dumps({"arms": report["arms"], "agent": report.get("agent", {}).get("result")}, indent=2))
    return report


if __name__ == "__main__":
    main()
