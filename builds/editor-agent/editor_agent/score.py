"""Editor-parity score for the trimming pass.

  dead_time_recall  share of the editor's removed time the pipeline also removed
  trim_precision    share of the pipeline's removed time the editor also removed
  false_cut_s       seconds the pipeline removed that the editor kept
  false_cut_rate    false_cut_s / seconds the editor kept

"75% of a human editor" on this pass = recall >= 0.75 with false cuts at or
below 1% of kept time. False cuts are capped because cutting a real reaction
costs more editor trust than leaving dead air in.
"""
from __future__ import annotations

import math

RECALL_TARGET = 0.75
MAX_FALSE_CUT_RATE = 0.01


def _merge(iv):
    out = []
    for a, b in sorted(iv):
        if out and a <= out[-1][1] + 1e-6:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _len(iv):
    return sum(b - a for a, b in iv)


def _intersect(x, y):
    i = j = 0
    out = []
    while i < len(x) and j < len(y):
        a, b = max(x[i][0], y[j][0]), min(x[i][1], y[j][1])
        if a < b:
            out.append([a, b])
        if x[i][1] < y[j][1]:
            i += 1
        else:
            j += 1
    return out


def score(pipeline_trims, editor_trims, duration: float) -> dict:
    p, e = _merge(pipeline_trims), _merge(editor_trims)
    hit = _len(_intersect(p, e))
    removed_p, removed_e = _len(p), _len(e)
    kept_e = duration - removed_e
    recall = hit / removed_e if removed_e else 1.0
    precision = hit / removed_p if removed_p else 1.0
    false_cut = removed_p - hit
    fc_rate = false_cut / kept_e if kept_e else 0.0
    return {
        "dead_time_recall": round(recall, 3),
        "trim_precision": round(precision, 3),
        "false_cut_s": round(false_cut, 2),
        "false_cut_rate": round(fc_rate, 4),
        "editor_removed_s": round(removed_e, 2),
        "pipeline_removed_s": round(removed_p, 2),
        "parity_pass": recall >= RECALL_TARGET and fc_rate <= MAX_FALSE_CUT_RATE,
    }


GEOMETRIES = {
    "reactcut_today": (1.0, 0.25, 0.35, 0.8),
    "bins_0.1s": (0.1, 0.25, 0.35, 0.8),
    "bins_0.1s_tight_pad": (0.1, 0.10, 0.15, 0.3),
    "word_level": (0.04, 0.05, 0.05, 0.25),
}


def geometry_ceiling(editor_trims, geometries=GEOMETRIES) -> dict:
    """Best possible dead-time recall if the detector agreed with the editor on
    where every removable stretch is, but cut only on whole analysis bins and
    kept its padding and minimum trim (bin_s, lead_pad, tail_pad, min_trim)."""
    total = sum(b - a for a, b in editor_trims) or 1.0
    out = {}
    for name, (bin_s, lead, tail, min_trim) in geometries.items():
        got, n = 0.0, 0
        for a, b in editor_trims:
            a2 = math.ceil(a / bin_s - 1e-9) * bin_s + lead
            b2 = math.floor(b / bin_s + 1e-9) * bin_s - tail
            if b2 - a2 >= min_trim:
                got, n = got + b2 - a2, n + 1
        out[name] = {"recall_ceiling": round(got / total, 3), "gaps_reachable": n}
    return out
