"""Lead-list rules: angles, classes, comparisons."""

from tender_model.calls import (
    angles,
    class_of,
    sort_key,
    times_avg,
    tone_vs_avg,
    win_rates,
    works_contract,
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
        "few_bids": 25,
        "avg_few": 0.30,
        "crowded_rate": 0.0,
        "avg_crowded": 0.13,
        "crowded_bids": 21,
        "recent": {"bids": 20, "wins": 2, "rate": 0.10},
        "earlier": {"bids": 26, "wins": 4, "rate": 0.15},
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
    first = angles(facts())[0]
    assert first["fact"] == "~6 bids expected with win rate 0%."
    assert first["offer"] == "Offer a bid/no-bid report before they price it."
    offers = [a["offer"] for a in angles(facts())]
    assert len(set(offers)) == len(offers)  # every angle has its own offer


def test_angles_for_a_lead_that_wins():
    f = facts(
        loss_rate=0.69,
        few_rate=0.41,
        crowded_rate=0.17,
        per_year=10,
        now={"expected_bidders": 1.9, "crowded": False, "buyer_bids": 4, "buyer_wins": 2},
    )
    assert keys(f) == ["good_odds"]


def test_tender_angle_covers_every_combination():
    def at(crowded, rate):
        level = "crowded_rate" if crowded else "few_rate"
        now = {
            "expected_bidders": 6 if crowded else 2,
            "crowded": crowded,
            "buyer_bids": 0,
            "buyer_wins": 0,
        }
        return keys(facts(now=now, loss_rate=0.7, per_year=8, **{level: rate}))

    assert at(True, 0.05) == ["long_shot"]  # crowded, weak there
    assert at(True, 0.40) == ["good_odds"]  # crowded, strong there
    assert at(False, 0.15) == ["long_shot"]  # thin, weak there
    assert at(False, 0.41) == ["good_odds"]  # thin, strong there
    assert at(False, 0.29) == []  # thin, about average (avg 30%): no tender angle
    assert at(True, 0.14) == []  # crowded, about average (avg 13%)
    assert (
        keys(
            facts(
                now={"expected_bidders": 6, "crowded": True, "buyer_bids": 0, "buyer_wins": 0},
                crowded_bids=3,
                loss_rate=0.7,
                per_year=8,
            )
        )
        == []
    )  # too few bids at that level to say


def test_angles_without_a_tender():
    f = facts(
        now=None,
        recent={"bids": 12, "wins": 1, "rate": 1 / 12},
        earlier={"bids": 30, "wins": 9, "rate": 0.30},
    )
    assert keys(f) == ["winning_less", "many_lost", "high_volume"]
    assert angles(f)[0]["fact"] == "Won 1/12 bids this year (9/30 in '24-'25)."


def test_urgency_days():
    from tender_model.calls import urgency_days

    assert urgency_days(36, 59, {"just_won", "good_odds"}) == 1  # window closes first
    assert urgency_days(24, None, {"long_shot"}) == 24
    assert urgency_days(None, 30, {"many_lost"}) is None


def test_sort_key():
    leads = [
        {"class": "warm", "lost_per_year": 20},
        {"class": "warm", "lost_per_year": 30},
        {"class": "hot", "urgency_days": None, "lost_per_year": 5},
        {"class": "hot", "urgency_days": 36, "lost_per_year": 5},
        {"class": "hot", "urgency_days": 1, "lost_per_year": 5},
        {"class": "cold", "lost_per_year": 9},
    ]
    ordered = sorted(leads, key=sort_key)
    assert [(x["class"], x.get("urgency_days"), x["lost_per_year"]) for x in ordered] == [
        ("hot", 1, 5),
        ("hot", 36, 5),
        ("hot", None, 5),
        ("warm", None, 30),
        ("warm", None, 20),
        ("cold", None, 9),
    ]


def test_class_of():
    hot = angles(facts())  # long shot + known buyer
    assert class_of(16, 5.2, hot, chance=0.31) == "hot"
    assert class_of(16, 5.2, hot, chance=0.16) == "warm"  # amber chance: not reliable enough
    assert class_of(16, 5.2, angles(facts(now=None))) == "warm"
    assert class_of(16, 5.2, []) == "cold"  # nothing to call about
    assert class_of(7, 5.2, hot, chance=0.31) == "cold"
    assert class_of(16, 5.2, [{"key": "good_odds"}], chance=0.31) == "warm"
    assert class_of(16, 5.2, [{"key": "long_shot"}, {"key": "just_won"}], chance=0.10) == "hot"


def test_tone_vs_avg():
    assert tone_vs_avg(16, 5.2, higher_is_good=True, relative=True) == "good"
    assert tone_vs_avg(5.4, 5.2, higher_is_good=True, relative=True) == ""
    assert tone_vs_avg(0.87, 0.75, higher_is_good=False, relative=False) == "bad"
    assert tone_vs_avg(0.69, 0.75, higher_is_good=False, relative=False) == "good"
    assert tone_vs_avg(0.31, 0.30, higher_is_good=True, relative=False) == ""


def test_times_avg():
    assert times_avg(16, 5.2) == "3.1×"
    assert times_avg(79, 5.27) == "15×"
    assert times_avg(7.5, 5.2) == "1.4×"
    assert times_avg(3, 5.2) == "0.6×"
    assert times_avg(5.4, 5.2) == "~"


def test_new_angles():
    f = facts(
        now=None,
        loss_rate=0.70,
        per_year=8,
        recent={"bids": 20, "wins": 6, "rate": 0.30},
        earlier={"bids": 20, "wins": 6, "rate": 0.30},
        last_win={"buyer": "Locum AB", "date_text": "25 Sep", "days_ago": 59},
    )
    assert keys(f) == ["just_won", "busy_year"]
    assert angles(f)[0]["fact"] == "Won a contract, announced 25 Sep."
    assert class_of(8, 5.2, angles(f)) == "hot"  # a fresh win is a reason to call now
    old = f | {"last_win": {"buyer": "X", "date_text": "1 Aug", "days_ago": 61}}
    assert "just_won" not in keys(old)


def test_group_accounts_roll_entities_into_the_biggest():
    from tender_model.calls import group_accounts

    counts = {"peab sverige": 300, "peab asfalt": 20, "peabody bygg": 9, "svevia": 50, "x": 5}
    key = lambda f: f.split(" ")[0]  # noqa: E731
    m = group_accounts(counts, key)
    assert m == {"peab sverige": "peab sverige", "peab asfalt": "peab sverige", "svevia": "svevia"}


def test_group_accounts_tie_is_stable():
    from tender_model.calls import group_accounts

    m = group_accounts({"ncc b": 4, "ncc a": 4}, lambda f: f.split(" ")[0])
    assert set(m.values()) == {"ncc a"}


def test_large_enough_uses_the_median_and_ignores_missing():
    from tender_model.calls import large_enough

    assert large_enough([10e6, 60e6, 80e6, None])  # median 60
    assert not large_enough([10e6, 20e6, 900e6])  # one framework ceiling does not decide
    assert large_enough([40e6, 60e6])  # even count: mean of the middle two = 50
    assert not large_enough([None, None])
    assert not large_enough([])


def test_works_contract_drops_equipment_hire():
    # Regression: a machine-rental framework (CPV 45500000) made a lead hot.
    assert works_contract("45210000")
    assert works_contract("45000000")
    assert not works_contract("45500000")
    assert not works_contract("45510000")
    assert not works_contract("71000000")
    assert not works_contract(None)
