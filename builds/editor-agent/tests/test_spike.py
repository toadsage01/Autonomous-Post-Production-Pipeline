"""Deterministic spike checks (no model calls)."""
import sys
from pathlib import Path

import pytest

from editor_agent import perception
from editor_agent.agent import guard
from editor_agent.groundtruth import complement, fcp7_keeps, load_trims
from editor_agent.score import score

HERE = Path(__file__).resolve().parents[1]
GT = HERE / "fixtures/synthetic_groundtruth.json"


@pytest.fixture(scope="session")
def raw(tmp_path_factory):
    sys.path.insert(0, str(perception.REACTCUT / "demo"))
    from make_test_media import main as make

    return make(str(tmp_path_factory.mktemp("media")))


@pytest.fixture(scope="session")
def fusion(raw):
    return perception.analyze(raw)


def test_detector_baseline_on_synthetic(fusion):
    trims, dur = load_trims(str(GT))
    s = score(perception.trims_of(fusion), trims, dur)
    assert s["false_cut_s"] == 0.0
    assert s["dead_time_recall"] >= 0.75


def test_fcp7_round_trip(raw, fusion, tmp_path):
    paths = perception.export(raw, fusion, str(tmp_path))
    keeps, dur = fcp7_keeps(paths["roughcut_xml"])
    assert dur == pytest.approx(60.0, abs=0.05)
    expected = [(s.start, s.end) for s in fusion.segments if s.action == "keep"]
    assert len(keeps) == len(expected)
    for (a, b), (c, d) in zip(keeps, expected):
        assert a == pytest.approx(c, abs=0.05) and b == pytest.approx(d, abs=0.05)
    assert complement(keeps, dur)


def test_guard_blocks_trimming_speech():
    rows = [{"index": 0, "review": True, "signals": {"speech": True}},
            {"index": 1, "review": True, "signals": {"speech": False}},
            {"index": 2, "review": False, "signals": {"speech": False}}]
    ok, errors = guard(rows, [{"index": 0, "action": "trim", "reason": ""},
                              {"index": 1, "action": "keep", "reason": ""},
                              {"index": 2, "action": "trim", "reason": ""}])
    assert list(ok) == [1] and len(errors) == 2


def test_apply_decisions_flips_only_named_segments(fusion):
    i = next(k for k, s in enumerate(fusion.segments) if s.action == "trim")
    out = perception.apply_decisions(fusion, {i: {"action": "keep", "reason": "test"}})
    assert out.segments[i].action == "keep"
    assert out.stats["n_trims"] == fusion.stats["n_trims"] - 1


def test_score_penalises_false_cuts():
    s = score([(0, 10)], [(5, 10)], 100.0)
    assert s["dead_time_recall"] == 1.0 and s["false_cut_s"] == 5.0 and not s["parity_pass"]
