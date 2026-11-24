"""Lead-list rules: angles, classes, comparisons."""

from tender_model.calls import (
    angles,
    class_of,
    sort_key,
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
        "recent": {"bids": 20, "rate": 0.10},
        "earlier": {"bids": 26, "rate": 0.15},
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
    f = facts(now=None, recent={"bids": 12, "rate": 0.05}, earlier={"bids": 30, "rate": 0.30})
    assert keys(f) == ["winning_less", "many_lost", "high_volume"]
    assert angles(f)[0]["text"].startswith("Won 5% of 12 bids this year, down from 30% before.")


def test_sort_key():
    leads = [
        {"class": "warm", "angles": [{"key": "many_lost"}], "lost_per_year": 20},
        {
            "class": "hot",
            "angles": [{"key": "good_odds"}],
            "now": {"chance": 0.3},
            "lost_per_year": 5,
        },
        {
            "class": "hot",
            "angles": [{"key": "long_shot"}],
            "now": {"chance": 0.12},
            "lost_per_year": 5,
        },
        {
            "class": "hot",
            "angles": [{"key": "long_shot"}],
            "now": {"chance": 0.31},
            "lost_per_year": 5,
        },
    ]
    ordered = sorted(leads, key=sort_key)
    assert [
        (x["class"], x["angles"][0]["key"], x.get("now", {}).get("chance")) for x in ordered
    ] == [
        ("hot", "long_shot", 0.31),
        ("hot", "long_shot", 0.12),
        ("hot", "good_odds", 0.3),
        ("warm", "many_lost", None),
    ]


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
