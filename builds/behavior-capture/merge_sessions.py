#!/usr/bin/env python3
"""merge_sessions.py - fuse capture streams into per-editor sessions + metrics.

Inputs (under data/<EDITOR>/):
  watchtower/*.jsonl     foreground app + window title events
  activitywatch/*.jsonl  same schema, may include real URLs (aw_fetch.py)
  premiere/*.jsonl       timeline snapshots from premiere_probe.jsx

Registry (who is this editor, do we have consent, which clients):
  --sheet Editor_Tracker.xlsx   (preferred; "Editor Registry" sheet)
  --config config.json          (fallback)

Outputs (under data/<EDITOR>/sessions/):
  sessions.jsonl      one line per session, all metrics
  events_merged.jsonl unified event stream for the period (future training data)

Optional: --write-back appends one row per session to the "Session Log" sheet
of the tracker workbook, so your per-editor sheet fills itself.

Usage:
  python merge_sessions.py --editor E001 --sheet ../Editor_Tracker.xlsx --write-back
  python merge_sessions.py --editor E001 --date 2026-11-01 --dry-run
"""
import argparse
import datetime as dt
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


# ----------------------------------------------------------------- registry
def load_registry(args):
    """Return {editor_id: {...}} plus 'source'. Sheet wins over config."""
    reg = {}
    if args.sheet and os.path.exists(args.sheet):
        try:
            from openpyxl import load_workbook
            wb = load_workbook(args.sheet, read_only=True, data_only=True)
            ws = wb["Editor Registry"]
            rows = ws.iter_rows(values_only=True)
            headers = None
            for r in rows:
                # header row = the one that literally says "Editor ID"
                if r and any(str(c or "").strip() == "Editor ID" for c in r):
                    headers = [str(h or "").strip() for h in r]
                    break
            if headers is None:
                raise LookupError("no header row containing 'Editor ID'")
            idx = {h: i for i, h in enumerate(headers)}
            for r in rows:
                if not r or not r[idx.get("Editor ID", 0)]:
                    continue
                def g(col, default=""):
                    i = idx.get(col)
                    return (r[i] if i is not None and i < len(r) and r[i] is not None else default)
                clients = [c.strip() for c in str(g("Clients")).split(",") if c.strip()]
                tags = [c.strip() for c in str(g("Style tags")).split(",") if c.strip()]
                consent = str(g("Consented (Y/N)", "")).strip().lower()
                reg[str(g("Editor ID")).strip()] = {
                    "name": str(g("Name")), "workstation": str(g("Workstation")),
                    "clients": clients or [str(g("Clients"))], "nle": str(g("NLE")),
                    "style_tags": tags, "consented": consent in ("y", "yes", "true", "1"),
                    "notes": str(g("Notes")),
                }
            wb.close()
            return reg, "sheet"
        except Exception as exc:
            print("warn: could not read sheet (%s); falling back to config" % exc, file=sys.stderr)
    with open(args.config, encoding="utf-8") as fh:
        cfg = json.load(fh)
    for e in cfg.get("editors", []):
        consent = e.get("consented")
        reg[e["id"]] = {
            "name": e.get("name", ""), "workstation": e.get("workstation", ""),
            "clients": e.get("clients", []), "nle": e.get("nle", ""),
            "style_tags": e.get("style_tags", []),
            "consented": consent in (True, "yes", "y", "true", 1) if not isinstance(consent, bool) else consent,
            "notes": e.get("notes", ""),
        }
    return reg, "config"


# ----------------------------------------------------------------- events
def load_events(editor_dir):
    events = []
    for sub in ("watchtower", "activitywatch", "premiere"):
        for path in sorted(glob.glob(os.path.join(editor_dir, sub, "*.jsonl"))):
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        ev = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if not isinstance(ev.get("ts"), (int, float)):
                        continue
                    events.append(ev)
    events.sort(key=lambda e: e["ts"])
    return events


def in_period(ev, d_from, d_to):
    day = dt.date.fromtimestamp(ev["ts"])
    return (d_from is None or day >= d_from) and (d_to is None or day <= d_to)


# ----------------------------------------------------------------- classes
def load_classes(config_path):
    with open(config_path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    return cfg


# desktop apps that count as collaboration/communication even outside a browser
COMMS_APPS = {"whatsapp", "slack", "teams", "discord", "mail", "outlook",
              "telegram", "skype", "zoom", "frame.io"}
TOOLS_APPS = {"chatgpt", "claude", "canva", "midjourney", "figma", "capcut", "runway"}


def is_nle(app, cfg):
    a = (app or "").lower()
    return any(k in a for k in cfg.get("nle_apps", []))


def is_browser(ev, cfg):
    if ev.get("url"):
        return True
    a = (ev.get("app") or "").lower()
    return any(k in a for k in cfg.get("browser_apps", []))


def browser_class(title, cfg):
    """Classify a browser title into asset_search / tools / comms / other."""
    t = (title or "").lower()
    for cls, keys in cfg.get("site_classes", {}).items():
        for k in keys:
            if k in t:
                return cls, k
    return "other_browsing", None


def asset_query(title, cfg):
    """For an asset-site tab, the page title is usually the search query."""
    t = title or ""
    low = t.lower()
    for k in cfg.get("site_classes", {}).get("asset_search", []):
        i = low.find(k)
        if i > 0:
            query = t[:i].strip(" -–")
            return query if 3 <= len(query) <= 120 else None
    return None


# ----------------------------------------------------------------- sessions
def sessionize(events, gap_min):
    sessions, cur = [], []
    gap = gap_min * 60
    for ev in events:
        if cur and (ev["ts"] - cur[-1]["ts"]) > gap:
            sessions.append(cur)
            cur = []
        cur.append(ev)
    if cur:
        sessions.append(cur)
    return sessions


def cap_dwell(a, b, cap):
    d = b - a
    return d if 0 < d < cap else (cap if d >= cap else 0)


def build_session(evts, editor_id, cfg, registry, args):
    gap_cap = cfg["settings"].get("dwell_cap_seconds", 130)
    t0, t1 = evts[0]["ts"], evts[-1]["ts"]

    app_sec, nle_sec, premiere_sec = {}, 0.0, 0.0
    browser_sec = {"asset_search": 0.0, "tools": 0.0, "comms": 0.0, "other_browsing": 0.0}
    asset_keys, queries = set(), []
    switches = 0
    last_app = None

    for i, ev in enumerate(evts):
        nxt = evts[i + 1]["ts"] if i + 1 < len(evts) else ev["ts"] + 10
        if ev.get("src") == "premiere":
            continue  # snapshots carry no dwell
        dwell = cap_dwell(ev["ts"], nxt, gap_cap)
        app = (ev.get("app") or "unknown").lower()
        title = ev.get("title") or ""
        if is_nle(app, cfg):
            nle_sec += dwell
            app_sec[app] = app_sec.get(app, 0) + dwell
            if "premiere" in app:
                premiere_sec += dwell
        elif is_browser(ev, cfg):
            # URL (ActivityWatch web watcher) beats the tab title for classification
            basis = title_from_url(ev, cfg) if ev.get("url") else title
            cls, key = browser_class(basis, cfg)
            browser_sec[cls] = browser_sec.get(cls, 0) + dwell
            app_sec["browser/" + cls] = app_sec.get("browser/" + cls, 0) + dwell
            if cls == "asset_search" and key:
                asset_keys.add(key)
                q = asset_query(basis, cfg)
                if q:
                    queries.append(q)
        elif app in COMMS_APPS or any(k in app for k in COMMS_APPS):
            browser_sec["comms"] = browser_sec.get("comms", 0) + dwell
            app_sec["comms/" + app] = app_sec.get("comms/" + app, 0) + dwell
        elif app in TOOLS_APPS or any(k in app for k in TOOLS_APPS):
            browser_sec["tools"] = browser_sec.get("tools", 0) + dwell
            app_sec["tools/" + app] = app_sec.get("tools/" + app, 0) + dwell
        else:
            app_sec[app] = app_sec.get(app, 0) + dwell
        if last_app is not None and app != last_app:
            switches += 1
        last_app = app

    # premiere probe aggregates
    markers = cuts = trims = uncuts = 0
    seq_name, seq_dur = "", 0.0
    probe_lines = 0
    for ev in evts:
        if ev.get("src") == "premiere" and ev.get("sequence"):
            probe_lines += 1
            markers += max(0, ev.get("markers_added", 0))
            cuts += max(0, ev.get("cuts", 0))
            trims += max(0, ev.get("trims", 0))
            uncuts += max(0, ev.get("uncuts", 0))
            seq_name, seq_dur = ev.get("sequence", ""), ev.get("duration_s", 0)

    total = sum(app_sec.values())
    minutes = total / 60
    switches_hr = (switches * 3600 / total) if total > 300 else 0.0

    info = registry.get(editor_id, {})
    client = args.client or (info.get("clients") or [""])[0]
    project = args.project or seq_name
    day = dt.date.fromtimestamp(t0).isoformat()
    start = dt.datetime.fromtimestamp(t0).isoformat(timespec="minutes")

    sess = {
        "editor": editor_id, "name": info.get("name", ""), "date": day, "start": start,
        "client": client, "project": project,
        "minutes": round(minutes, 1),
        "nle_min": round(nle_sec / 60, 1),
        "premiere_min": round(premiere_sec / 60, 1),
        "browser_min": {k: round(v / 60, 1) for k, v in browser_sec.items()},
        "asset_min": round(browser_sec["asset_search"] / 60, 1),
        "tools_min": round(browser_sec["tools"] / 60, 1),
        "comms_min": round(browser_sec["comms"] / 60, 1),
        "switches": switches, "switches_per_hour": round(switches_hr, 1),
        "top_apps": sorted(((k, round(v / 60, 1)) for k, v in app_sec.items()),
                            key=lambda kv: -kv[1])[:8],
        "asset_sites": sorted(asset_keys), "asset_queries": queries[:20],
        "markers_added": markers, "cuts": cuts, "trims": trims, "uncuts": uncuts,
        "sequence": seq_name, "sequence_duration_s": seq_dur,
        "probe_snapshots": probe_lines,
        "source": "auto",
    }
    return sess


def title_from_url(ev, cfg):
    url = (ev.get("url") or "").lower()
    for k in cfg.get("site_classes", {}).get("asset_search", []):
        if k.split(".")[0] in url:
            return ev.get("title") or ""
    for cls, keys in cfg.get("site_classes", {}).items():
        for k in keys:
            if k.split(".")[0] in url:
                return ev.get("title") or ""
    return ev.get("title") or ""


# ----------------------------------------------------------------- output
SESSION_LOG_HEADERS = [
    "Date", "Editor ID", "Editor Name", "Client", "Project / Sequence",
    "Session (min)", "Premiere (min)", "NLE total (min)", "Browser (min)",
    "Assets (min)", "Tools (min)", "Comms (min)", "Switches/hr",
    "Markers added", "Cuts made", "Trims", "Est. assets found", "Source", "Notes",
]


def write_back(sheet_path, sessions):
    from openpyxl import load_workbook
    wb = load_workbook(sheet_path)
    ws = wb["Session Log"]
    header_row = None
    for r in ws.iter_rows(values_only=True):
        if r and any(str(c or "").strip() == "Editor ID" for c in r):
            header_row = r
            break
    if header_row is None:
        raise LookupError("Session Log: no header row containing 'Editor ID'")
    idx = {str(h or "").strip(): i + 1 for i, h in enumerate(header_row)}
    row = ws.max_row + 1
    NUM_FMT = {"Session (min)": "0.0", "Premiere (min)": "0.0", "NLE total (min)": "0.0",
               "Browser (min)": "0.0", "Assets (min)": "0.0", "Tools (min)": "0.0",
               "Comms (min)": "0.0", "Switches/hr": "0.0"}
    for s in sessions:
        vals = {
            "Date": s["date"], "Editor ID": s["editor"], "Editor Name": s["name"],
            "Client": s["client"], "Project / Sequence": s["project"],
            "Session (min)": s["minutes"], "Premiere (min)": s["premiere_min"],
            "NLE total (min)": s["nle_min"],
            "Browser (min)": round(sum(s["browser_min"].values()), 1),
            "Assets (min)": s["asset_min"], "Tools (min)": s["tools_min"],
            "Comms (min)": s["comms_min"], "Switches/hr": s["switches_per_hour"],
            "Markers added": s["markers_added"], "Cuts made": s["cuts"],
            "Trims": s["trims"], "Est. assets found": len(s["asset_sites"]),
            "Source": "auto", "Notes": "",
        }
        for h, v in vals.items():
            c = idx.get(h)
            if not c:
                continue
            cell = ws.cell(row=row, column=c, value=v)
            if h in NUM_FMT and isinstance(v, (int, float)):
                cell.number_format = NUM_FMT[h]
        row += 1
    wb.save(sheet_path)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--editor", required=True)
    ap.add_argument("--data-root", default="data")
    ap.add_argument("--config", default=os.path.join(HERE, "config.json"))
    ap.add_argument("--sheet", default=None, help="path to Editor_Tracker.xlsx")
    ap.add_argument("--client", default=None, help="override client for this run")
    ap.add_argument("--project", default=None, help="override project name")
    ap.add_argument("--date", default=None, help="only this day (YYYY-MM-DD)")
    ap.add_argument("--from", dest="d_from", default=None)
    ap.add_argument("--to", dest="d_to", default=None)
    ap.add_argument("--write-back", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    registry, reg_src = load_registry(args)
    info = registry.get(args.editor)
    if info is None:
        print("error: editor %s not found in registry (%s)" % (args.editor, reg_src), file=sys.stderr)
        return 1
    if not info.get("consented"):
        print("error: %s has no consent on record - refusing to process captures." % args.editor, file=sys.stderr)
        print("fix: set Consented (Y/N) to Y in Editor Registry (with date in Notes).", file=sys.stderr)
        return 1

    cfg = load_classes(args.config)
    editor_dir = os.path.join(args.data_root, args.editor)
    if not os.path.isdir(editor_dir):
        print("error: no capture data at %s" % editor_dir, file=sys.stderr)
        return 1

    events = [e for e in load_events(editor_dir)
              if in_period(e, _day(args.d_from or args.date), _day(args.d_to or args.date))]
    if not events:
        print("no events in period - nothing to do.")
        return 0

    raw_sessions = sessionize(events, cfg["settings"].get("session_gap_minutes", 20))
    sessions = [build_session(s, args.editor, cfg, registry, args) for s in raw_sessions]

    out_dir = os.path.join(editor_dir, "sessions")
    os.makedirs(out_dir, exist_ok=True)

    # append sessions.jsonl without duplicating by (editor,start)
    seen = set()
    sess_path = os.path.join(out_dir, "sessions.jsonl")
    if os.path.exists(sess_path):
        with open(sess_path, encoding="utf-8") as fh:
            for line in fh:
                try:
                    old = json.loads(line)
                    seen.add((old.get("editor"), old.get("start")))
                except json.JSONDecodeError:
                    pass
    new = [s for s in sessions if (s["editor"], s["start"]) not in seen]
    if not args.dry_run:
        with open(sess_path, "a", encoding="utf-8") as fh:
            for s in new:
                fh.write(json.dumps(s, ensure_ascii=False) + "\n")
        with open(os.path.join(out_dir, "events_merged.jsonl"), "w", encoding="utf-8") as fh:
            for e in events:
                fh.write(json.dumps(e, ensure_ascii=False) + "\n")
        if args.write_back and args.sheet:
            write_back(args.sheet, new)

    # console summary
    print("editor %s (%s) - %d session(s), %s source=%s" %
          (args.editor, info.get("name", ""), len(sessions),
           dt.date.fromtimestamp(events[0]["ts"]).isoformat(), reg_src))
    print("%-12s %-6s %7s %8s %8s %8s %6s %6s %6s" %
          ("date", "start", "min", "nle_min", "asset", "comms", "sw/hr", "marks", "cuts"))
    for s in sessions:
        print("%-12s %-6s %7.1f %8.1f %8.1f %8.1f %6.1f %6d %6d" %
              (s["date"], s["start"][11:16], s["minutes"], s["nle_min"],
               s["asset_min"], s["comms_min"], s["switches_per_hour"],
               s["markers_added"], s["cuts"]))
    print("wrote %d new session record(s)%s" % (len(new), " + sheet rows" if (args.write_back and args.sheet) else ""))
    return 0


def _day(s):
    if not s:
        return None
    return dt.date.fromisoformat(s) if s != "today" else dt.date.today()


if __name__ == "__main__":
    sys.exit(main())
