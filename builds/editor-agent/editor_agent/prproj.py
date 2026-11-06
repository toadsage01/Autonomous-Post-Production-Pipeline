"""Read an editor's Premiere project (.prproj) and recover what they did.

A .prproj is gzip-compressed XML of linked objects:
Sequence -> TrackGroup -> Track -> ClipTrackItem -> SubClip -> Clip -> Source -> Media.
Times are in ticks (254016000000 per second).

  python -m editor_agent.prproj S3_EP7.prproj --out data/S3E7 [--sequence NAME] [--track Audio0] [--xml]

Writes <stem>_groundtruth.json (removed ranges of the main source, readable by
editor_agent.run / score) and <stem>_profile.json (how the edit was built).
"""
from __future__ import annotations

import argparse
import collections
import gzip
import itertools
import json
import statistics as st
import xml.etree.ElementTree as ET
from pathlib import Path

from .groundtruth import complement
from .score import geometry_ceiling

TICKS = 254016000000


def load_xml(path: str) -> bytes:
    raw = Path(path).read_bytes()
    return gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw


def extract(xml: bytes) -> dict:
    root = ET.fromstring(xml)
    ids = {e.get("ObjectID"): e for e in root if e.get("ObjectID")}
    uids = {e.get("ObjectUID"): e for e in root if e.get("ObjectUID")}

    def ref(el):
        if el is None:
            return None
        return ids.get(el.get("ObjectRef")) if el.get("ObjectRef") else uids.get(el.get("ObjectURef"))

    def sec(el, path, default=0.0):
        v = el.findtext(path) if el is not None else None
        return round(int(v) / TICKS, 4) if v else default

    media = {}
    for m in root.iter("Media"):
        if m.get("ObjectUID"):
            vs = ref(m.find("VideoStream"))
            fr = vs.findtext("FrameRate") if vs is not None else None
            media[m.get("ObjectUID")] = {
                "title": m.findtext("Title"),
                "duration_s": sec(vs, "Duration", None),
                "fps": round(TICKS / int(fr), 3) if fr else None,
                "frame": vs.findtext("FrameRect") if vs is not None else None,
            }

    def source_of(clip):
        src = ref(clip.find("Clip/Source")) if clip is not None else None
        if src is None:
            return None, None
        m = src.find(".//MediaSource/Media")
        if m is not None:
            return "media", (media.get(m.get("ObjectURef")) or {}).get("title")
        s = ref(src.find(".//SequenceSource/Sequence"))
        return ("sequence", s.findtext("Name")) if s is not None else (src.tag, None)

    def effects_of(item):
        comps = ref(item.find(".//ComponentOwner/Components"))
        out = []
        for c in comps.iter("Component") if comps is not None else []:
            comp = ref(c)
            if comp is not None:
                out.append(comp.findtext(".//DisplayName") or comp.findtext(".//MatchName") or comp.tag)
        return out

    sequences = []
    for seq in root.iter("Sequence"):
        if not seq.get("ObjectUID"):
            continue
        tracks = []
        for tg in seq.iter("TrackGroup"):
            grp = ref(tg.find("Second"))
            if grp is None:
                continue
            kind = grp.tag.replace("TrackGroup", "")
            for ti, t in enumerate(grp.iter("Track")):
                track = ref(t)
                items = []
                for it in track.iter("TrackItem") if track is not None else []:
                    item = ref(it)
                    if item is None or "ClipTrackItem" not in item.tag:
                        continue
                    sub = ref(item.find("ClipTrackItem/SubClip"))
                    clip = ref(sub.find("Clip")) if sub is not None else None
                    kind_src, src = source_of(clip)
                    items.append({"start": sec(item, ".//TrackItem/Start"), "end": sec(item, ".//TrackItem/End"),
                                  "in": sec(clip, "Clip/InPoint"), "out": sec(clip, "Clip/OutPoint"),
                                  "src_kind": kind_src, "src": src, "effects": effects_of(item)})
                tracks.append({"name": f"{kind}{ti}", "kind": kind, "items": sorted(items, key=lambda x: x["start"])})
        sequences.append({"name": seq.findtext("Name"), "tracks": tracks})
    return {"media": list(media.values()), "sequences": sequences}


def _merge(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1] + 1e-3:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _dist(x):
    if len(x) < 2:
        return {"n": len(x)}
    q = st.quantiles(x, n=10)
    return {"n": len(x), "min": round(min(x), 2), "p10": round(q[0], 2), "median": round(st.median(x), 2),
            "p90": round(q[8], 2), "max": round(max(x), 2)}


def profile(data: dict, sequence: str | None = None, track: str | None = None) -> dict:
    seqs = data["sequences"]
    fin = next(s for s in seqs if s["name"] == sequence) if sequence else \
        max(seqs, key=lambda s: sum(len(t["items"]) for t in s["tracks"]))
    tracks = {t["name"]: t for t in fin["tracks"] if t["items"]}

    def cover(t):
        return sum(i["end"] - i["start"] for i in t["items"])

    main = tracks[track] if track else max((t for t in tracks.values() if t["kind"] == "Audio"), key=cover)
    src = collections.Counter(i["src"] for i in main["items"]).most_common(1)[0][0]
    raw = next(m["duration_s"] for m in data["media"] if m["title"] == src)
    items = [i for i in main["items"] if i["src"] == src]
    kept = _merge([(i["in"], i["out"]) for i in items])
    removed = complement([tuple(k) for k in kept], raw)
    gaps = [b - a for a, b in removed]
    switches = sum(1 for a, b in itertools.pairwise(items) if abs(b["in"] - a["out"]) < 1e-3)
    bands = [(0, 0.5), (0.5, 1), (1, 3), (3, 10), (10, 30), (30, 120), (120, float("inf"))]
    out_min = cover(main) / 60
    return {
        "sequence": fin["name"], "main_track": main["name"], "main_source": src,
        "raw_s": round(raw, 2), "output_s": round(cover(main), 2),
        "kept_ranges": len(kept), "removed_s": round(sum(gaps), 2), "removed_share": round(sum(gaps) / raw, 4),
        "removed_gaps": len(removed), "gap_length_s": _dist(gaps), "kept_length_s": _dist([b - a for a, b in kept]),
        "gap_bands": [{"band_s": f"{lo}-{hi}", "gaps": sum(lo <= g < hi for g in gaps),
                       "share_of_removed": round(sum(g for g in gaps if lo <= g < hi) / sum(gaps), 3)}
                      for lo, hi in bands],
        "cuts_without_removal": switches, "cuts_per_output_min": round(len(items) / out_min, 1),
        "chronological": all(a["in"] <= b["in"] for a, b in itertools.pairwise(items)),
        "tracks": [{"track": t["name"], "clips": len(t["items"]), "cover_min": round(cover(t) / 60, 2),
                    "sources": dict(collections.Counter(f"{i['src_kind']}:{i['src']}" for i in t["items"])),
                    "effects": dict(collections.Counter(e for i in t["items"] for e in i["effects"]).most_common(5))}
                   for t in tracks.values()],
        "other_sequences": [s["name"] for s in seqs if s is not fin],
        "recall_ceiling": geometry_ceiling(removed),
        "removed": [[round(a, 3), round(b, 3)] for a, b in removed],
    }


def write_groundtruth(prof: dict, path: Path):
    lines = ",\n".join(f"  [{a}, {b}]" for a, b in prof["removed"])
    path.write_text(f'{{"_source": "{prof["sequence"]} / {prof["main_track"]} / {prof["main_source"]}",\n'
                    f' "duration_s": {prof["raw_s"]},\n "trims": [\n{lines}\n]}}\n')


def main(argv=None):
    ap = argparse.ArgumentParser(prog="editor_agent.prproj")
    ap.add_argument("prproj")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sequence", help="final sequence name (default: the one with most clips)")
    ap.add_argument("--track", help="track holding the main source, e.g. Audio0 (default: widest audio track)")
    ap.add_argument("--xml", action="store_true", help="also write the decompressed project XML")
    args = ap.parse_args(argv)
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    stem = Path(args.prproj).stem
    xml = load_xml(args.prproj)
    if args.xml:
        (out / f"{stem}.xml").write_bytes(xml)
    prof = profile(extract(xml), args.sequence, args.track)
    write_groundtruth(prof, out / f"{stem}_groundtruth.json")
    (out / f"{stem}_profile.json").write_text(json.dumps({k: v for k, v in prof.items() if k != "removed"}, indent=1))
    print(json.dumps({k: prof[k] for k in ("sequence", "main_source", "raw_s", "output_s", "removed_gaps",
                                           "removed_share", "cuts_without_removal", "recall_ceiling")}, indent=1))


if __name__ == "__main__":
    main()
