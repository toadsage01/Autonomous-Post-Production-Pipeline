#!/usr/bin/env python3
"""aw_fetch.py - pull events from a local ActivityWatch server into the pipeline.

ActivityWatch (https://activitywatch.net, open source) is the recommended
upgrade over watchtower.py alone: its browser extensions capture real URLs
per tab, which window titles cannot give. This adapter speaks to the local
server only (default http://localhost:5600) and normalizes both bucket types:

  currentwindow buckets -> {"app", "title"}
  web tab buckets       -> {"app": "browser", "title", "url"}

Output: data/<EDITOR>/activitywatch/YYYY-MM-DD.jsonl (same schema as watchtower,
so merge_sessions.py treats them identically).

Usage:
    python aw_fetch.py --editor E001 --date 2026-11-01
    python aw_fetch.py --editor E001 --date today
"""
import argparse
import datetime as dt
import json
import pathlib
import sys
import urllib.request

API = "http://localhost:5600"


def _get(url, timeout=5):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def fetch_day(day):
    start = dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc).timestamp()
    end = start + 86400
    buckets = _get(API + "/api/0/buckets")
    events = []
    for bid, meta in buckets.items():
        btype = meta.get("type", "")
        if btype not in ("currentwindow", "web.tab.current", "aw-watcher-window", "aw-watcher-web"):
            continue
        url = "%s/api/0/buckets/%s/events?start=%f&end=%f" % (API, bid, start, end)
        try:
            for ev in _get(url):
                data = ev.get("data", {})
                if btype.startswith("web") or "web" in btype:
                    events.append({"src": "activitywatch", "ts": ev["timestamp"],
                                   "app": "browser", "title": data.get("title", ""),
                                   "url": data.get("url", "")})
                else:
                    events.append({"src": "activitywatch", "ts": ev["timestamp"],
                                   "app": (data.get("app") or "unknown").lower(),
                                   "title": data.get("title", "")})
        except Exception as exc:
            print("warn: bucket %s skipped (%s)" % (bid, exc), file=sys.stderr)
    events.sort(key=lambda e: e["ts"])
    return events


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--editor", required=True)
    ap.add_argument("--date", default="today", help="YYYY-MM-DD or 'today'")
    ap.add_argument("--data-root", default="data")
    args = ap.parse_args()

    day = dt.date.today() if args.date == "today" else dt.date.fromisoformat(args.date)
    try:
        events = fetch_day(day)
    except Exception as exc:
        print("error: cannot reach ActivityWatch at %s (%s)" % (API, exc), file=sys.stderr)
        print("is the server running? install: https://activitywatch.net/downloads", file=sys.stderr)
        return 1

    root = pathlib.Path(args.data_root) / args.editor / "activitywatch"
    root.mkdir(parents=True, exist_ok=True)
    out = root / (day.strftime("%Y-%m-%d") + ".jsonl")
    with open(out, "w", encoding="utf-8") as fh:
        for e in events:
            e["iso"] = dt.datetime.fromtimestamp(e["ts"], dt.timezone.utc).astimezone().isoformat(timespec="seconds")
            fh.write(json.dumps(e, ensure_ascii=False) + "\n")
    print("aw_fetch: %d events -> %s" % (len(events), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
