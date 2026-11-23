"""Tests for decision layer 5."""

from tender_model.decision import avoidable_cost, selectivity_curve, usual_competitors


def test_avoidable_cost_only_below_threshold():
    cost, n, _ = avoidable_cost([0.05, 0.5], [10_000_000.0, 10_000_000.0], c=0.006, m=0.03)
    # p* = 20%: only the 5% bid counts: (0.006 - 0.05*0.03) * 10M = 45k.
    assert n == 1
    assert abs(cost - 45_000.0) < 1.0


def test_selectivity_and_competitors():
    curve = selectivity_curve([0.05, 0.3, 0.8], [False, True, True], [0.1, 0.5])
    assert curve[0] == {"threshold": 0.1, "bids_saved": 1, "wins_lost": 0}
    assert curve[1]["bids_saved"] == 2 and curve[1]["wins_lost"] == 1
    recs = [
        {"tenderers": ["a", "b", "c"]},
        {"tenderers": ["a", "b"]},
        {"tenderers": ["a", "d"]},
    ]
    assert usual_competitors("a", recs, top=2)[0] == ("b", 2)
