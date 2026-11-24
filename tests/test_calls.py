"""Lead-list rules: angles, classes, comparisons."""

from tender_model.calls import (
    angles,
    class_of,
    losing_streak,
    times_avg,
    tone_vs_avg,
    win_rates,
)


def bands(w23, b23, w45, b45, w69, b69, w10, b10):
    return {
        "2-3": {"wins": w23, "bids": b23},
        "4-5": {"wins": w45, "bids": b45},
        "6-9": {"wins": w69, "bids": b69},
        "10+": {"wins": w10, "bids": b10},
    }


def facts(**over):
    base = {
        "per_year": 16,
        "avg_per_year": 5.2,
        "loss_rate": 0.87,
        "avg_loss": 0.75,
        "lost_per_year": 14,
        "few_rate": 0.24,
        "avg_few": 0.30,
        "crowded_rate": 0.0,
        "avg_crowded": 0.13,
        "crowded_bids": 21,
        "streak": 2,
        "now": {"expected_bidders": 6.0, "crowded": True, "buyer_bids": 7, "buyer_wins": 1},
    }
    return base | over


def keys(f):
    return [a["key"] for a in angles(f)]


def test_win_rates():
    r = win_rates(bands(4, 10, 2, 15, 0, 15, 0, 6))
    assert r["few"] == {"wins": 6, "bids": 25, "rate": 0.24}
    assert r["crowded"] == {"wins": 0, "bids": 21, "rate": 0.0}
    assert win_rates(bands(0, 0, 0, 0, 1, 5, 0, 0))["few"]["rate"] is None


def test_losing_streak():
    assert losing_streak([True, False, False, False]) == 3
    assert losing_streak([False, True]) == 0
    assert losing_streak([False, False]) == 2
    assert losing_streak([]) == 0


def test_angles_for_a_lead_that_loses_crowded_tenders():
    assert keys(facts()) == ["long_shot", "known_buyer", "many_lost", "high_volume"]
    text = angles(facts())[0]["text"]
    assert text.startswith("~6 bids expected; they win 0% of those.")


def test_angles_for_a_lead_that_wins():
    f = facts(
        loss_rate=0.69,
        few_rate=0.41,
        crowded_rate=0.17,
        per_year=10,
        now={"expected_bidders": 1.9, "crowded": False, "buyer_bids": 4, "buyer_wins": 2},
    )
    assert keys(f) == ["good_odds"]


def test_angles_without_a_tender():
    f = facts(now=None, streak=6)
    assert keys(f) == ["losing_streak", "many_lost", "high_volume"]


def test_class_of():
    hot = angles(facts())
    assert class_of(16, 5.2, hot) == "hot"
    assert class_of(16, 5.2, angles(facts(now=None))) == "warm"
    assert class_of(16, 5.2, []) == "cold"  # nothing to call about
    assert class_of(8, 5.2, hot) == "hot"
    assert class_of(7, 5.2, hot) == "cold"


def test_tone_vs_avg():
    assert tone_vs_avg(16, 5.2, higher_is_good=True, relative=True) == "good"
    assert tone_vs_avg(5.4, 5.2, higher_is_good=True, relative=True) == ""
    assert tone_vs_avg(0.87, 0.75, higher_is_good=False, relative=False) == "bad"
    assert tone_vs_avg(0.69, 0.75, higher_is_good=False, relative=False) == "good"
    assert tone_vs_avg(0.31, 0.30, higher_is_good=True, relative=False) == ""


def test_times_avg():
    assert times_avg(16, 5.2) == "3×"
    assert times_avg(7.5, 5.2) == "1.4×"
    assert times_avg(3, 5.2) == "0.6×"
    assert times_avg(5.4, 5.2) == "~"
