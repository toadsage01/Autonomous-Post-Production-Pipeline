#!/usr/bin/env python3
"""demo/make_synthetic.py - generate a realistic two-editor capture dataset.

Creates data/ for two demo editors so the whole pipeline can be exercised on
any machine (no Windows, no Premiere, no ActivityWatch required):

  E001 "Arjun"  - audio-first, marker-driven, deep-focus editor
  E002 "Meera"  - asset-heavy researcher, fragmented attention

Spans are filled with 60-second heartbeat samples exactly like the real
watchtower.py loop, so session durations come out realistic.

Then run:
  python merge_sessions.py --editor E001 --sheet ../Editor_Tracker.xlsx --write-back
  python style_card.py   --editor E001 --sheet ../Editor_Tracker.xlsx
  (same for E002)
"""
import datetime as dt
import glob
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def ts(day, hh, mm, ss=0):
    return dt.datetime.combine(day, dt.time(hh, mm, ss)).timestamp()


def iso(day, hh, mm, ss=0):
    return dt.datetime.combine(day, dt.time(hh, mm, ss)).isoformat(timespec="seconds")


class Capture:
    def __init__(self, data_root, editor, day):
        self.dir = os.path.join(data_root, editor)
        self.day = day
        os.makedirs(os.path.join(self.dir, "watchtower"), exist_ok=True)
        os.makedirs(os.path.join(self.dir, "premiere"), exist_ok=True)
        self.w_path = os.path.join(self.dir, "watchtower", day.isoformat() + ".jsonl")
        self.p_path = os.path.join(self.dir, "premiere", day.isoformat() + ".jsonl")

    def fill(self, h1, m1, h2, m2, app, title):
        """Heartbeat samples every 60s, like the real watchtower loop."""
        t = dt.datetime.combine(self.day, dt.time(h1, m1))
        end = dt.datetime.combine(self.day, dt.time(h2, m2))
        with open(self.w_path, "a", encoding="utf-8") as fh:
            while t < end:
                rec = {"ts": t.timestamp(), "iso": t.isoformat(timespec="seconds"),
                       "src": "watchtower", "app": app, "title": title}
                fh.write(json.dumps(rec) + "\n")
                t += dt.timedelta(seconds=60)

    def probe(self, hh, mm, seq, dur, markers, m_add, clips, cuts, trims):
        rec = {"ts": ts(self.day, hh, mm), "iso": iso(self.day, hh, mm),
               "src": "premiere", "sequence": seq, "duration_s": dur,
               "markers": markers, "markers_added": m_add, "markers_removed": 0,
               "clips": clips, "cuts": cuts, "uncuts": 0, "trims": trims,
               "vtracks": 3, "atracks": 4,
               "clip_sample": [{"n": "A001_C012", "s": 0.0, "e": 12.4}]}
        with open(self.p_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")


def build(c, spans, probes, gap_note=None):
    for (h1, m1, h2, m2, app, title) in spans:
        c.fill(h1, m1, h2, m2, app, title)
    for p in probes:
        c.probe(*p)


def arjun_day1(c):
    P = "EP12_REACTION_raw_v2 - Sequence 01 - Adobe Premiere Pro"
    spans = [
        (9, 2, 9, 41, "adobe premiere pro", P),
        (9, 41, 9, 44, "chrome", "city timelapse 4k footage - Storyblocks - Google Chrome"),
        (9, 44, 9, 47, "chrome", "cinematic b-roll pack - MotionArray - Google Chrome"),
        (9, 47, 10, 32, "adobe premiere pro", P),
        (10, 32, 10, 36, "chrome", "emotional cinematic music - Artlist - Google Chrome"),
        (10, 36, 10, 48, "adobe premiere pro", P),
        (10, 48, 10, 50, "whatsapp", "WhatsApp"),
        (10, 50, 11, 47, "adobe premiere pro", P),
        (11, 47, 11, 52, "chrome", "frame.io - Client A review"),
        (13, 10, 14, 2, "adobe premiere pro", P),
        (14, 2, 14, 6, "chrome", "how to remove silence in premiere - Wikipedia - Google Chrome"),
        (14, 6, 15, 12, "adobe premiere pro", P),
        (15, 12, 15, 35, "adobe media encoder", "H264_YouTube_1080p - Adobe Media Encoder"),
        (16, 5, 16, 22, "chrome", "youtube trending react clips - YouTube - Google Chrome"),
        (16, 22, 16, 55, "adobe premiere pro", P),
        (16, 55, 17, 5, "slack", "#client-a - Slack"),
        (17, 5, 17, 15, "adobe premiere pro", P),
    ]
    probes = [
        (9, 20, "EP12_REACTION_raw_v2", 14250, 3, 3, 8, 8, 0),
        (10, 5, "EP12_REACTION_raw_v2", 14250, 7, 4, 17, 9, 1),
        (11, 10, "EP12_REACTION_raw_v2", 14250, 11, 4, 26, 9, 0),
        (11, 40, "EP12_REACTION_raw_v2", 14250, 14, 3, 34, 8, 2),
        (13, 30, "EP12_REACTION_raw_v2", 14250, 16, 2, 40, 6, 0),
        (14, 45, "EP12_REACTION_raw_v2", 14250, 18, 2, 52, 12, 1),
    ]
    build(c, spans, probes)


def arjun_day2(c):
    P = "EP13_REACTION_raw_v2 - Sequence 01 - Adobe Premiere Pro"
    spans = [
        (10, 0, 10, 51, "adobe premiere pro", P),
        (10, 51, 10, 55, "chrome", "neon overlay pack free - MotionArray - Google Chrome"),
        (10, 55, 12, 20, "adobe premiere pro", P),
        (12, 20, 12, 35, "adobe media encoder", "H264_YouTube_1080p - Adobe Media Encoder"),
    ]
    probes = [
        (10, 25, "EP13_REACTION_raw_v2", 13100, 4, 4, 12, 12, 0),
        (11, 30, "EP13_REACTION_raw_v2", 13100, 9, 5, 24, 12, 1),
    ]
    build(c, spans, probes)


def meera_day1(c):
    P = "FIT_EP05_vertical - Sequence 02 - Adobe Premiere Pro"
    spans = [
        (9, 30, 10, 2, "adobe premiere pro", P),
        (10, 2, 10, 6, "chrome", "gym b-roll vertical - Pixabay - Google Chrome"),
        (10, 6, 10, 9, "chrome", "energetic workout music - Epidemic Sound - Google Chrome"),
        (10, 9, 10, 12, "whatsapp", "WhatsApp"),
        (10, 12, 10, 20, "adobe premiere pro", P),
        (10, 20, 10, 26, "chrome", "free stock fitness clips - Pexels - Google Chrome"),
        (10, 26, 10, 33, "chatgpt", "hook scripts for fitness shorts - ChatGPT"),
        (10, 33, 11, 5, "adobe premiere pro", P),
        (11, 5, 11, 15, "chrome", "Re: EP05 feedback - Gmail"),
        (11, 15, 11, 30, "adobe premiere pro", P),
        (14, 0, 14, 10, "chrome", "vertical captions style premiere - YouTube - Google Chrome"),
        (14, 10, 14, 40, "adobe premiere pro", P),
        (14, 40, 14, 47, "chrome", "trending audio fitness - Epidemic Sound - Google Chrome"),
        (14, 47, 14, 53, "slack", "#client-b - Slack"),
        (14, 53, 15, 45, "adobe premiere pro", P),
        (15, 45, 16, 0, "adobe media encoder", "Reels_1080x1920 - Adobe Media Encoder"),
    ]
    probes = [
        (9, 50, "FIT_EP05_vertical", 980, 2, 2, 6, 6, 0),
        (11, 5, "FIT_EP05_vertical", 980, 4, 2, 19, 13, 0),
    ]
    build(c, spans, probes)


def meera_day2(c):
    P = "FIT_EP06_vertical - Sequence 02 - Adobe Premiere Pro"
    spans = [
        (10, 15, 10, 24, "chrome", "gym motivation b-roll - Pexels - Google Chrome"),
        (10, 24, 11, 5, "adobe premiere pro", P),
        (11, 5, 11, 18, "canva", "thumbnail EP06 - Canva"),
        (11, 18, 12, 5, "adobe premiere pro", P),
        (12, 5, 12, 15, "chrome", "frame.io - Client B review"),
    ]
    probes = [
        (10, 50, "FIT_EP06_vertical", 1120, 1, 1, 9, 9, 0),
    ]
    build(c, spans, probes)


def main():
    data_root = os.path.join(ROOT, "data")
    today = dt.date.today()
    yesterday = today - dt.timedelta(days=1)

    arjun_day1(Capture(data_root, "E001", yesterday))
    arjun_day2(Capture(data_root, "E001", today))
    meera_day1(Capture(data_root, "E002", yesterday))
    meera_day2(Capture(data_root, "E002", today))

    n = len(glob.glob(os.path.join(data_root, "*", "*", "*.jsonl")))
    print("make_synthetic: wrote %d capture files under %s" % (n, data_root))
    print("next: python merge_sessions.py --editor E001 --sheet <tracker.xlsx> --write-back")


if __name__ == "__main__":
    main()
