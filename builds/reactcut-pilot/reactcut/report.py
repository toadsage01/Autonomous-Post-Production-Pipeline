"""
Tier 4 — Self-contained HTML review report.

The report is what an editor opens FIRST: a signal timeline (speech,
cinema motion, facecam motion, black) plus the proposed segments with
confidence and reasons. No external dependencies; one file, opens in any
browser, can be dropped next to the XMLs on the NAS.
"""

from __future__ import annotations

from pathlib import Path


def _fmt_ts(t: float) -> str:
    h, rem = divmod(int(t), 3600)
    m, s = divmod(rem, 60)
    return f"{h:d}:{m:02d}:{s:02d}"


def generate_report(source_path: str, fusion, out_path: str,
                    thresholds: dict | None = None) -> str:
    ps = fusion.per_second
    dur = fusion.duration
    stats = fusion.stats

    W, H = 1000, 250
    pad_l, pad_r = 90, 10
    plot_w = W - pad_l - pad_r
    t0, t1 = 0.0, max(dur, 1e-6)
    sx = lambda t: pad_l + (t - t0) / (t1 - t0) * plot_w  # noqa: E731

    def band(y, label, color, values, vmax, mode="fill"):
        rects = []
        for t, v in zip(ps["t"], values):
            h = max(0.0, min(1.0, v / vmax)) * 34
            if mode == "binary" and v:
                h, v2 = 34, 1
            elif mode == "binary":
                h = 2
            x = sx(t)
            w = max(2.0, plot_w / max(1, len(values)) - 1)
            rects.append(
                f'<rect x="{x:.1f}" y="{y + 36 - h:.1f}" width="{w:.1f}" '
                f'height="{h:.1f}" fill="{color}" rx="1"/>')
        return (
            f'<text x="{pad_l - 6}" y="{y + 22}" text-anchor="end" '
            f'fill="#8aa0b8" font-size="11">{label}</text>'
            + "".join(rects))

    # action strip
    strip_y = 200
    strip = []
    for seg in fusion.segments:
        x0, x1 = sx(seg.start), sx(seg.end)
        col = "#e05252" if seg.action == "trim" else "#3fae6e"
        op = 0.35 + 0.65 * seg.confidence
        strip.append(
            f'<rect x="{x0:.1f}" y="{strip_y}" width="{max(1.0, x1 - x0):.1f}" '
            f'height="22" fill="{col}" opacity="{op:.2f}" rx="2"/>')
        if x1 - x0 > 26:
            lbl = "TRIM" if seg.action == "trim" else "KEEP"
            strip.append(
                f'<text x="{(x0 + x1) / 2:.1f}" y="{strip_y + 15}" '
                f'text-anchor="middle" fill="#fff" font-size="10" '
                f'font-weight="600">{lbl}</text>')

    # time axis
    axis = []
    step = max(1.0, dur / 20)
    t = 0.0
    while t <= dur + 1e-9:
        x = sx(t)
        axis.append(f'<line x1="{x:.1f}" y1="30" x2="{x:.1f}" y2="228" '
                    f'stroke="#22303f" stroke-width="1"/>')
        axis.append(f'<text x="{x:.1f}" y="244" fill="#8aa0b8" '
                    f'font-size="10" text-anchor="middle">{_fmt_ts(t)}</text>')
        t += step

    svg = f'''<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto;
background:#0d1420;border-radius:8px">
{''.join(axis)}
{band(30, 'speech', '#4fc3f7', ps['speech'], 1, mode='binary')}
{band(70, 'movie motion', '#ffb74d', ps['movie_motion'], 0.12)}
{band(110, 'facecam motion', '#ba68c8', ps['face_motion'], 0.12)}
{band(150, 'black screen', '#78909c', ps['black'], 1)}
{''.join(strip)}
</svg>'''

    rows = []
    for seg in fusion.segments:
        cls = "trim" if seg.action == "trim" else "keep"
        conf = f"{seg.confidence * 100:.0f}%"
        reasons = "; ".join(seg.reasons)
        rows.append(f'''<tr class="{cls}">
<td class="mono">{_fmt_ts(seg.start)}</td>
<td class="mono">{_fmt_ts(seg.end)}</td>
<td class="mono">{seg.end - seg.start:.1f}s</td>
<td><span class="pill {cls}">{seg.action.upper()}</span></td>
<td>{conf}</td>
<td class="reason">{reasons}</td></tr>''')

    thr = thresholds or {}
    thr_rows = "".join(
        f"<tr><td>{escape_html(k)}</td><td>{escape_html(str(v))}</td></tr>"
        for k, v in thr.items())

    html = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>reactcut — {Path(source_path).name}</title>
<style>
:root {{ --bg:#0b101a; --panel:#121a28; --line:#22303f; --txt:#dbe6f3;
       --dim:#8aa0b8; --keep:#3fae6e; --trim:#e05252; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--bg); color:var(--txt);
       font:14px/1.5 -apple-system,'Segoe UI',Roboto,Arial,sans-serif; }}
.wrap {{ max-width:1100px; margin:0 auto; padding:28px 20px 60px; }}
h1 {{ font-size:20px; margin:0 0 4px; }}
.sub {{ color:var(--dim); font-size:12px; margin-bottom:18px; }}
.cards {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
        gap:10px; margin:18px 0 22px; }}
.card {{ background:var(--panel); border:1px solid var(--line); border-radius:8px;
       padding:12px 14px; }}
.card .v {{ font-size:20px; font-weight:700; }}
.card .k {{ color:var(--dim); font-size:11px; text-transform:uppercase;
         letter-spacing:.06em; margin-top:2px; }}
table {{ width:100%; border-collapse:collapse; margin-top:10px;
       background:var(--panel); border:1px solid var(--line);
       border-radius:8px; overflow:hidden; }}
th {{ text-align:left; font-size:11px; text-transform:uppercase; color:var(--dim);
    letter-spacing:.06em; padding:10px 12px; background:#0f1725;
    border-bottom:1px solid var(--line); }}
td {{ padding:9px 12px; border-bottom:1px solid var(--line); font-size:13px; }}
tr:last-child td {{ border-bottom:none; }}
tr.trim td {{ background:rgba(224,82,82,.07); }}
tr.keep td {{ background:rgba(63,174,110,.05); }}
.pill {{ font-size:10px; font-weight:700; padding:3px 8px; border-radius:99px; }}
.pill.trim {{ background:rgba(224,82,82,.18); color:#ff8f8f; }}
.pill.keep {{ background:rgba(63,174,110,.18); color:#7fd9a4; }}
.mono {{ font-family:ui-monospace,Consolas,monospace; font-size:12px;
       color:var(--dim); white-space:nowrap; }}
.reason {{ color:var(--dim); font-size:12px; }}
.legend {{ display:flex; gap:16px; color:var(--dim); font-size:11px; margin:10px 2px; }}
.dot {{ display:inline-block; width:9px; height:9px; border-radius:2px;
      margin-right:5px; vertical-align:baseline; }}
h2 {{ font-size:15px; margin:28px 0 6px; }}
details {{ margin-top:14px; }}
summary {{ cursor:pointer; color:var(--dim); font-size:12px; }}
</style></head><body><div class="wrap">
<h1>reactcut — dead-stretch analysis</h1>
<div class="sub">{Path(source_path).name} &nbsp;·&nbsp; {_fmt_ts(dur)} raw
&nbsp;·&nbsp; pilot v0.1 (deterministic tier)</div>

{svg}

<div class="legend">
<span><span class="dot" style="background:#4fc3f7"></span>reactor speech</span>
<span><span class="dot" style="background:#ffb74d"></span>cinema pane motion</span>
<span><span class="dot" style="background:#ba68c8"></span>facecam motion</span>
<span><span class="dot" style="background:#78909c"></span>black screen</span>
<span><span class="dot" style="background:#e05252"></span>proposed trim</span>
<span><span class="dot" style="background:#3fae6e"></span>proposed keep</span>
</div>

<div class="cards">
<div class="card"><div class="v">{_fmt_ts(stats['total_s'])}</div><div class="k">raw duration</div></div>
<div class="card"><div class="v">{stats['speech_ratio']*100:.0f}%</div><div class="k">speech coverage</div></div>
<div class="card"><div class="v">{stats['n_trims']}</div><div class="k">trim proposals</div></div>
<div class="card"><div class="v">{stats['trim_s']:.0f}s</div><div class="k">dead air found</div></div>
<div class="card"><div class="v">{stats['est_time_saved_min']:.1f} min</div><div class="k">scrub time saved (est.)</div></div>
</div>

<h2>Proposed segments ({len(fusion.segments)})</h2>
<table><thead><tr><th>start</th><th>end</th><th>length</th><th>action</th>
<th>confidence</th><th>why</th></tr></thead><tbody>
{''.join(rows)}
</tbody></table>

<details><summary>thresholds &amp; config</summary>
<table><thead><tr><th>parameter</th><th>value</th></tr></thead>
<tbody>{thr_rows}</tbody></table>
</details>

<div class="sub" style="margin-top:26px">
Non-destructive by design: source media untouched. Import
<code>{Path(source_path).stem}_roughcut_fcp7.xml</code> for the pre-cut
sequence, or <code>{Path(source_path).stem}_markers_fcp7.xml</code> for
markers on the full timeline. All clip handles remain draggable.</div>
</div></body></html>'''

    Path(out_path).write_text(html, encoding="utf-8")
    return out_path


def escape_html(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
