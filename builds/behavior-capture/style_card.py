#!/usr/bin/env python3
"""style_card.py - distill captured sessions into a per-editor Style Card.

The Style Card is a markdown profile of HOW an editor works: cadence, focus
pattern, tool stack, asset-search phrasing, marker/cut behavior. Paste it into
Claude's system prompt (or a Claude Project) so the assistant imitates that
editor. With enough sessions this becomes the ground truth for training data.

Usage:
  python style_card.py --editor E001 --sheet ../Editor_Tracker.xlsx
  python style_card.py --editor E001   (uses config.json registry)
"""
import argparse
import datetime as dt
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from merge_sessions import load_registry  # noqa: E402


def load_sessions(editor_dir):
    path = os.path.join(editor_dir, "sessions", "sessions.jsonl")
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    return out


def aggregate(sessions):
    a = {
        "n": len(sessions), "minutes": sum(s["minutes"] for s in sessions),
        "days": sorted({s["date"] for s in sessions}),
        "premiere_min": sum(s["premiere_min"] for s in sessions),
        "nle_min": sum(s["nle_min"] for s in sessions),
        "asset_min": sum(s["asset_min"] for s in sessions),
        "tools_min": sum(s["tools_min"] for s in sessions),
        "comms_min": sum(s["comms_min"] for s in sessions),
        "switches_hr": [s["switches_per_hour"] for s in sessions],
        "markers": sum(s["markers_added"] for s in sessions),
        "cuts": sum(s["cuts"] for s in sessions),
        "trims": sum(s["trims"] for s in sessions),
        "sites": {}, "queries": [],
        "probe_sessions": sum(1 for s in sessions if s.get("probe_snapshots", 0) > 0),
        "sequences": sorted({s.get("sequence", "") for s in sessions if s.get("sequence")}),
    }
    for s in sessions:
        for site in s.get("asset_sites", []):
            a["sites"][site] = a["sites"].get(site, 0) + 1
        a["queries"].extend(s.get("asset_queries", []))
    if a["n"]:
        a["avg_session"] = a["minutes"] / a["n"]
        a["avg_switches_hr"] = sum(a["switches_hr"]) / len(a["switches_hr"])
        a["markers_per_session"] = a["markers"] / a["n"]
        a["cuts_per_session"] = a["cuts"] / a["n"]
        a["cut_rate"] = (a["cuts"] / a["minutes"]) if a["minutes"] else 0.0
        a["premiere_share"] = (a["premiere_min"] / a["minutes"]) if a["minutes"] else 0.0
        a["asset_per_session"] = a["asset_min"] / a["n"]
        a["comms_per_session"] = a["comms_min"] / a["n"]
    return a


def auto_tags(a):
    tags = []
    if a["n"] == 0:
        return tags
    sw = a["avg_switches_hr"]
    tags.append("deep-focus" if sw < 15 else ("balanced attention" if sw < 30 else "fragmented, high task-switching"))
    if a["premiere_share"] >= 0.55:
        tags.append("NLE-centric (lives in Premiere)")
    if a["asset_per_session"] >= 12:
        tags.append("asset-researcher")
    if a["comms_per_session"] >= 8:
        tags.append("collaboration-heavy")
    if a["markers_per_session"] >= 8:
        tags.append("marker-driven (marks before cutting)")
    if a["cut_rate"] >= 1.2:
        tags.append("fast cutter")
    elif a["cut_rate"] > 0 and a["cut_rate"] < 0.6:
        tags.append("deliberate, low cut count")
    return tags


def directives(a, info):
    """Imperative rules Claude should follow to imitate this editor."""
    d = []
    if a["n"] == 0:
        return d
    if a["cuts_per_session"]:
        d.append("Match the cutting cadence: about %.0f cuts per session (%.2f cuts per working minute). "
                 "When generating a rough cut, target this pace before refining." %
                 (a["cuts_per_session"], a["cut_rate"]))
    if a["markers_per_session"] >= 5:
        d.append("Work marker-first like this editor: place ~%.0f markers per session on dead air / keepers, "
                 "then cut only marked regions." % a["markers_per_session"])
    top_sites = sorted(a["sites"].items(), key=lambda kv: -kv[1])[:4]
    if top_sites:
        d.append("Source stock assets from: %s. " % ", ".join(s for s, _ in top_sites) +
                 "Prefer the same libraries so the look stays consistent with past deliverables.")
    if a["queries"]:
        sample = ["'%s'" % q for q in a["queries"][:5]]
        d.append("Asset search phrasing to imitate: %s. Pattern: subject + quality keyword (4k, cinematic, vertical)." % ", ".join(sample))
    if a["premiere_share"] >= 0.55:
        d.append("Respect the focus pattern: long uninterrupted Premiere blocks (%.0f%% of session time). "
                 "Batch asset lookups into dedicated browsing bursts instead of interleaving." % (a["premiere_share"] * 100))
    d.append("Typical session length is %.0f minutes; size Claude-assisted passes to fit one session." % a["avg_session"])
    if info.get("clients"):
        d.append("Client context: %s. Keep style consistent with this client's past deliverables." % ", ".join(info["clients"]))
    return d


def render(editor_id, info, a, generated_on):
    human_tags = info.get("style_tags", [])
    auto = auto_tags(a)
    lines = []
    lines.append("# Style Card - %s (%s)" % (info.get("name") or editor_id, editor_id))
    lines.append("_Praper Media · generated %s · %d session(s) · %.1f h observed_" %
                 (generated_on, a["n"], a["minutes"] / 60))
    lines.append("")
    lines.append("## Identity & clients")
    lines.append("- Workstation: %s · NLE: %s" % (info.get("workstation", "-"), info.get("nle", "-")))
    lines.append("- Clients: %s" % (", ".join(info.get("clients", [])) or "-"))
    lines.append("- Style tags (human): %s" % (", ".join(human_tags) or "-"))
    lines.append("")
    lines.append("## Volume & cadence")
    if a["n"]:
        lines.append("- %d sessions over %d day(s): %s" % (a["n"], len(a["days"]), ", ".join(a["days"])))
        lines.append("- Average session: %.0f min · total observed: %.1f h" % (a["avg_session"], a["minutes"] / 60))
        lines.append("- Sequences touched: %s" % (", ".join(a["sequences"]) or "-"))
    else:
        lines.append("- No sessions captured yet.")
    lines.append("")
    lines.append("## Flow profile")
    if a["n"]:
        lines.append("- Premiere share: %.0f%% of session time · NLE total: %.0f%%" %
                     (a["premiere_share"] * 100, (a["nle_min"] / a["minutes"]) * 100))
        lines.append("- App switches: %.0f/h (focus quality: see tags below)")
        lines.append("- Time split per session (avg): assets %.0f min · tools %.0f min · comms %.0f min" %
                     (a["asset_per_session"], a["tools_min"] / a["n"], a["comms_per_session"]))
    lines.append("")
    lines.append("## Tool & asset stack")
    if a["sites"]:
        for site, cnt in sorted(a["sites"].items(), key=lambda kv: -kv[1]):
            lines.append("- %s: %d session(s)" % (site, cnt))
    else:
        lines.append("- No asset-site visits classified yet.")
    lines.append("")
    lines.append("## Timeline behavior (Premiere probe)")
    if a["markers"] or a["cuts"]:
        lines.append("- Markers added: %d total (%.1f per session)" % (a["markers"], a["markers_per_session"]))
        lines.append("- Cuts made: %d total (%.1f per session, %.2f/min)" % (a["cuts"], a["cuts_per_session"], a["cut_rate"]))
        lines.append("- Trims: %d · sequence durations: see sessions.jsonl" % a["trims"])
    else:
        lines.append("- No probe data yet (deploy premiere_probe.jsx for cut/marker behavior).")
    lines.append("")
    lines.append("## Working style (auto-derived)")
    lines.append("- " + ("; ".join(auto) if auto else "insufficient data"))
    lines.append("")
    lines.append("## Directives for Claude")
    d = directives(a, info)
    if d:
        for i, rule in enumerate(d, 1):
            lines.append("%d. %s" % (i, rule))
    else:
        lines.append("Insufficient data - capture more sessions first.")
    lines.append("")
    cov = (a["probe_sessions"] / a["n"] * 100) if a["n"] else 0
    lines.append("## Data coverage & confidence")
    lines.append("- Sessions: %d · hours: %.1f · days: %d" % (a["n"], a["minutes"] / 60, len(a["days"])))
    lines.append("- Premiere probe coverage: %.0f%% of sessions" % cov)
    if a["n"] < 5:
        lines.append("- LOW confidence: fewer than 5 sessions. Treat directives as provisional.")
    elif cov < 60:
        lines.append("- MEDIUM confidence: probe coverage below 60%; cadence numbers may be undercounted.")
    else:
        lines.append("- GOOD confidence for flow/tool metrics.")
    lines.append("")
    lines.append("<!-- machine-readable block for pipelines -->")
    lines.append("```yaml")
    lines.append("editor: %s" % editor_id)
    lines.append("name: %s" % (info.get("name") or ""))
    lines.append("clients: [%s]" % ", ".join(info.get("clients", [])))
    lines.append("style_tags: [%s]" % ", ".join(human_tags + auto))
    lines.append("metrics:")
    lines.append("  sessions: %d" % a["n"])
    lines.append("  hours: %.1f" % (a["minutes"] / 60))
    lines.append("  premiere_share: %.2f" % a["premiere_share"])
    lines.append("  cuts_per_session: %.1f" % a["cuts_per_session"])
    lines.append("  markers_per_session: %.1f" % a["markers_per_session"])
    lines.append("  cut_rate_per_min: %.2f" % a["cut_rate"])
    lines.append("  switches_per_hour: %.1f" % a["avg_switches_hr"] if a["n"] else 0)
    lines.append("directives:")
    for rule in d:
        lines.append("  - \"%s\"" % rule.replace('"', "'"))
    lines.append("```")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--editor", required=True)
    ap.add_argument("--data-root", default="data")
    ap.add_argument("--config", default=os.path.join(HERE, "config.json"))
    ap.add_argument("--sheet", default=None)
    args = ap.parse_args()

    registry, src = load_registry(args)
    info = registry.get(args.editor)
    if info is None:
        print("error: editor %s not in registry (%s)" % (args.editor, src), file=sys.stderr)
        return 1

    editor_dir = os.path.join(args.data_root, args.editor)
    sessions = load_sessions(editor_dir)
    a = aggregate(sessions)
    text = render(args.editor, info, a, dt.date.today().isoformat())

    out_dir = os.path.join(editor_dir, "sessions")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "Style_Card_%s.md" % args.editor)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("style card: %s (%d sessions, %.1f h) -> %s" %
          (args.editor, a["n"], a["minutes"] / 60, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
